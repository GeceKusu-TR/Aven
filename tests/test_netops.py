from aven.netops import NetOpsEngine


def test_dns_returns_resolved_addresses_without_web_search():
    engine = NetOpsEngine(resolver=lambda host: ["93.184.216.34"])

    result = engine.execute("dns example.com")

    assert result.ok is True
    assert "93.184.216.34" in result.text
    assert result.action == "dns"


def test_netops_rejects_shell_like_hostnames():
    called = []
    engine = NetOpsEngine(resolver=lambda host: called.append(host) or ["127.0.0.1"])

    result = engine.execute("dns example.com; whoami")

    assert result.ok is False
    assert "geçersiz" in result.text.lower()
    assert called == []


def test_port_check_rejects_invalid_port_before_connecting():
    called = []
    engine = NetOpsEngine(connector=lambda address, timeout: called.append(address))

    result = engine.execute("port example.com 70000")

    assert result.ok is False
    assert "port" in result.text.lower()
    assert called == []


def test_http_probe_requires_http_or_https():
    engine = NetOpsEngine(http_fetcher=lambda url: (200, "text/plain", "ok", url))

    result = engine.execute("http file:///etc/passwd")

    assert result.ok is False
    assert "http" in result.text.lower()


import email.message
from types import SimpleNamespace

import aven.netops as netops


def test_execute_empty_unknown_and_malformed_commands_return_help_or_errors():
    engine = NetOpsEngine()

    assert engine.execute("").action == "help"
    assert engine.execute("nope").action == "help"
    assert engine.execute("dns").ok is False
    assert engine.execute("ping a b").ok is False
    assert engine.execute("port example.com").ok is False
    assert engine.execute("port example.com abc").ok is False
    assert engine.execute("http").text == "HTTP adresi eksik."


def test_dns_handles_invalid_empty_and_oserror_results():
    assert NetOpsEngine().dns("bad host").ok is False
    assert NetOpsEngine(resolver=lambda _host: []).dns("example.com").text.startswith(
        "DNS kaydı bulunamadı"
    )

    def fail(_host):
        raise OSError("offline")

    assert NetOpsEngine(resolver=fail).dns("example.com").text.startswith(
        "DNS çözülemedi"
    )


def test_ping_covers_platform_command_and_success_and_failure(monkeypatch):
    calls = []
    outcomes = iter([
        SimpleNamespace(returncode=0, stdout="one\nreply received", stderr=""),
        SimpleNamespace(returncode=1, stdout="", stderr="ping: unreachable"),
        SimpleNamespace(returncode=1, stdout="", stderr=""),
    ])
    monkeypatch.setattr(netops.subprocess, "run", lambda command, **kwargs: calls.append((command, kwargs)) or next(outcomes))
    engine = NetOpsEngine()

    good = engine.ping("example.com")
    bad = engine.ping("example.com")
    empty = engine.ping("example.com")

    assert good.ok and "reply received" in good.text
    assert not bad.ok and "unreachable" in bad.text
    assert not empty.ok and "Yanıt yok" in empty.text
    assert calls[0][0][:3] == ["ping", "-n" if netops.os.name == "nt" else "-c", "1"]
    assert calls[0][1]["timeout"] == 5


def test_ping_handles_missing_binary_and_timeout(monkeypatch):
    engine = NetOpsEngine()
    for error in (OSError("missing"), netops.subprocess.TimeoutExpired("ping", 5)):
        monkeypatch.setattr(netops.subprocess, "run", lambda *_a, _error=error, **_k: (_ for _ in ()).throw(_error))
        assert not engine.ping("example.com").ok
    assert not engine.ping("bad host").ok


def test_port_closes_connections_and_handles_connector_failures():
    class Connection:
        closed = False

        def close(self):
            self.closed = True

    connection = Connection()
    engine = NetOpsEngine(connector=lambda _address, _timeout: connection)
    assert engine.port("example.com", 443).ok
    assert connection.closed

    for error in (OSError("refused"), netops.socket.timeout("slow")):
        def fail(_address, _timeout, error=error):
            raise error
        assert not NetOpsEngine(connector=fail).port("example.com", 443).ok

    assert not engine.port("bad host", 443).ok
    assert not engine.port("example.com", 0).ok
    assert not engine.port("example.com", 65536).ok


def test_http_validates_credentials_fetch_errors_status_and_empty_body():
    engine = NetOpsEngine(http_fetcher=lambda url: (204, "text/plain", "  \n ", url))
    assert engine.http("file:///tmp/x").ok is False
    assert engine.http("https://user:pass@example.com/").ok is False
    assert engine.http("https://example.com/").ok is True
    assert "(gövde boş)" in engine.http("https://example.com/").text

    failure = NetOpsEngine(
        http_fetcher=lambda _url: (_ for _ in ()).throw(TimeoutError("slow"))
    ).http("https://example.com")
    assert not failure.ok

    assert not NetOpsEngine(
        http_fetcher=lambda url: (404, "text/html", "missing", url)
    ).http("https://example.com").ok


def test_http_command_routes_to_http_probe():
    result = NetOpsEngine(http_fetcher=lambda url: (200, "text/plain", "ok", url)).execute(
        "http https://example.com"
    )
    assert result.action == "http" and result.ok


def test_summary_resolves_local_ip_or_reports_unknown(monkeypatch):
    monkeypatch.setattr(netops.socket, "gethostname", lambda: "test-host")
    monkeypatch.setattr(netops.socket, "gethostbyname", lambda _host: "192.0.2.4")
    assert "192.0.2.4" in NetOpsEngine.summary()

    def fail(_host):
        raise OSError("no dns")
    monkeypatch.setattr(netops.socket, "gethostbyname", fail)
    assert "bilinmiyor" in NetOpsEngine.summary()


def test_internal_resolver_deduplicates_addresses_and_connector_delegates(monkeypatch):
    rows = [
        (None, None, None, None, ("192.0.2.2", 0)),
        (None, None, None, None, ("192.0.2.1", 0)),
        (None, None, None, None, ("192.0.2.2", 0)),
    ]
    monkeypatch.setattr(netops.socket, "getaddrinfo", lambda *_a, **_k: rows)
    assert netops._resolve("example.com") == ["192.0.2.1", "192.0.2.2"]

    calls = []
    sentinel = object()
    monkeypatch.setattr(netops.socket, "create_connection", lambda address, timeout: calls.append((address, timeout)) or sentinel)
    assert netops._connect(("example.com", 443), 1.5) is sentinel
    assert calls == [(("example.com", 443), 1.5)]


def test_internal_http_fetch_sets_headers_decodes_and_returns_final_url(monkeypatch):
    headers = email.message.Message()
    headers["Content-Type"] = "text/plain; charset=latin-1"

    class Response:
        status = 202
        def __init__(self):
            self.headers = headers
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return None
        def read(self, limit):
            assert limit == 8192
            return bytes([99, 97, 102, 233])
        def geturl(self):
            return "https://example.com/final"

    captured = []
    monkeypatch.setattr(netops, "urlopen", lambda request, timeout: captured.append((request, timeout)) or Response())
    assert netops._fetch_http("https://example.com") == (
        202, "text/plain", "café", "https://example.com/final"
    )
    request, timeout = captured[0]
    assert request.get_header("User-agent") == "Aven-NetOps/10.0"
    assert timeout == 5
