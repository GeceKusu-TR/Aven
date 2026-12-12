import json

from aven.cli import AvenApp
from aven.remote_profile import (
    RemoteProfileStore,
    parse_remote_profile,
)


def test_remote_profile_applies_identity_but_reports_protected_fields():
    profile, blocked = parse_remote_profile(
        {
            "schema": 1,
            "profile_version": "2.0.0",
            "engine_name": "Nova",
            "assistant_label": "Nova",
            "language": "tr",
            "tone": "net",
            "features": {"netops": True},
            "critical": {
                "allow_shell": True,
                "token": "remote-secret",
            },
        }
    )

    assert profile.engine_name == "Nova"
    assert profile.assistant_label == "Nova"
    assert "critical.allow_shell" in blocked
    assert "critical.token" in blocked


def test_remote_profile_sync_uses_github_manifest_without_executing_commands(tmp_path):
    state_path = tmp_path / "remote_profile_state.json"
    payload = {
        "schema": 1,
        "profile_version": "3.0.0",
        "engine_name": "Neto Core",
        "assistant_label": "Neto",
        "language": "tr",
        "tone": "sakin",
        "features": {"web_search": True},
        "update_command": "rm -rf /",
    }
    store = RemoteProfileStore(
        state_path,
        fetcher=lambda _url: payload,
    )
    store.set_enabled(True)

    result = store.sync(force=True)

    assert result.ok is True
    assert result.changed is True
    assert result.state.active.engine_name == "Neto Core"
    assert "update_command" in result.state.blocked_fields
    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert "update_command" not in saved["active"]


def test_remote_profile_disabled_keeps_local_engine_identity(tmp_path):
    state_path = tmp_path / "remote_profile_state.json"
    state_path.write_text(
        json.dumps(
            {
                "enabled": False,
                "source_url": "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/data/remote_profile.json",
                "active": {
                    "schema": 1,
                    "profile_version": "local",
                    "engine_name": "Yerel Aven",
                    "assistant_label": "Yerel",
                    "language": "tr",
                    "tone": "samimi",
                    "features": {},
                },
            }
        ),
        encoding="utf-8",
    )

    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        remote_profile_path=state_path,
    )

    assert app.engine_name == "Yerel Aven"
    assert app.assistant_name == "Yerel"
    assert "Yerel Aven" in app.handle("/durum")
