from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError, URLError

import pytest

import aven.remote_profile as remote_profile
from aven.remote_profile import (
    RemoteProfileError,
    RemoteProfileStore,
    parse_remote_profile,
)
from aven.link import LinkError, LinkRegistry
from aven.link_identity import load_or_create
from aven.local_files import LocalFileIndex
from aven.module_contract import ModuleError, ModuleRequest, ModuleResult, ModuleRouter
from aven.plugins import PluginError, PluginRegistry
from aven.profile import PersonalResponseEngine, ProfileStore, UserProfile, normalize_trigger
from aven.reminders import parse_reminder
from datetime import datetime


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {"schema": 2},
        {"profile": []},
        {"profile_version": ""},
        {"engine_name": 123},
        {"engine_name": "bad/name"},
        {"language": "fr"},
        {"tone": 123},
        {"tone": ""},
        {"features": []},
        {"features": {"shell": True}},
        {"features": {"voice": 1}},
    ],
)
def test_remote_profile_rejects_malformed_or_unsafe_values(payload):
    with pytest.raises(RemoteProfileError):
        parse_remote_profile(payload)


def test_remote_profile_accepts_nested_schema_and_lists_all_blocked_fields():
    profile, blocked = parse_remote_profile(
        {
            "profile_version": "  5.0  ",
            "profile": {
                "engine_name": "  Aven   Core ",
                "assistant_label": "Neto",
                "language": "en",
                "tone": " calm ",
                "features": {"voice": False, "music": True},
                "memory_path": "/unsafe",
            },
            "critical": {"token": "hidden"},
            "allow_shell": True,
        }
    )
    assert profile.profile_version == "5.0"
    assert profile.engine_name == "Aven Core"
    assert profile.language == "en"
    assert profile.features == {"voice": False, "music": True}
    assert blocked == ("allow_shell", "critical", "critical.token", "memory_path")
    assert not {"allow_shell", "critical", "memory_path"} & profile.as_dict().keys()


def test_remote_profile_rejects_invalid_feature_mapping_and_language_values():
    with pytest.raises(RemoteProfileError, match="nesne"):
        parse_remote_profile({"features": "web"})
    with pytest.raises(RemoteProfileError, match="doğru/yanlış"):
        parse_remote_profile({"features": {"music": "yes"}})
    with pytest.raises(RemoteProfileError, match="metin"):
        parse_remote_profile({"tone": None})


@pytest.mark.parametrize(
    ("url", "allowed"),
    [
        ("https://raw.githubusercontent.com/user/repo/file.json", True),
        ("https://github.com/user/repo", True),
        ("http://github.com/user/repo", False),
        ("https://evil.example/github.com", False),
        ("https://user@github.com/user/repo", True),
    ],
)
def test_remote_profile_source_host_allowlist(url, allowed):
    assert remote_profile._allowed_source(url) is allowed


def test_remote_profile_load_recovers_from_bad_json_and_bad_shapes(tmp_path):
    path = tmp_path / "profile.json"
    store = RemoteProfileStore(path, default_url="https://github.com/a/b")
    assert store.load().source_url == "https://github.com/a/b"

    path.write_text("broken", encoding="utf-8")
    assert store.load().enabled is False
    path.write_text("[]", encoding="utf-8")
    assert store.load().enabled is False
    path.write_text(json.dumps({"active": [], "synced_at": "bad"}), encoding="utf-8")
    assert store.load().source_url == "https://github.com/a/b"


def test_remote_profile_enable_disable_preserves_local_state_and_status(tmp_path):
    path = tmp_path / "profile.json"
    store = RemoteProfileStore(path, fetcher=lambda _: {})
    store.save(remote_profile.RemoteProfileState(enabled=False))
    state = store.set_enabled(True)
    assert state.enabled
    assert store.load().enabled
    assert "açık" in store.status()
    assert store.set_enabled(False).enabled is False
    assert "kapalı" in store.status()


@pytest.mark.parametrize("failure", [HTTPError("u", 503, "bad", None, None), URLError("offline"), TimeoutError("late"), OSError("io"), ValueError("bad"), TypeError("bad")])
def test_remote_profile_sync_reports_fetch_and_parse_failures(tmp_path, failure):
    store = RemoteProfileStore(tmp_path / "state.json", fetcher=lambda _: (_ for _ in ()).throw(failure))
    store.set_enabled(True)
    result = store.sync(force=True)
    assert not result.ok and not result.changed
    assert "alınamadı" in result.message


def test_remote_profile_sync_handles_disabled_unsafe_cooldown_and_unchanged_states(tmp_path, monkeypatch):
    store = RemoteProfileStore(tmp_path / "state.json", default_url="http://example.test", fetcher=lambda _: {})
    assert not store.sync().ok
    store.set_enabled(True)
    assert "izinli HTTPS" in store.sync(force=True).message

    valid = {"schema": 1, "profile_version": "1", "assistant_label": "Neto"}
    store = RemoteProfileStore(tmp_path / "valid.json", fetcher=lambda _: valid)
    store.set_enabled(True)
    applied = store.sync(force=True)
    assert applied.ok and applied.changed
    assert store.load().active.assistant_label == "Neto"
    monkeypatch.setattr(remote_profile.time, "time", lambda: applied.state.synced_at + 1)
    cooldown = store.sync()
    assert cooldown.ok and not cooldown.changed
    assert "kısa süre önce" in cooldown.message
    monkeypatch.setattr(remote_profile.time, "time", lambda: applied.state.synced_at + 100)
    unchanged = store.sync()
    assert unchanged.ok and not unchanged.changed
    assert "güncel" in unchanged.message
    assert store.sync_if_due() is None


def test_remote_profile_sync_if_due_forces_old_state_and_default_fetcher_uses_json(monkeypatch, tmp_path):
    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return b'{"schema":1,"engine_name":"Aven"}'

    captured = {}
    def fake_open(request, timeout):
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        return Response()
    monkeypatch.setattr(remote_profile, "urlopen", fake_open)
    assert remote_profile._fetch_json("https://github.com/profile")["schema"] == 1
    assert captured["timeout"] == 10
    store = RemoteProfileStore(tmp_path / "old.json", fetcher=lambda _: {"schema": 1})
    state = store.set_enabled(True)
    store.save(remote_profile.RemoteProfileState(enabled=True, source_url=state.source_url, synced_at=1))
    result = store.sync_if_due()
    assert result is not None and result.ok


def test_local_file_index_handles_empty_queries_limits_and_supported_paths(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "one.md").write_text("alpha beta " * 40, encoding="utf-8")
    (root / "two.txt").write_text("alpha beta", encoding="utf-8")
    (root / "ignored.py").write_text("alpha beta", encoding="utf-8")
    index = LocalFileIndex()
    assert index.index(root) == 2
    assert index.search(" ") == []
    assert index.search("alpha", limit=0) == []
    assert len(index.search("alpha beta", limit=1)) == 1
    assert len(index.search("absent")) == 0
    assert len(index.search("alpha", limit=200)) == 2
    excerpt = index.search("beta")[0].excerpt
    assert excerpt.startswith("alpha beta")
    assert len(excerpt) <= 260


def test_local_file_index_rejects_invalid_root_and_file_read_errors(tmp_path, monkeypatch):
    index = LocalFileIndex(max_bytes=20)
    with pytest.raises(ValueError, match="geçerli bir klasör"):
        index.index(tmp_path / "missing")
    root = tmp_path / "root"
    root.mkdir()
    index.index(root)
    with pytest.raises(ValueError, match="Önce"):
        LocalFileIndex().read(Path("file.txt"))
    with pytest.raises(ValueError, match="desteklenmiyor"):
        index.read(root / "file.exe")

    target = root / "file.txt"
    target.write_text("data", encoding="utf-8")
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (_ for _ in ()).throw(OSError("denied")) if self == target else Path.read_text(self, *a, **k))
    with pytest.raises(ValueError, match="okunamadı"):
        index.read(target)


def test_local_file_index_skips_symlinks_and_unreadable_candidates(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    valid = root / "valid.txt"
    valid.write_text("visible", encoding="utf-8")
    outside = tmp_path / "outside.txt"
    outside.write_text("hidden", encoding="utf-8")
    try:
        (root / "linked.txt").symlink_to(outside)
    except OSError:
        pass
    index = LocalFileIndex()
    assert index.index(root) == 1
    assert index.search("hidden") == []


def test_module_contract_rejects_invalid_metadata_and_normalizes_responses():
    class Module:
        name = "demo"
        commands = ("run",)
        providers = ("local",)
        def handle(self, request):
            return ModuleResult(True, "x" * 9000, "m" * 100, "a" * 60)

    router = ModuleRouter([Module()])
    result = router.dispatch(" RUN ", "x" * 5000)
    assert len(result.text) > 8000 and result.text.endswith("[Modül çıktısı kısaltıldı.]")
    assert len(result.module) == 80 and len(result.action) == 40

    class BadResponse(Module):
        def handle(self, request):
            return {"text": "bad"}
    with pytest.raises(ModuleError, match="geçersiz yanıt"):
        ModuleRouter([BadResponse()]).dispatch("run")

    class BadText(Module):
        def handle(self, request):
            return ModuleResult(True, None, "bad")
    with pytest.raises(ModuleError, match="metin olmayan"):
        ModuleRouter([BadText()]).dispatch("run")

    with pytest.raises(ModuleError, match="modül adı"):
        ModuleRouter([SimpleNamespace(name="../bad", commands=("run",), providers=())])


def test_module_contract_rejects_invalid_commands_and_provider_tokens():
    class Module:
        name = "valid"
        commands = ("",)
        providers = ()
        def handle(self, request):
            return ModuleResult(True, "", "valid")
    with pytest.raises(ModuleError):
        ModuleRouter([Module()])

    class NoCommands(Module):
        name = "empty"
        commands = ()
    with pytest.raises(ModuleError, match="en az"):
        ModuleRouter([NoCommands()])

    class BadProvider(Module):
        name = "provider"
        commands = ("safe",)
        providers = ("unsafe provider",)
    with pytest.raises(ModuleError, match="sağlayıcı"):
        ModuleRouter([BadProvider()])


def test_plugins_registry_handles_missing_and_malformed_metadata(tmp_path):
    registry = PluginRegistry(tmp_path / "missing")
    assert registry.discover() == []
    root = tmp_path / "plugins"
    root.mkdir()
    (root / "bad.json").write_text("{", encoding="utf-8")
    with pytest.raises(PluginError, match="okunamadı"):
        PluginRegistry(root).discover()

    (root / "bad.json").write_text("[]", encoding="utf-8")
    with pytest.raises(PluginError, match="nesne"):
        PluginRegistry(root).discover()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": "x", "version": "1", "capabilities": "netops"},
        {"name": "x", "version": "1", "capabilities": [], "commands": "run"},
        {"name": "x", "version": "1", "capabilities": [], "providers": {}},
        {"name": "x", "version": "1", "capabilities": [], "commands": ["bad command"]},
    ],
)
def test_plugins_registry_rejects_incomplete_lists_and_invalid_tokens(tmp_path, payload):
    (tmp_path / "bad.json").write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(PluginError):
        PluginRegistry(tmp_path).discover()


def test_profile_store_recovers_from_invalid_files_and_normalizes_replies(tmp_path):
    path = tmp_path / "profile.json"
    store = ProfileStore(path)
    assert store.load() == UserProfile()
    path.write_text("{", encoding="utf-8")
    assert store.load() == UserProfile()
    path.write_text("[]", encoding="utf-8")
    assert store.load() == UserProfile()
    path.write_text(json.dumps({
        "name": "  Deniz ",
        "tone": " ",
        "custom_replies": ["invalid"],
        "engine_name": " Nova ",
        "assistant_label": " Neto ",
    }), encoding="utf-8")
    profile = store.load()
    assert profile.name == "Deniz" and profile.tone == "samimi"
    assert profile.custom_replies == {}
    assert profile.engine_name == "Nova" and profile.assistant_label == "Neto"


def test_profile_normalization_and_name_or_reaction_extraction_boundaries():
    assert normalize_trigger("  İSTANBUL!!! ") == "istanbul"
    engine = PersonalResponseEngine(UserProfile(name=""))
    assert engine.display_name == "arkadaşım"
    assert engine.custom_reply("not-there") is None
    assert PersonalResponseEngine.extract_name("benim adım ") is None
    assert PersonalResponseEngine.extract_name("adım " + "x" * 100) == "x" * 80
    assert PersonalResponseEngine.extract_reaction_instruction("boş deyince de") is None
    assert PersonalResponseEngine.extract_reaction_instruction("naber deyince iyiyim de") == ("naber", "iyiyim")


def test_reminder_parser_supports_all_units_today_and_invalid_values():
    now = datetime(2026, 12, 5, 10, 0)
    for phrase, delta in [
        ("2 dakika sonra su iç", 120),
        ("1 saat sonra ara", 3600),
        ("1 gün sonra kontrol et", 86400),
        ("1 gun sonra kontrol et", 86400),
    ]:
        spec = parse_reminder(phrase, now=now)
        assert spec is not None and int((spec.due_at - now).total_seconds()) == delta
    assert parse_reminder("0 dakika sonra su iç", now=now) is None
    assert parse_reminder("yarın 25:00 toplantı", now=now) is None
    assert parse_reminder("bugün 09:00 toplantı", now=now).due_at == datetime(2026, 12, 6, 9, 0)
    assert parse_reminder("bugün 11:00 toplantı", now=now).due_at == datetime(2026, 12, 5, 11, 0)


def test_link_registry_validates_payloads_and_acknowledges_queued_commands():
    registry = LinkRegistry(clock=lambda: 12.5)
    with pytest.raises(LinkError):
        registry.register("", "Phone", [])
    with pytest.raises(LinkError):
        registry.register("x", " ", [])
    with pytest.raises(LinkError):
        registry.register("x", "Phone", "battery")
    device = registry.register("phone", "Phone", ["Music", "music", "ram"])
    assert device["name"] == "Aven Phone"
    assert device["capabilities"] == ["music", "ram"]
    with pytest.raises(LinkError, match="önce kaydedilmeli"):
        registry.update_status("missing", {})
    with pytest.raises(LinkError, match="nesne"):
        registry.update_status("phone", [])
    with pytest.raises(LinkError):
        registry.update_status("phone", {"battery_percent": 101})
    with pytest.raises(LinkError):
        registry.update_status("phone", {"charging": 1})
    with pytest.raises(LinkError):
        registry.queue_command("phone", "shell")
    with pytest.raises(LinkError):
        registry.queue_command("missing", "pause")
    command = registry.queue_command("phone", "Pause", "  ")
    assert command["args"] == ""
    assert registry.commands("phone")
    assert registry.acknowledge("phone", command["command_id"], ok=True)["accepted"]
    assert registry.acknowledge("phone", command["command_id"], ok=False)["accepted"] is False
    assert registry.snapshot("missing")["devices"] == []


def test_link_registry_media_and_limits_are_validated():
    registry = LinkRegistry()
    with pytest.raises(LinkError):
        registry._media_snapshot([])
    with pytest.raises(LinkError):
        registry._media_snapshot({"title": " "})
    with pytest.raises(LinkError):
        registry._media_snapshot({"duration_ms": True})
    with pytest.raises(LinkError):
        registry._media_snapshot({"position_ms": 7 * 24 * 60 * 60 * 1000 + 1})
    with pytest.raises(LinkError):
        registry._capabilities([None])
    with pytest.raises(LinkError):
        registry._status({"charging": "yes"})
    with pytest.raises(LinkError):
        registry.queue_command("x", "pause", "a" * 201)
    with pytest.raises(LinkError):
        registry.commands("missing")
    with pytest.raises(LinkError):
        registry.acknowledge("missing", "cmd", ok=True)


def test_link_identity_regenerates_invalid_data_and_tolerates_chmod_failure(tmp_path, monkeypatch):
    path = tmp_path / "identity.json"
    path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(Path, "chmod", lambda *_: (_ for _ in ()).throw(OSError("no chmod")))
    identity = load_or_create(path, name="Aven Custom")
    assert identity.name == "Aven Custom"
    assert json.loads(path.read_text(encoding="utf-8"))["token"] == identity.token
    assert identity.token not in identity.safe_summary()


def test_link_identity_uses_environment_path_and_platform_default(monkeypatch, tmp_path):
    import aven.link_identity as module

    target = tmp_path / "custom.json"
    monkeypatch.setenv("AVEN_LINK_IDENTITY", str(target))
    monkeypatch.setattr(module.platform, "system", lambda: "Windows")
    identity = load_or_create(name=None)
    assert identity.path == target
    assert identity.name == "Aven PC"
