import json
from pathlib import Path
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from aven.cli import AvenApp
from aven.link import LinkRegistry
from aven.web_server import _is_loopback, create_server


class FakeSource:
    def search(self, _query):
        return []


class FakeModel:
    def reply(self, _message, _session):
        return "Test yanıtı."


def start_server(tmp_path, *, token=None, rebuild_mode_path=None):
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        rebuild_mode_path=rebuild_mode_path,
    )
    app.dialogue.local_model = FakeModel()
    server = create_server(
        app,
        host="127.0.0.1",
        port=0,
        web_root=Path(__file__).resolve().parents[1] / "web",
        token=token,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return app, server, thread


def request_json(base, path, *, method="GET", payload=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["X-Aven-Token"] = token
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        base + path,
        data=data,
        headers=headers,
        method=method,
    )
    with urlopen(request, timeout=2) as response:
        return json.loads(response.read().decode("utf-8"))


def test_link_registry_replaces_status_for_the_same_device():
    registry = LinkRegistry()

    registered = registry.register(
        "phone-1",
        "Aven Telefon",
        ["battery", "charging", "ram", "media", "messages"],
    )
    registry.update_status(
        "phone-1",
        {
            "battery_percent": 74,
            "charging": True,
            "ram_total_bytes": 8_000,
            "ram_available_bytes": 3_000,
            "media": {"state": "playing", "title": "Deneme"},
        },
    )

    snapshot = registry.snapshot("phone-1")

    assert registered["name"] == "Aven Telefon"
    assert len(snapshot["devices"]) == 1
    assert snapshot["devices"][0]["battery_percent"] == 74
    assert snapshot["devices"][0]["charging"] is True
    assert snapshot["devices"][0]["media"]["title"] == "Deneme"


def test_link_http_flow_registers_status_messages_and_media_commands(tmp_path):
    _, server, thread = start_server(tmp_path)
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        health = request_json(base, "/api/link/health")
        registered = request_json(
            base,
            "/api/link/register",
            method="POST",
            payload={
                "device_id": "phone-1",
                "name": "Aven Telefon",
                "capabilities": ["battery", "messages"],
            },
        )
        status = request_json(
            base,
            "/api/link/status",
            method="POST",
            payload={
                "device_id": "phone-1",
                "battery_percent": 80,
                "charging": False,
                "ram_total_bytes": 10_000,
                "ram_available_bytes": 4_000,
            },
        )
        message = request_json(
            base,
            "/api/link/message",
            method="POST",
            payload={"device_id": "phone-1", "message": "merhaba"},
        )
        queued = request_json(
            base,
            "/api/link/command",
            method="POST",
            payload={"device_id": "phone-1", "action": "pause"},
        )
        commands = request_json(base, "/api/link/commands?device_id=phone-1")

        assert health["protocol"] == 1
        assert registered["device"]["name"] == "Aven Telefon"
        assert status["device"]["battery_percent"] == 80
        assert message["reply"]
        assert queued["command"]["action"] == "pause"
        assert commands["commands"][0]["action"] == "pause"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_loopback_does_not_require_token_when_configured(tmp_path):
    _, server, thread = start_server(tmp_path, token="secret-token")
    try:
        health = request_json(
            f"http://127.0.0.1:{server.server_port}", "/api/link/health"
        )

        assert health["name"] == "Aven Core"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_rebuild_mode_requires_confirmation_and_persists_locally(tmp_path):
    app, server, thread = start_server(
        tmp_path,
        rebuild_mode_path=tmp_path / "mode_state.json",
    )
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        health = request_json(base, "/api/link/health")
        rebuilt = request_json(
            base,
            "/api/link/rebuild",
            method="POST",
            payload={"confirm": True},
        )
        after = request_json(base, "/api/link/health")

        assert health["mode_label"] == "VERIFIED MODE"
        assert rebuilt["mode"] == "rebuild"
        assert rebuilt["mode_label"] == "REBUILD MODE"
        assert after["mode_label"] == "REBUILD MODE"
        assert "REBUILD MODE" in app.handle("/durum")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_loopback_detection_keeps_lan_requests_distinct():
    assert _is_loopback("127.0.0.1")
    assert _is_loopback("::1")
    assert not _is_loopback("192.168.1.20")


def test_link_rejects_oversized_payload_before_app_handling(tmp_path):
    _, server, thread = start_server(tmp_path)
    try:
        with pytest.raises(HTTPError) as error:
            request_json(
                f"http://127.0.0.1:{server.server_port}",
                "/api/link/message",
                method="POST",
                payload={"device_id": "phone-1", "message": "x" * 40_000},
            )

        assert error.value.code == 413
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
