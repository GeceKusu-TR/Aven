"""Read-only network diagnostics for the Aven NetOps engine."""

from __future__ import annotations

from dataclasses import dataclass
import os
import re
import socket
import subprocess
from typing import Callable
from urllib.parse import urlparse
from urllib.request import Request, urlopen


Resolver = Callable[[str], list[str]]
Connector = Callable[[tuple[str, int], float], object]
HttpFetcher = Callable[[str], tuple[int, str, str, str]]


@dataclass(frozen=True)
class NetOpsResult:
    action: str
    ok: bool
    text: str


def _resolve(host: str) -> list[str]:
    rows = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    return sorted({str(row[4][0]) for row in rows})


def _connect(address: tuple[str, int], timeout: float) -> object:
    return socket.create_connection(address, timeout=timeout)


def _fetch_http(url: str) -> tuple[int, str, str, str]:
    request = Request(
        url,
        headers={"User-Agent": "Aven-NetOps/9.0", "Accept": "text/plain,text/html"},
    )
    with urlopen(request, timeout=5) as response:
        content_type = response.headers.get_content_type()
        encoding = response.headers.get_content_charset() or "utf-8"
        body = response.read(8192).decode(encoding, errors="replace")
        return int(response.status), content_type, body, response.geturl()


class NetOpsEngine:
    """Expose bounded network checks without arbitrary shell execution."""

    HOST_PATTERN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")

    def __init__(
        self,
        *,
        resolver: Resolver | None = None,
        connector: Connector | None = None,
        http_fetcher: HttpFetcher | None = None,
    ) -> None:
        self._resolver = resolver or _resolve
        self._connector = connector or _connect
        self._http_fetcher = http_fetcher or _fetch_http

    @classmethod
    def _valid_host(cls, host: str) -> bool:
        return bool(host and len(host) <= 253 and cls.HOST_PATTERN.fullmatch(host))

    def execute(self, request: str) -> NetOpsResult:
        parts = (request or "").strip().split()
        if not parts:
            return NetOpsResult("help", True, self.help_text())
        action = parts[0].casefold()
        action = {
            "yardim": "help",
            "yardım": "help",
            "help": "help",
            "özet": "summary",
            "ozet": "summary",
            "kontrol": "check",
            "test": "check",
            "web": "http",
            "dns-ara": "dns",
            "ping-at": "ping",
        }.get(action, action)
        if action == "help":
            return NetOpsResult("help", True, self.help_text())
        if action in {"durum", "status", "summary"}:
            return NetOpsResult("summary", True, self.summary())
        if action == "check":
            if len(parts) != 2 or not self._valid_host(parts[1]):
                return NetOpsResult(action, False, "Kullanım: aven net kontrol <host>")
            return self.check(parts[1])
        if action in {"dns", "ping"}:
            if len(parts) != 2 or not self._valid_host(parts[1]):
                return NetOpsResult(action, False, "Geçersiz host adı.")
            return getattr(self, action)(parts[1])
        if action == "port":
            if len(parts) != 3 or not self._valid_host(parts[1]):
                return NetOpsResult(action, False, "Geçersiz host adı veya port.")
            try:
                port = int(parts[2])
            except ValueError:
                return NetOpsResult(action, False, "Port 1-65535 arasında bir sayı olmalı.")
            return self.port(parts[1], port)
        if action == "http":
            if len(parts) != 2:
                return NetOpsResult(action, False, "HTTP adresi eksik.")
            return self.http(parts[1])
        return NetOpsResult("help", False, self.help_text())

    def check(self, host: str) -> NetOpsResult:
        """Run one bounded DNS + HTTPS-port check against a single host."""
        if not self._valid_host(host):
            return NetOpsResult("check", False, "Geçersiz host adı.")
        try:
            addresses = self._resolver(host)
        except (OSError, socket.gaierror):
            return NetOpsResult("check", False, f"DNS çözülemedi: {host}")
        if not addresses:
            return NetOpsResult("check", False, f"DNS kaydı bulunamadı: {host}")

        connection = None
        try:
            connection = self._connector((addresses[0], 443), 2.0)
        except (OSError, socket.timeout):
            return NetOpsResult(
                "check", False,
                f"DNS çalışıyor: {', '.join(addresses)}\nHTTPS portu erişilemiyor: {host}:443",
            )
        finally:
            close = getattr(connection, "close", None)
            if close is not None:
                close()
        return NetOpsResult(
            "check", True,
            f"Ağ kontrolü başarılı: {host}\nDNS: {', '.join(addresses)}\nHTTPS: açık (443)",
        )

    def dns(self, host: str) -> NetOpsResult:
        if not self._valid_host(host):
            return NetOpsResult("dns", False, "Geçersiz host adı.")
        try:
            addresses = self._resolver(host)
        except (OSError, socket.gaierror):
            return NetOpsResult("dns", False, f"DNS çözülemedi: {host}")
        if not addresses:
            return NetOpsResult("dns", False, f"DNS kaydı bulunamadı: {host}")
        return NetOpsResult("dns", True, f"DNS: {host}\nAdresler: {', '.join(addresses)}")

    def ping(self, host: str) -> NetOpsResult:
        if not self._valid_host(host):
            return NetOpsResult("ping", False, "Geçersiz host adı.")
        flag = "-n" if os.name == "nt" else "-c"
        try:
            result = subprocess.run(
                ["ping", flag, "1", host],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return NetOpsResult("ping", False, "Ping çalıştırılamadı veya zaman aşımına uğradı.")
        output = (result.stdout or result.stderr).strip().splitlines()
        detail = output[-1].strip() if output else "Yanıt yok."
        return NetOpsResult("ping", result.returncode == 0, f"Ping {host}: {detail}")

    def port(self, host: str, port: int) -> NetOpsResult:
        if not self._valid_host(host):
            return NetOpsResult("port", False, "Geçersiz host adı.")
        if not 1 <= port <= 65535:
            return NetOpsResult("port", False, "Port 1-65535 arasında olmalı.")
        connection = None
        try:
            connection = self._connector((host, port), 2.0)
        except (OSError, socket.timeout):
            return NetOpsResult("port", False, f"Kapalı veya erişilemiyor: {host}:{port}")
        finally:
            close = getattr(connection, "close", None)
            if close is not None:
                close()
        return NetOpsResult("port", True, f"Açık: {host}:{port}")

    def http(self, url: str) -> NetOpsResult:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return NetOpsResult("http", False, "HTTP işlemi yalnızca http:// veya https:// kabul eder.")
        if parsed.username or parsed.password:
            return NetOpsResult("http", False, "Kullanıcı adı ve parola içeren URL kabul edilmedi.")
        try:
            status, content_type, body, final_url = self._http_fetcher(url)
        except (OSError, ValueError, TimeoutError):
            return NetOpsResult("http", False, "HTTP isteği başarısız veya zaman aşımına uğradı.")
        preview = " ".join(body.split())[:240] or "(gövde boş)"
        return NetOpsResult(
            "http",
            200 <= status < 400,
            f"HTTP {status} | {content_type} | {final_url}\n{preview}",
        )

    @staticmethod
    def summary() -> str:
        host = socket.gethostname()
        try:
            local_ip = socket.gethostbyname(host)
        except OSError:
            local_ip = "bilinmiyor"
        return f"NetOps durumu\nHost: {host}\nYerel IP: {local_ip}"

    @staticmethod
    def help_text() -> str:
        return (
            "Aven 9.0 Flash NetOps | Yerel ve sınırlı ağ tanılama\n"
            "aven net durum                         cihazın ağ özetini göster\n"
            "aven net kontrol <host>                DNS + HTTPS portunu denetle\n"
            "aven net dns <host>                    DNS adreslerini çöz\n"
            "aven net ping <host>                   tek ping denemesi yap\n"
            "aven net port <host> <port>            tek TCP portunu denetle\n"
            "aven net web <http(s)://adres>         HTTP durumunu ölç\n"
            "Sohbette aynı komutlar /net <komut> ... biçiminde kullanılabilir."
        )
