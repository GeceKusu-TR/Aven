import json
from pathlib import Path
import threading
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from aven.cli import AvenApp
from aven.netops import NetOpsEngine
from aven.sources import SourceDocument
from aven.web_server import _encode_json, create_server


class FakeSource:
    def __init__(self):
        self.calls = []

    def search(self, query):
        self.calls.append(query)
        return []


def run_server(tmp_path, *, netops=None, token=None, update_runner=None):
    web_root = Path(__file__).resolve().parents[1] / "web"
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        netops_engine=netops,
        update_runner=update_runner,
    )
    server = create_server(
        app,
        host="127.0.0.1",
        port=0,
        web_root=web_root,
        token=token,
        control_path=tmp_path / "core_control.json",
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return app, server, thread


def test_localhost_dashboard_and_health_endpoint(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        with urlopen(base + "/", timeout=2) as response:
            html = response.read().decode("utf-8")
        with urlopen(base + "/api/health", timeout=2) as response:
            health = json.loads(response.read().decode("utf-8"))

        assert "LOCAL OPERATOR" in html
        assert 'id="metric-learning"' in html
        assert 'id="chat-suggestions"' in html
        assert 'id="chat-status"' in html
        assert health["ok"] is True
        assert health["version"].startswith("7.")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_static_server_only_exposes_known_web_assets(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        with pytest.raises(HTTPError) as error:
            urlopen(f"http://127.0.0.1:{server.server_port}/__init__.py", timeout=2)

        assert error.value.code == 404
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_activity_endpoint_exposes_visible_server_operations(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        with urlopen(base + "/api/status", timeout=2):
            pass
        with urlopen(base + "/api/activity?limit=10", timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert payload["ok"] is True
        assert payload["events"]
        event = payload["events"][-1]
        assert event["path"] == "/api/status"
        assert event["method"] == "GET"
        assert event["status"] == 200
        assert event["duration_ms"] >= 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_status_reports_local_cpu_generation_runtime(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        with urlopen(
            f"http://127.0.0.1:{server.server_port}/api/status", timeout=2
        ) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert payload["resources"]["backend"] == "local-python"
        assert payload["resources"]["cpu_cores"] >= 1
        assert payload["resources"]["memory"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_profile_name_is_exposed_and_persisted_through_chat_api(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        request = Request(
            f"http://127.0.0.1:{server.server_port}/api/chat",
            data=json.dumps({"message": "/ad Deniz"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            chat = json.loads(response.read().decode("utf-8"))

        with urlopen(
            f"http://127.0.0.1:{server.server_port}/api/status", timeout=2
        ) as response:
            status = json.loads(response.read().decode("utf-8"))

        assert chat["user_name"] == "Deniz"
        assert status["user_name"] == "Deniz"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_conversation_api_returns_shared_chat_history(tmp_path):
    app, server, thread = run_server(tmp_path)
    app.handle("Merhaba")
    try:
        with urlopen(
            f"http://127.0.0.1:{server.server_port}/api/conversation?limit=12",
            timeout=2,
        ) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert payload["ok"] is True
        assert payload["turns"]
        assert {turn["role"] for turn in payload["turns"]} >= {"user", "assistant"}
        assert all(turn["text"] for turn in payload["turns"])
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_status_syncs_shared_topic_and_source_snapshot(tmp_path):
    app, server, thread = run_server(tmp_path)
    app.memory.save_session_snapshot(
        "Ankara",
        [
            SourceDocument(
                title="Ankara",
                url="https://example.test/ankara",
                text="Ankara Türkiye'nin başkentidir.",
            )
        ],
    )
    try:
        with urlopen(
            f"http://127.0.0.1:{server.server_port}/api/status", timeout=2
        ) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert payload["topic"] == "Ankara"
        assert payload["source_count"] == 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_netops_api_stays_separate_from_web_search(tmp_path):
    app, server, thread = run_server(
        tmp_path,
        netops=NetOpsEngine(resolver=lambda host: ["127.0.0.1"]),
    )
    try:
        query = urlencode({"request": "dns example.com"})
        with urlopen(
            f"http://127.0.0.1:{server.server_port}/api/netops?{query}",
            timeout=2,
        ) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert payload["ok"] is True
        assert "127.0.0.1" in payload["text"]
        assert app.source.calls == []
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_plugins_api_lists_working_builtin_modules(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        with urlopen(
            f"http://127.0.0.1:{server.server_port}/api/plugins", timeout=2
        ) as response:
            payload = json.loads(response.read().decode("utf-8"))

        names = {plugin["name"] for plugin in payload["plugins"]}
        assert {"NetOps Core", "Web Reader", "Android Tools", "Memory"} <= names
        assert all(plugin["source"] == "built-in" for plugin in payload["plugins"])
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_chat_api_keeps_adult_content_out_of_search(tmp_path):
    app, server, thread = run_server(tmp_path)
    try:
        body = json.dumps({"message": "porno video bul"}).encode("utf-8")
        request = Request(
            f"http://127.0.0.1:{server.server_port}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert "+18" in payload["reply"]
        assert app.source.calls == []
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_exit_chat_command_shuts_down_the_localhost_server(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        body = json.dumps({"message": "/exit"}).encode("utf-8")
        request = Request(
            f"http://127.0.0.1:{server.server_port}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))

        thread.join(timeout=2)
        assert payload["should_exit"] is True
        assert not thread.is_alive()
    finally:
        if thread.is_alive():
            server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_network_binding_requires_an_access_token(tmp_path):
    app = AvenApp(memory_path=tmp_path / "memory.db")

    with pytest.raises(ValueError, match="token"):
        create_server(app, host="0.0.0.0", port=0, web_root=Path("web"))


def test_network_binding_requires_tls_even_with_token(tmp_path):
    app = AvenApp(memory_path=tmp_path / "memory.db")

    with pytest.raises(ValueError, match="TLS"):
        create_server(
            app,
            host="0.0.0.0",
            port=0,
            web_root=Path("web"),
            token="test-token",
        )


def test_link_control_reports_and_updates_memory_training_settings(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        with urlopen(base + "/api/link/control", timeout=2) as response:
            initial = json.loads(response.read().decode("utf-8"))

        assert initial["ok"] is True
        assert initial["memory"]["learning_examples"] == 0
        assert initial["training"]["running"] is False
        assert initial["training"]["total"] == 4200
        assert initial["settings"]["memory_limit"] == 100000

        body = json.dumps(
            {
                "memory_limit": 2500,
                "training_limit": 3400,
                "training_delay_ms": 250,
                "training_budget_ms": 2,
            }
        ).encode("utf-8")
        request = Request(
            base + "/api/link/control",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            updated = json.loads(response.read().decode("utf-8"))

        assert updated["settings"] == {
            "memory_limit": 2500,
            "training_limit": 3400,
            "training_delay_ms": 250,
            "training_budget_ms": 2.0,
        }
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_control_preserves_training_limit_above_available_corpus(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        body = json.dumps({"training_limit": 6000}).encode("utf-8")
        request = Request(
            f"http://127.0.0.1:{server.server_port}/api/link/control",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert payload["settings"]["training_limit"] == 6000
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_restart_returns_acknowledgement_and_marks_server(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        body = b"{}"
        request = Request(
            f"http://127.0.0.1:{server.server_port}/api/link/restart",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert payload["ok"] is True
        assert payload["status"] == "restarting"
        assert "yeniden başlıyor" in payload["message"].casefold()
        assert server.restart_requested.is_set()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_training_endpoint_exposes_real_checkpoint_progress(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        body = json.dumps({"training_limit": 1, "training_delay_ms": 0}).encode("utf-8")
        request = Request(
            base + "/api/link/train",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            started = json.loads(response.read().decode("utf-8"))

        assert started["ok"] is True
        assert started["status"] in {"started", "already_running"}

        for _ in range(20):
            with urlopen(base + "/api/link/control", timeout=2) as response:
                progress = json.loads(response.read().decode("utf-8"))
            if not progress["training"]["running"]:
                break
            threading.Event().wait(0.02)

        assert progress["training"]["processed"] >= 1
        assert progress["memory"]["learning_examples"] >= 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_update_endpoint_uses_the_core_update_runner(tmp_path):
    _, server, thread = run_server(
        tmp_path,
        update_runner=lambda: "Güncelleme tamamlandı.",
    )
    try:
        request = Request(
            f"http://127.0.0.1:{server.server_port}/api/link/update",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))

        assert payload["ok"] is True
        assert payload["status"] == "updated"
        assert "Güncelleme tamamlandı" in payload["message"]
        assert payload["restart_required"] is True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)



def test_api_responses_prevent_mime_sniffing_and_json_html_embedding(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        with urlopen(
            f"http://127.0.0.1:{server.server_port}/api/health", timeout=2
        ) as response:
            assert response.headers["X-Content-Type-Options"] == "nosniff"
            assert response.headers["Content-Security-Policy"] == (
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
                "base-uri 'self'; frame-ancestors 'none'"
            )

        payload = {"message": "</script><img src=x onerror=alert(1)>&"}
        encoded = _encode_json(payload)

        assert b"<" not in encoded
        assert b">" not in encoded
        assert b"&" not in encoded
        assert json.loads(encoded.decode("utf-8")) == payload
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


from urllib.error import HTTPError

from aven.guardrails import ContentAction, GuardDecision
from aven.plugins import PluginError
from aven.web_server import MAX_REQUEST_BYTES, _RequestHandler, _is_loopback


def _api_call(server, path, *, method="GET", payload=None, body=None, headers=None):
    data = body
    if data is None and method != "GET":
        data = json.dumps(payload).encode("utf-8") if payload is not None else b""
    request_headers = dict(headers or {})
    if data is not None:
        request_headers.setdefault("Content-Type", "application/json")
    request = Request(
        f"http://127.0.0.1:{server.server_port}{path}",
        data=data,
        headers=request_headers,
        method=method,
    )
    try:
        response = urlopen(request, timeout=3)
    except HTTPError as error:
        response = error
    raw = response.read()
    try:
        decoded = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        decoded = raw
    return response.status, decoded


def test_loopback_allowlist_and_remote_token_authorization():
    assert _is_loopback("127.0.0.1")
    assert _is_loopback("localhost")
    assert _is_loopback("::1")
    assert not _is_loopback("192.0.2.1")

    class Handler:
        server = type("Server", (), {"access_token": "secret"})()
        client_address = ("192.0.2.1", 1234)
        headers = {}
        path = "/"
        @property
        def aven_server(self):
            return self.server
    handler = Handler()
    assert not _RequestHandler._authorized(handler)
    handler.headers = {"X-Aven-Token": "secret"}
    assert _RequestHandler._authorized(handler)
    handler.headers = {}
    handler.path = "/api/status?token=secret"
    assert _RequestHandler._authorized(handler)
    handler.path = "/api/status?token=wrong"
    assert not _RequestHandler._authorized(handler)
    handler.client_address = ("127.0.0.1", 1234)
    assert _RequestHandler._authorized(handler)


def test_server_creation_validates_binding_root_and_port(tmp_path):
    app = AvenApp(memory_path=tmp_path / "memory.db")
    with pytest.raises(ValueError, match="arayüzü bulunamadı"):
        create_server(app, web_root=tmp_path / "missing")
    with pytest.raises(ValueError, match="Port"):
        create_server(
            app, host="127.0.0.1", port=65536,
            web_root=Path(__file__).resolve().parents[1] / "web",
        )
    server = create_server(
        app, host="127.0.0.1", port=0, token="  allowed  ",
        web_root=Path(__file__).resolve().parents[1] / "web",
        control_path=tmp_path / "control.json",
    )
    try:
        assert server.access_token == "allowed"
    finally:
        server.server_close()


def test_get_routes_cover_link_status_commands_activity_doctor_capabilities(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        for path in (
            "/api/health",
            "/api/link/health",
            "/api/link/control",
            "/api/link/status",
            "/api/status",
            "/api/doctor",
            "/api/capabilities",
            "/api/plugins",
            "/api/activity?limit=not-a-number",
        ):
            status, payload = _api_call(server, path)
            assert status == 200, (path, payload)
            assert isinstance(payload, dict)
            if path == "/api/link/status":
                assert payload.get("protocol") == 1
            else:
                assert payload.get("ok") is True

        status, payload = _api_call(server, "/api/link/commands?device_id=unknown")
        assert status == 400 and payload["ok"] is False
        status, payload = _api_call(server, "/api/netops")
        assert status == 400 and "eksik" in payload["error"]
        status, payload = _api_call(server, "/api/unknown")
        assert status == 404
        status, payload = _api_call(server, "/not-a-page")
        assert status == 404
        status, payload = _api_call(server, "/%2e%2e/secret.txt")
        assert status == 404
        status, body = _api_call(server, "/")
        assert status == 200 and b"LOCAL OPERATOR" in body
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_plugins_endpoint_converts_registry_errors_to_422(tmp_path, monkeypatch):
    app, server, thread = run_server(tmp_path)
    monkeypatch.setattr(
        app.plugin_registry,
        "discover",
        lambda: (_ for _ in ()).throw(PluginError("bad manifest")),
    )
    try:
        status, payload = _api_call(server, "/api/plugins")
        assert status == 422
        assert payload == {"ok": False, "error": "bad manifest"}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_post_rejects_invalid_lengths_json_and_non_object_payloads(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        path = "/api/chat"
        assert _api_call(server, path, method="POST", body=b"")[0] == 413
        assert _api_call(
            server, path, method="POST", body=b"{}", headers={"Content-Length": "bad"}
        )[0] == 400
        assert _api_call(
            server, path, method="POST", body=b"x" * (MAX_REQUEST_BYTES + 1)
        )[0] == 413
        status, payload = _api_call(server, path, method="POST", body=b"{")
        assert status == 400 and "JSON" in payload["error"]
        status, payload = _api_call(server, path, method="POST", body=b"\xff")
        assert status == 400 and "JSON" in payload["error"]
        status, payload = _api_call(server, path, method="POST", payload=["not", "object"])
        assert status == 400 and "nesnesi" in payload["error"]
        status, payload = _api_call(server, "/api/no-such-route", method="POST", payload={})
        assert status == 404 and "bulunamadı" in payload["error"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_update_success_failure_and_exception_responses(tmp_path):
    app, server, thread = run_server(
        tmp_path, update_runner=lambda: "Güncelleme tamamlandı."
    )
    try:
        status, payload = _api_call(server, "/api/link/update", method="POST", payload={})
        assert status == 200 and payload["status"] == "updated"

        app.settings.update_runner = lambda: "Paket bulunamadı."
        status, payload = _api_call(server, "/api/link/update", method="POST", payload={})
        assert status == 422 and payload["status"] == "failed"

        def fail():
            raise OSError("offline")
        app.settings.update_runner = fail
        status, payload = _api_call(server, "/api/link/update", method="POST", payload={})
        assert status == 422 and "çalıştırılamadı" in payload["message"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_device_registration_status_command_queue_and_ack(tmp_path):
    _, server, thread = run_server(tmp_path)
    try:
        status, payload = _api_call(
            server, "/api/link/register", method="POST",
            payload={"device_id": "phone-1", "name": "Telefon", "capabilities": ["battery", "music"]},
        )
        assert status == 200 and payload["device"]["name"] == "Aven Telefon"
        status, payload = _api_call(
            server, "/api/link/status", method="POST",
            payload={"device_id": "phone-1", "battery_percent": 87, "charging": True,
                     "ram_total_bytes": 4096, "ram_available_bytes": 2048,
                     "media": {"state": "playing", "title": "Parça", "duration_ms": 1000}},
        )
        assert status == 200 and payload["device"]["battery_percent"] == 87

        status, payload = _api_call(
            server, "/api/link/command", method="POST",
            payload={"device_id": "phone-1", "action": "pause", "args": ""},
        )
        assert status == 200
        command_id = payload["command"]["command_id"]
        status, payload = _api_call(
            server, "/api/link/commands?device_id=phone-1",
        )
        assert status == 200 and payload["commands"][0]["command_id"] == command_id
        status, payload = _api_call(
            server, "/api/link/commands/result", method="POST",
            payload={"device_id": "phone-1", "command_id": command_id, "ok": True},
        )
        assert status == 200 and payload["result"]["accepted"] is True
        assert _api_call(
            server, "/api/link/commands/result", method="POST",
            payload={"device_id": "phone-1", "command_id": command_id, "ok": "yes"},
        )[0] == 400
        assert _api_call(
            server, "/api/link/register", method="POST",
            payload={"device_id": "", "name": "x", "capabilities": []},
        )[0] == 400
        assert _api_call(
            server, "/api/link/status", method="POST",
            payload={"device_id": "phone-1", "battery_percent": 101},
        )[0] == 400
        assert _api_call(
            server, "/api/link/command", method="POST",
            payload={"device_id": "phone-1", "action": "shell"},
        )[0] == 400
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_control_training_stop_and_rebuild_route_errors(tmp_path, monkeypatch):
    app, server, thread = run_server(tmp_path)
    server.control.start_training = lambda *, reset=False: "started"
    server.control.stop_training = lambda: "idle"
    app.enter_rebuild_mode = lambda *, confirmed: "Rebuild etkin." if confirmed else "no"
    try:
        assert _api_call(
            server, "/api/link/control", method="POST",
            payload={"settings": "not-an-object"},
        )[0] == 422
        status, payload = _api_call(
            server, "/api/link/control", method="POST",
            payload={"memory_limit": 5000},
        )
        assert status == 200 and payload["settings"]["memory_limit"] == 5000

        status, payload = _api_call(
            server, "/api/link/train", method="POST",
            payload={"training_limit": 12, "reset": True},
        )
        assert status == 200 and payload["status"] == "started"
        status, payload = _api_call(
            server, "/api/link/train", method="POST",
            payload={"training_budget_ms": 0},
        )
        assert status == 422
        status, payload = _api_call(
            server, "/api/link/train/stop", method="POST", payload={},
        )
        assert status == 200 and payload["status"] == "idle"

        assert _api_call(
            server, "/api/link/rebuild", method="POST", payload={},
        )[0] == 422
        monkeypatch.setattr(
            app, "enter_rebuild_mode",
            lambda **_kw: (_ for _ in ()).throw(ValueError("rebuild denied")),
        )
        assert _api_call(
            server, "/api/link/rebuild", method="POST", payload={"confirm": True},
        )[0] == 422
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_link_message_chat_and_netops_validation_and_guardrails(tmp_path, monkeypatch):
    app, server, thread = run_server(
        tmp_path, netops=NetOpsEngine(resolver=lambda _host: ["192.0.2.5"])
    )
    try:
        assert _api_call(
            server, "/api/link/message", method="POST", payload={"message": " "},
        )[0] == 400
        assert _api_call(
            server, "/api/link/message", method="POST", payload={"message": 5},
        )[0] == 400
        status, payload = _api_call(
            server, "/api/link/message", method="POST", payload={"message": "merhaba"},
        )
        assert status == 200 and "reply" in payload

        assert _api_call(
            server, "/api/chat", method="POST", payload={"message": 12},
        )[0] == 400
        status, payload = _api_call(
            server, "/api/chat", method="POST", payload={"message": "merhaba"},
        )
        assert status == 200 and "reply" in payload

        assert _api_call(
            server, "/api/netops", method="POST", payload={"request": " "},
        )[0] == 400
        status, payload = _api_call(
            server, "/api/netops", method="POST", payload={"request": "dns example.com"},
        )
        assert status == 200 and "192.0.2.5" in payload["text"]

        status, payload = _api_call(
            server, "/api/netops", method="POST", payload={"request": "porno ara"},
        )
        assert status == 200 and payload["action"] == "blocked"

        monkeypatch.setattr(
            app.guard, "inspect",
            lambda text: GuardDecision(ContentAction.MASK, text, "masked"),
        )
        status, payload = _api_call(
            server, "/api/netops", method="POST", payload={"request": "dns example.com"},
        )
        assert status == 200 and payload["text"].startswith("masked")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_netops_payload_returns_blocked_and_masked_guard_results(tmp_path, monkeypatch):
    app, server, thread = run_server(tmp_path)
    try:
        monkeypatch.setattr(
            app.guard, "inspect",
            lambda _text: GuardDecision(ContentAction.BLOCK, "", "blocked"),
        )
        # Exercise the response builder directly without opening an external network connection.
        from aven.web_server import _RequestHandler
        handler = object.__new__(_RequestHandler)
        handler.server = server
        result = handler._netops_payload("ignored")
        assert result["action"] == "blocked"
        assert result["text"] == "blocked"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
