import json
from pathlib import Path
import threading
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pytest

from aven.cli import AvenApp
from aven.netops import NetOpsEngine
from aven.sources import SourceDocument
from aven.web_server import create_server


class FakeSource:
    def __init__(self):
        self.calls = []

    def search(self, query):
        self.calls.append(query)
        return []


def run_server(tmp_path, *, netops=None, token=None):
    web_root = Path(__file__).resolve().parents[1] / "web"
    app = AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        netops_engine=netops,
    )
    server = create_server(
        app,
        host="127.0.0.1",
        port=0,
        web_root=web_root,
        token=token,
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
        assert health["ok"] is True
        assert health["version"].startswith("6.")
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
