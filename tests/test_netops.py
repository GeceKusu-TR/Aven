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
