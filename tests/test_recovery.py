from datetime import datetime
import json
import stat
from pathlib import Path
import zipfile
from urllib.request import Request

import pytest

import aven.recovery as recovery

from aven.recovery import (
    RecoveryError,
    _AllowlistedRedirectHandler,
    _allowed_remote_url,
    _obtain_bundle,
    _read_bundle,
    create_bundle,
    install_bundle,
)


def make_core(root: Path, version: str = "old") -> None:
    (root / "aven").mkdir(parents=True)
    (root / "data").mkdir()
    (root / "web").mkdir()
    (root / "aven" / "__init__.py").write_text(
        f'__version__ = "{version}"\n', encoding="utf-8"
    )
    (root / "aven" / "old.py").write_text("old = True\n", encoding="utf-8")
    (root / "data" / "profile.json").write_text("{}\n", encoding="utf-8")
    (root / "pyproject.toml").write_text("[project]\nname = 'aven'\n", encoding="utf-8")


def test_recovery_bundle_validates_hashes_and_installs_with_backup(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    make_core(source, "7.0.0")
    make_core(target, "6.0.0")
    bundle = tmp_path / "aven.avn"

    create_bundle(source, bundle, version="7.0.0")
    manifest, payload = _read_bundle(bundle)
    message = install_bundle(
        bundle,
        target_root=target,
        backup_dir=tmp_path / "backups",
    )

    assert manifest["version"] == "7.0.0"
    assert "aven/__init__.py" in payload
    assert (target / "aven" / "old.py").read_text(encoding="utf-8") == "old = True\n"
    assert '__version__ = "7.0.0"' in (target / "aven" / "__init__.py").read_text(
        encoding="utf-8"
    )
    assert "Önceki Core yedeği" in message


def test_model_bundle_installs_model_without_loading_it_as_bytes(tmp_path, monkeypatch):
    source = tmp_path / "source"
    target = tmp_path / "target"
    make_core(source, "10.0.0")
    make_core(target, "8.0.0")
    (target / "aven" / "rivescript_engine.py").write_text("old core", encoding="utf-8")
    (target / "data").mkdir(exist_ok=True)
    (target / "data" / "aven9_fast.rive").write_text("old rules", encoding="utf-8")
    model = tmp_path / "qwen.gguf"
    model.write_bytes(b"small model fixture")
    license_file = tmp_path / "LICENSE"
    license_file.write_text("Apache License fixture\n", encoding="utf-8")
    bundle = tmp_path / "aven-10.0-fast.avn"
    home = tmp_path / "home"
    home.mkdir()
    user_data = home / ".aven" / "profile.json"
    user_data.parent.mkdir(parents=True)
    user_data.write_text('{"name": "Deniz"}\n', encoding="utf-8")
    monkeypatch.setattr(recovery.Path, "home", lambda: home)
    monkeypatch.setattr(recovery, "MAX_MODEL_BYTES", 128)

    create_bundle(
        source,
        bundle,
        version="10.0.0-fast",
        model_file=model,
        model_license_file=license_file,
    )
    with zipfile.ZipFile(bundle) as archive:
        assert archive.getinfo(f"payload/{recovery.MODEL_BUNDLE_PATH}").compress_type == zipfile.ZIP_STORED
    manifest, payload = _read_bundle(bundle)
    assert isinstance(payload[recovery.MODEL_BUNDLE_PATH], Path)
    assert manifest["version"] == "10.0.0-fast"
    assert payload.stage_dir is not None
    recovery.shutil.rmtree(payload.stage_dir)
    payload.stage_dir = None

    message = install_bundle(bundle, target_root=target, backup_dir=tmp_path / "backups")

    installed_model = home / ".aven" / "models" / recovery.MODEL_FILENAME
    assert installed_model.read_bytes() == model.read_bytes()
    assert (
        home / ".aven" / "models" / Path(recovery.MODEL_LICENSE_BUNDLE_PATH).name
    ).read_text(encoding="utf-8") == "Apache License fixture\n"
    assert "Aven Core 10.0.0-fast kuruldu" in message
    assert not (target / "aven" / "rivescript_engine.py").exists()
    assert not (target / "data" / "aven9_fast.rive").exists()
    assert user_data.read_text(encoding="utf-8") == '{"name": "Deniz"}\n'


def test_two_shard_model_bundle_verifies_and_installs_both_shards(tmp_path, monkeypatch):
    source = tmp_path / "source"
    target = tmp_path / "target"
    make_core(source, "10.1.0")
    make_core(target, "10.0.0")
    shards = [tmp_path / f"qwen-part-{index}.gguf" for index in (1, 2)]
    shards[0].write_bytes(b"first model shard")
    shards[1].write_bytes(b"second model shard")
    bundle = tmp_path / "aven-model.avn"
    home = tmp_path / "home"
    home.mkdir()
    old_model = home / ".aven" / "models" / recovery.MODEL_FILENAME
    old_model.parent.mkdir(parents=True)
    old_model.write_bytes(b"old 0.6B model")
    monkeypatch.setattr(recovery.Path, "home", lambda: home)

    create_bundle(source, bundle, version="10.1.0", model_files=shards)
    manifest, payload = _read_bundle(bundle)
    assert set(recovery.MODEL_BUNDLE_PATHS).issubset(payload)
    assert all(isinstance(payload[path], Path) for path in recovery.MODEL_BUNDLE_PATHS)
    recovery.shutil.rmtree(payload.stage_dir)
    payload.stage_dir = None

    install_bundle(bundle, target_root=target, backup_dir=tmp_path / "backups")

    model_dir = home / ".aven" / "models"
    assert [
        (model_dir / Path(path).name).read_bytes()
        for path in recovery.MODEL_BUNDLE_PATHS
    ] == [b"first model shard", b"second model shard"]
    assert manifest["version"] == "10.1.0"
    assert not old_model.exists()
    backups = list((tmp_path / "backups").glob("*.avn"))
    assert len(backups) == 1
    _, backup_payload = _read_bundle(backups[0])
    assert recovery.MODEL_BUNDLE_PATH in backup_payload
    recovery.shutil.rmtree(backup_payload.stage_dir)


def test_two_shard_bundle_rejects_a_missing_shard(tmp_path):
    source = tmp_path / "source"
    make_core(source)
    shard = tmp_path / "qwen-part-1.gguf"
    shard.write_bytes(b"only one shard")

    with pytest.raises(RecoveryError, match="iki GGUF shard"):
        create_bundle(source, tmp_path / "incomplete.avn", model_files=[shard])


def test_model_manifest_rejects_a_partial_qwen_shard_set():
    manifest = _manifest(
        [_entry(recovery.MODEL_BUNDLE_PATHS[0], b"first model shard")]
    )

    with pytest.raises(RecoveryError, match="iki GGUF shard"):
        recovery._validate_manifest(manifest)


def test_recovery_model_payload_is_the_only_extra_allowed_path():
    recovery._safe_path(recovery.MODEL_BUNDLE_PATH)
    with pytest.raises(RecoveryError, match="Core dışında"):
        recovery._safe_path("models/other.gguf")


def test_model_bundle_refuses_to_start_when_disk_space_is_low(tmp_path, monkeypatch):
    source = tmp_path / "source"
    target = tmp_path / "target"
    make_core(source, "10.0.0")
    make_core(target, "8.0.0")
    model = tmp_path / "qwen.gguf"
    model.write_bytes(b"fixture")
    bundle = tmp_path / "aven-10.0-fast.avn"
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(recovery.Path, "home", lambda: home)
    create_bundle(source, bundle, model_file=model)
    monkeypatch.setattr(recovery.shutil, "disk_usage", lambda _path: type("Usage", (), {"free": 1})())

    with pytest.raises(RecoveryError, match="boş alan yetersiz"):
        install_bundle(bundle, target_root=target, backup_dir=tmp_path / "backups")

    assert '__version__ = "8.0.0"' in (target / "aven" / "__init__.py").read_text(encoding="utf-8")


def test_recovery_model_manifest_uses_its_separate_size_limit(monkeypatch):
    monkeypatch.setattr(recovery, "MAX_MODEL_BYTES", 16)
    manifest = _manifest([_entry(recovery.MODEL_BUNDLE_PATH, b"0123456789abcdef")])
    _, entries = recovery._validate_manifest(manifest)
    assert entries[0]["size"] == 16

    too_large = _manifest([_entry(recovery.MODEL_BUNDLE_PATH, b"x" * 17)])
    with pytest.raises(RecoveryError, match="boyutu geçersiz"):
        recovery._validate_manifest(too_large)


def test_recovery_rejects_manifest_path_traversal(tmp_path):
    bundle = tmp_path / "bad.avn"
    manifest = {
        "schema": 1,
        "kind": "aven-core-recovery",
        "product": "Aven",
        "version": "7.0.0",
        "files": [{"path": "../escape.py", "size": 0, "sha256": "0" * 64}],
    }
    with zipfile.ZipFile(bundle, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("payload/../escape.py", b"")

    with pytest.raises(RecoveryError):
        _read_bundle(bundle)


def test_recovery_source_does_not_allow_arbitrary_remote_urls(tmp_path):
    with pytest.raises(RecoveryError):
        install_bundle("https://example.com/aven.avn", target_root=tmp_path)


def test_recovery_rejects_noncanonical_github_download_url():
    with pytest.raises(RecoveryError, match="resmi Aven recovery URL"):
        _obtain_bundle(
            "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/other.avn"
        )



def test_recovery_rejects_unsafe_redirect_before_following_it():
    handler = _AllowlistedRedirectHandler()
    request = Request("https://github.com/GeceKusu-TR/Aven/releases/latest")

    with pytest.raises(RecoveryError, match="izinli GitHub adresi dışına"):
        handler.redirect_request(
            request,
            None,
            302,
            "Found",
            {},
            "http://127.0.0.1:8080/private",
        )


def test_recovery_allows_redirect_between_allowlisted_hosts():
    handler = _AllowlistedRedirectHandler()
    request = Request("https://github.com/GeceKusu-TR/Aven/releases/latest")

    redirected = handler.redirect_request(
        request,
        None,
        302,
        "Found",
        {},
        "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/recovery.avn",
    )

    assert redirected is not None
    assert redirected.full_url == (
        "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/recovery.avn"
    )


@pytest.mark.parametrize(
    "url",
    [
        "https://attacker@github.com/GeceKusu-TR/Aven/archive.avn",
        "https://github.com:444/GeceKusu-TR/Aven/archive.avn",
        "https://github.com.evil.example/GeceKusu-TR/Aven/archive.avn",
        "http://127.0.0.1/private",
    ],
)
def test_recovery_rejects_ambiguous_or_untrusted_remote_urls(url):
    assert not _allowed_remote_url(url)


def _manifest(entries, version="7.0.0"):
    return {"schema": 1, "kind": "aven-core-recovery", "product": "Aven", "version": version, "files": entries}


def _entry(path, data=b"x"):
    import hashlib
    return {"path": path, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


@pytest.mark.parametrize("value", [None, "", "   ", "../escape", "/absolute", "aven/../escape", "web/a.pyc", "aven/__pycache__/x.py"])
def test_recovery_safe_path_rejects_invalid_paths(value):
    with pytest.raises(RecoveryError):
        recovery._safe_path(value)


@pytest.mark.parametrize("raw", [
    None,
    [],
    {"schema": 2, "kind": "aven-core-recovery", "version": "7.0", "files": [{"path": "aven/a.py", "size": 0, "sha256": "0" * 64}]},
    _manifest([]),
    _manifest(["not-an-object"]),
    _manifest([{"path": "aven/a.py", "size": -1, "sha256": "0" * 64}]),
    _manifest([{"path": "aven/a.py", "size": 0, "sha256": "z" * 64}]),
    _manifest([_entry("aven/a.py"), _entry("aven/a.py")]),
    _manifest([_entry("aven/a.py")], version=" "),
])
def test_recovery_manifest_rejects_invalid_metadata(raw):
    with pytest.raises(RecoveryError):
        recovery._validate_manifest(raw)


def test_recovery_manifest_normalizes_digest_and_limits_total_size():
    entry = _entry("aven/a.py")
    entry["sha256"] = entry["sha256"].upper()
    _, checked = recovery._validate_manifest(_manifest([entry]))
    assert checked[0]["sha256"] == entry["sha256"].lower()

    entries = [
        {"path": f"aven/{index}.py", "size": recovery.MAX_FILE_BYTES, "sha256": "0" * 64}
        for index in range(recovery.MAX_BUNDLE_BYTES // recovery.MAX_FILE_BYTES + 1)
    ]
    with pytest.raises(RecoveryError, match="toplam boyut"):
        recovery._validate_manifest(_manifest(entries))


def test_recovery_version_and_bundle_file_iteration_handle_missing_and_filtered_files(tmp_path):
    assert recovery._version_from_root(tmp_path) == "unknown"
    (tmp_path / "aven").mkdir()
    (tmp_path / "aven" / "__init__.py").write_text("no version here", encoding="utf-8")
    assert recovery._version_from_root(tmp_path) == "unknown"
    (tmp_path / "aven" / "module.py").write_text("x = 1", encoding="utf-8")
    (tmp_path / "aven" / "ignored.pyc").write_bytes(b"compiled")
    try:
        (tmp_path / "aven" / "linked.py").symlink_to(tmp_path / "aven" / "module.py")
    except (OSError, NotImplementedError):
        pass
    found = {name for name, _ in recovery._iter_bundle_files(tmp_path)}
    assert "aven/module.py" in found
    assert "aven/ignored.pyc" not in found
    assert "aven/linked.py" not in found


def test_create_bundle_rejects_missing_empty_oversized_and_excessive_core(tmp_path, monkeypatch):
    with pytest.raises(RecoveryError, match="kökü bulunamadı"):
        create_bundle(tmp_path / "missing", tmp_path / "missing.avn")

    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(RecoveryError, match="dosyası bulunamadı"):
        create_bundle(empty, tmp_path / "empty.avn")

    oversized = tmp_path / "oversized"
    (oversized / "aven").mkdir(parents=True)
    (oversized / "aven" / "large.py").write_bytes(b"123")
    monkeypatch.setattr(recovery, "MAX_FILE_BYTES", 2)
    with pytest.raises(RecoveryError, match="çok büyük"):
        create_bundle(oversized, tmp_path / "large.avn")

    monkeypatch.setattr(recovery, "MAX_FILE_BYTES", 100)
    monkeypatch.setattr(recovery, "MAX_FILE_COUNT", 1)
    (oversized / "aven" / "second.py").write_text("x", encoding="utf-8")
    with pytest.raises(RecoveryError, match="dosya sayısı"):
        create_bundle(oversized, tmp_path / "many.avn")


def _write_zip(path, manifest_bytes, payloads=(), extra=()):
    with zipfile.ZipFile(path, "w") as archive:
        if manifest_bytes is not None:
            archive.writestr("manifest.json", manifest_bytes)
        for name, data in payloads:
            archive.writestr(name, data)
        for info, data in extra:
            archive.writestr(info, data)


def test_read_bundle_rejects_missing_oversized_and_non_zip_files(tmp_path, monkeypatch):
    with pytest.raises(RecoveryError, match="bulunamadı"):
        _read_bundle(tmp_path / "absent.avn")

    broken = tmp_path / "broken.avn"
    broken.write_bytes(b"not zip")
    with pytest.raises(RecoveryError, match="Geçerli"):
        _read_bundle(broken)

    monkeypatch.setattr(recovery, "MAX_BUNDLE_BYTES", 1)
    with pytest.raises(RecoveryError, match="çok büyük"):
        _read_bundle(broken)


def test_read_bundle_rejects_duplicate_manifest_unexpected_entries_and_symlinks(tmp_path):
    duplicate = tmp_path / "duplicate.avn"
    with zipfile.ZipFile(duplicate, "w") as archive:
        archive.writestr("manifest.json", b"{}")
        archive.writestr("manifest.json", b"{}")
    with pytest.raises(RecoveryError, match="tekrarlı"):
        _read_bundle(duplicate)

    unexpected = tmp_path / "unexpected.avn"
    _write_zip(unexpected, b"{}", extra=[("outside.txt", b"x")])
    with pytest.raises(RecoveryError, match="izin verilmeyen"):
        _read_bundle(unexpected)

    bad_path = tmp_path / "bad-path.avn"
    _write_zip(bad_path, b"{}", extra=[("payload/../escape.py", b"x")])
    with pytest.raises(RecoveryError):
        _read_bundle(bad_path)

    linked = tmp_path / "linked.avn"
    info = zipfile.ZipInfo("payload/aven/link.py")
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    _write_zip(linked, b"{}", extra=[(info, b"target")])
    with pytest.raises(RecoveryError, match="sembolik bağ"):
        _read_bundle(linked)


@pytest.mark.parametrize("manifest_bytes", [b"not-json", b"\xff"])
def test_read_bundle_rejects_unreadable_manifest(tmp_path, manifest_bytes):
    bundle = tmp_path / "bad-manifest.avn"
    _write_zip(bundle, manifest_bytes)
    with pytest.raises(RecoveryError, match="manifesti okunamadı"):
        _read_bundle(bundle)


def test_read_bundle_rejects_missing_tampered_and_unlisted_payload(tmp_path):
    manifest = _manifest([_entry("aven/a.py", b"expected")])
    missing = tmp_path / "missing-payload.avn"
    _write_zip(missing, json.dumps(manifest).encode())
    with pytest.raises(RecoveryError, match="dosyası eksik"):
        _read_bundle(missing)

    tampered = tmp_path / "tampered.avn"
    _write_zip(tampered, json.dumps(manifest).encode(), [("payload/aven/a.py", b"changed")])
    with pytest.raises(RecoveryError, match="eşleşmiyor"):
        _read_bundle(tampered)

    extra = tmp_path / "extra-payload.avn"
    _write_zip(extra, json.dumps(manifest).encode(), [
        ("payload/aven/a.py", b"expected"), ("payload/aven/extra.py", b"x")
    ])
    with pytest.raises(RecoveryError, match="manifest dışı"):
        _read_bundle(extra)


def test_remote_url_allowlist_requires_https_and_exact_hosts():
    assert recovery._allowed_remote_url("https://github.com/owner/repo/file")
    assert recovery._allowed_remote_url("https://raw.githubusercontent.com/a/b/c")
    for value in (
        "http://github.com/a", "https://example.com/a",
        "https://github.com.evil.example/a", "https://user@github.com/a",
    ):
        assert not recovery._allowed_remote_url(value)


def test_obtain_bundle_returns_resolved_local_path_without_download(tmp_path):
    bundle = tmp_path / "local.avn"
    bundle.touch()
    path, downloaded = recovery._obtain_bundle(bundle)
    assert path == bundle.resolve()
    assert downloaded is False


def test_obtain_remote_bundle_streams_from_allowlisted_host(tmp_path, monkeypatch):
    monkeypatch.setattr(recovery.Path, "home", lambda: tmp_path)
    class Response:
        headers = {"Content-Length": "3"}
        def __init__(self):
            self.chunks = iter([b"ab", b"c", b""])
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return None
        def geturl(self):
            return "https://raw.githubusercontent.com/owner/repo/bundle.avn"
        def read(self, _size):
            return next(self.chunks)
    class Opener:
        def open(self, request, timeout):
            assert request.full_url == recovery.DEFAULT_RECOVERY_URL
            assert timeout == 20
            return Response()
    monkeypatch.setattr(recovery, "build_opener", lambda handler: Opener())
    path, downloaded = recovery._obtain_bundle(recovery.DEFAULT_RECOVERY_URL)
    assert downloaded is True
    assert path.read_bytes() == b"abc"


def test_obtain_remote_bundle_rejects_bad_redirect_size_and_network_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(recovery.Path, "home", lambda: tmp_path)

    class Response:
        headers = {"Content-Length": "0"}
        def __init__(self, final_url, chunks=()):
            self.final_url = final_url
            self.chunks = iter([*chunks, b""])
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return None
        def geturl(self):
            return self.final_url
        def read(self, _size):
            return next(self.chunks)

    class Opener:
        response = None
        error = None
        def open(self, *_args, **_kwargs):
            if self.error:
                raise self.error
            return self.response
    opener = Opener()
    monkeypatch.setattr(recovery, "build_opener", lambda _handler: opener)

    opener.response = Response("https://example.com/bundle")
    with pytest.raises(RecoveryError, match="dışına"):
        recovery._obtain_bundle(recovery.DEFAULT_RECOVERY_URL)

    monkeypatch.setattr(recovery, "MAX_BUNDLE_BYTES", 2)
    opener.response = Response("https://github.com/owner/repo/bundle")
    opener.response.headers = {"Content-Length": "3"}
    with pytest.raises(RecoveryError, match="çok büyük"):
        recovery._obtain_bundle(recovery.DEFAULT_RECOVERY_URL)

    opener.response = Response("https://github.com/owner/repo/bundle", [b"abc"])
    with pytest.raises(RecoveryError, match="çok büyük"):
        recovery._obtain_bundle(recovery.DEFAULT_RECOVERY_URL)

    opener.error = RuntimeError("offline")
    with pytest.raises(RecoveryError, match="indirilemedi"):
        recovery._obtain_bundle(recovery.DEFAULT_RECOVERY_URL)


def test_install_bundle_checks_root_and_restores_files_after_partial_failure(tmp_path, monkeypatch):
    source = tmp_path / "source"
    target = tmp_path / "target"
    make_core(source, "7.0.0")
    make_core(target, "6.0.0")
    bundle = tmp_path / "update.avn"
    create_bundle(source, bundle, version="7.0.0")

    with pytest.raises(RecoveryError, match="Core kökü"):
        install_bundle(bundle, target_root=tmp_path / "absent", backup_dir=tmp_path / "backup")
    wrong_root = tmp_path / "not-core"
    wrong_root.mkdir()
    with pytest.raises(RecoveryError, match="Core kökü değil"):
        install_bundle(bundle, target_root=wrong_root, backup_dir=tmp_path / "backup")

    real_replace = recovery.os.replace
    failed = False
    def fail_once(src, dst):
        nonlocal failed
        if not failed and str(dst).endswith("profile.json"):
            failed = True
            raise OSError("disk full")
        return real_replace(src, dst)
    monkeypatch.setattr(recovery.os, "replace", fail_once)
    with pytest.raises(RecoveryError, match="geri alındı"):
        install_bundle(bundle, target_root=target, backup_dir=tmp_path / "backup")
    assert '__version__ = "6.0.0"' in (target / "aven" / "__init__.py").read_text(encoding="utf-8")
    assert (target / "data" / "profile.json").read_text(encoding="utf-8") == "{}\n"


def test_install_bundle_rejects_symlink_target_and_reports_download_source(tmp_path, monkeypatch):
    source = tmp_path / "source"
    target = tmp_path / "target"
    make_core(source, "7.0.0")
    make_core(target, "6.0.0")
    bundle = tmp_path / "update.avn"
    create_bundle(source, bundle)
    linked_target = target / "aven" / "old.py"
    linked_target.unlink()
    outside = tmp_path / "outside.py"
    outside.write_text("keep", encoding="utf-8")
    try:
        linked_target.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(RecoveryError, match="sembolik bağ"):
        install_bundle(bundle, target_root=target, backup_dir=tmp_path / "backup")

    linked_target.unlink()
    linked_target.write_text("old = True\n", encoding="utf-8")
    monkeypatch.setattr(recovery, "_obtain_bundle", lambda _source: (bundle, True))
    message = install_bundle("https://github.com/owner/repo/update.avn", target_root=target, backup_dir=tmp_path / "backup")
    assert "GitHub'dan indirildi" in message
    assert "push yapılmadı" in message


def test_recovery_defaults_backups_help_and_commands(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(recovery.Path, "home", lambda: tmp_path)
    monkeypatch.setenv("AVEN_INSTALL_DIR", str(tmp_path / "installed"))
    assert recovery._default_install_root() == (tmp_path / "installed").resolve()
    default_backup = recovery._backup_root()
    assert default_backup.is_dir()
    (default_backup / "one.avn").touch()
    assert recovery.list_backups() == [default_backup / "one.avn"]
    help_text = recovery.recovery_help()
    assert "aven core backups" in help_text
    assert "Yerel yedek sayısı: 1" in help_text

    monkeypatch.setattr(recovery, "install_bundle", lambda *_a, **_kw: "installed")
    recovery.recovery_command(["--latest"])
    assert "installed" in capsys.readouterr().out
    monkeypatch.setattr(recovery, "recovery_help", lambda: "help output")
    recovery.recovery_command([])
    assert "help output" in capsys.readouterr().out

    recovery.core_command(["backups"])
    assert "help output" in capsys.readouterr().out
    recovery.core_command(["install", "bundle.avn", "--root", str(tmp_path)])
    assert "installed" in capsys.readouterr().out

    with pytest.raises(SystemExit):
        recovery.core_command([])
    monkeypatch.setattr(recovery, "install_bundle", lambda *_a, **_kw: (_ for _ in ()).throw(RecoveryError("bad bundle")))
    with pytest.raises(SystemExit):
        recovery.core_command(["install", "bad.avn"])
    with pytest.raises(SystemExit):
        recovery.recovery_command(["--latest"])
