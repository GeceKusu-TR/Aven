"""Small, local-only web bridge for the Aven core."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import platform
import ssl
import threading
from time import perf_counter, sleep
from typing import Any, cast
from urllib.parse import parse_qs, unquote, urlparse

from . import __version__
from .activity import ActivityLog
from .cli import AvenApp
from .core_control import CoreControl
from .guardrails import ContentAction
from .link import LinkError, LinkRegistry, PROTOCOL_VERSION
from .plugins import PluginError
from .system_info import collect_system_info


DEFAULT_WEB_ROOT = Path(__file__).resolve().parent.parent / "web"
MAX_REQUEST_BYTES = 32_000
STATIC_ASSETS = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js",
    "/styles.css": "styles.css",
}
STATIC_CONTENT_TYPES = {
    "index.html": "text/html; charset=utf-8",
    "app.js": "text/javascript; charset=utf-8",
    "styles.css": "text/css; charset=utf-8",
}
BUILTIN_MODULES = (
    {
        "name": "NetOps Core",
        "version": __version__,
        "capabilities": ["netops"],
        "commands": ["net", "durum"],
        "providers": ["dns", "ping", "tcp"],
        "description": "DNS, ping, TCP port ve HTTP tanılama araçları.",
        "source": "built-in",
        "status": "active",
    },
    {
        "name": "Web Reader",
        "version": __version__,
        "capabilities": ["web"],
        "commands": ["ara", "oku"],
        "providers": ["duckduckgo", "wikipedia"],
        "description": "Web sayfalarını güvenli sınırlarla okuyup metne dönüştürür.",
        "source": "built-in",
        "status": "active",
    },
    {
        "name": "Android Tools",
        "version": __version__,
        "capabilities": ["android"],
        "commands": ["cihaz", "pil"],
        "providers": ["termux-api"],
        "description": "Root gerektirmeden Termux:API yeteneklerini raporlar.",
        "source": "built-in",
        "status": "active",
    },
    {
        "name": "Audio",
        "version": __version__,
        "capabilities": ["android"],
        "commands": ["müzik", "ses"],
        "providers": ["termux-media-player", "termux-volume", "termux-tts-speak"],
        "description": "Yerel müzik, ses seviyesi ve Türkçe seslendirme.",
        "source": "built-in",
        "status": "active",
    },
    {
        "name": "Memory",
        "version": __version__,
        "capabilities": ["memory"],
        "commands": ["hafiza", "not", "gecmis"],
        "providers": ["sqlite"],
        "description": "Yerel konuşma geçmişi, notlar ve hatırlatıcıları yönetir.",
        "source": "built-in",
        "status": "active",
    },
)


def _is_loopback(host: str) -> bool:
    return host in {"127.0.0.1", "localhost", "::1"}


def _encode_json(payload: dict[str, Any]) -> bytes:
    serialized = json.dumps(payload, ensure_ascii=False)
    # Keep JSON safe when it is inspected or embedded by browser tooling.
    serialized = serialized.replace("&", r"\u0026")
    serialized = serialized.replace("<", r"\u003c").replace(">", r"\u003e")
    return serialized.encode("utf-8")


class AvenWebServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        address: tuple[str, int],
        app: AvenApp,
        web_root: Path,
        token: str | None,
        control_path: Path | None,
        ssl_context: ssl.SSLContext | None,
    ) -> None:
        self.aven_app = app
        self.web_root = web_root.resolve()
        self.access_token = token.strip() if token else None
        self.activity = ActivityLog()
        self.link = LinkRegistry()
        self.control = CoreControl(app, settings_path=control_path)
        self.restart_requested = threading.Event()
        self._serve_started = False
        super().__init__(address, _RequestHandler)
        if ssl_context is not None:
            self.socket = ssl_context.wrap_socket(self.socket, server_side=True)

    def serve_forever(self, poll_interval: float = 0.5) -> None:
        self._serve_started = True
        try:
            # Plain HTTP is local-only; create_server enforces TLS plus a token off-device.
            super().serve_forever(poll_interval)  # NOSONAR(S5332)
        finally:
            self._serve_started = False

    def request_restart(self) -> None:
        self.restart_requested.set()
        print("Aven yeniden başlıyor...", flush=True)
        if self._serve_started:
            threading.Thread(
                target=self._shutdown_for_restart,
                name="aven-web-restart",
                daemon=True,
            ).start()

    def _shutdown_for_restart(self) -> None:
        # The response must reach Aven Link before serve_forever is stopped.
        sleep(0.05)
        self.shutdown()

    def server_close(self) -> None:
        self.control.shutdown()
        super().server_close()


class _RequestHandler(BaseHTTPRequestHandler):
    server_version = "AvenLocalhost/7.0"

    @property
    def aven_server(self) -> AvenWebServer:
        return cast(AvenWebServer, self.server)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def handle_one_request(self) -> None:
        started = perf_counter()
        self._response_status = 200
        self._activity_detail = ""
        try:
            super().handle_one_request()
        finally:
            request_path = getattr(self, "path", "")
            parsed = urlparse(request_path)
            if parsed.path.startswith("/api/") and parsed.path != "/api/activity":
                self.aven_server.activity.record(
                    method=getattr(self, "command", "GET"),
                    path=parsed.path,
                    status=self._response_status,
                    duration_ms=(perf_counter() - started) * 1000,
                    detail=self._activity_detail or parsed.path,
                )

    def _authorized(self) -> bool:
        expected = self.aven_server.access_token
        if expected is None or _is_loopback(self.client_address[0]):
            return True
        provided = self.headers.get("X-Aven-Token", "")
        if provided == expected:
            return True
        query_token = parse_qs(urlparse(self.path).query).get("token", [""])[0]
        return query_token == expected

    def _send_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
        self._response_status = status
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
            "base-uri 'self'; frame-ancestors 'none'",
        )
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = _encode_json(payload)
        self._send_bytes(body, "application/json; charset=utf-8", status)

    def _send_error_json(self, message: str, status: int = 400) -> None:
        self._send_json({"ok": False, "error": message}, status)

    def _serve_static(self, path: str) -> None:
        asset_name = STATIC_ASSETS.get(unquote(path))
        if asset_name is None:
            self._send_error_json("Sayfa bulunamadı.", 404)
            return
        candidate = (self.aven_server.web_root / asset_name).resolve()
        try:
            candidate.relative_to(self.aven_server.web_root)
        except ValueError:
            self._send_error_json("Dosya yolu geçersiz.", 404)
            return
        if not candidate.is_file():
            self._send_error_json("Sayfa bulunamadı.", 404)
            return
        try:
            body = candidate.read_bytes()
        except OSError:
            self._send_error_json("Sayfa okunamadı.", 500)
            return
        self._send_bytes(body, STATIC_CONTENT_TYPES[asset_name])

    def _status_payload(self) -> dict[str, Any]:
        app = self.aven_server.aven_app
        app.refresh_remote_profile()
        app.sync_shared_session()
        system = collect_system_info()
        generation = app.last_local_generation
        runtime = app.local_generator.runtime_info()
        return {
            "ok": True,
            "version": __version__,
            "engine_name": app.engine_name,
            "assistant_name": app.assistant_name,
            "user_name": app.user_name,
            "mode": app.mode,
            "mode_label": app.mode_label,
            "platform": platform.system() or "unknown",
            "address": f"127.0.0.1:{self.aven_server.server_port}",
            "memory_records": app.memory.count(),
            "conversation_turns": app.memory.conversation_count(),
            "source_count": len(app.session.last_sources),
            "topic": app.session.last_topic or "",
            "resources": {
                **runtime,
                "cpu": system.cpu,
                "memory": system.memory,
                "last_generation": generation.as_dict() if generation else None,
            },
        }

    def _netops_payload(self, request: str) -> dict[str, Any]:
        app = self.aven_server.aven_app
        decision = app.guard.inspect(request)
        if decision.action is ContentAction.BLOCK:
            return {"ok": False, "action": "blocked", "text": decision.message}
        clean_request = decision.sanitized
        result = app.netops_engine.execute(clean_request)
        text = result.text
        if decision.action is ContentAction.MASK:
            text = f"{decision.message}\n{text}"
        return {"ok": result.ok, "action": result.action, "text": text}

    def _plugins_payload(self) -> list[dict[str, Any]]:
        try:
            plugins = self.aven_server.aven_app.plugin_registry.discover()
        except PluginError as exc:
            raise ValueError(str(exc)) from exc
        custom = [
            {
                "name": plugin.name,
                "version": plugin.version,
                "capabilities": list(plugin.capabilities),
                "description": plugin.description,
                "commands": list(plugin.commands),
                "providers": list(plugin.providers),
                "source": "manifest",
                "status": "available",
            }
            for plugin in plugins
        ]
        return [dict(module) for module in BUILTIN_MODULES] + custom

    def do_GET(self) -> None:
        if not self._authorized():
            self._send_error_json("Aven erişim tokenı gerekli.", 401)
            return
        parsed = urlparse(self.path)
        if parsed.path == "/api/link/health":
            self._activity_detail = "Aven Link sağlık kontrolü"
            app = self.aven_server.aven_app
            app.refresh_remote_profile()
            self._send_json(
                {
                    "ok": True,
                    "protocol": PROTOCOL_VERSION,
                    "name": f"{app.engine_name} Core",
                    "assistant_name": app.assistant_name,
                    "user_name": app.user_name,
                    "mode": app.mode,
                    "mode_label": app.mode_label,
                    "version": __version__,
                }
            )
            return
        if parsed.path == "/api/link/control":
            self._activity_detail = "Aven Core kontrol durumu okundu"
            self._send_json(
                {
                    "ok": True,
                    "protocol": PROTOCOL_VERSION,
                    **self.aven_server.control.snapshot(),
                }
            )
            return
        if parsed.path == "/api/link/status":
            device_id = parse_qs(parsed.query).get("device_id", [None])[0]
            self._activity_detail = "Aven Link cihaz durumu okundu"
            self._send_json(self.aven_server.link.snapshot(device_id))
            return
        if parsed.path == "/api/link/commands":
            device_id = parse_qs(parsed.query).get("device_id", [""])[0]
            try:
                commands = self.aven_server.link.commands(device_id)
            except LinkError as exc:
                self._send_error_json(str(exc), 400)
                return
            self._activity_detail = "Aven Link komutları okundu"
            self._send_json(
                {"ok": True, "protocol": PROTOCOL_VERSION, "commands": commands}
            )
            return
        if parsed.path == "/api/health":
            self._activity_detail = "Sağlık kontrolü"
            self._send_json({"ok": True, "version": __version__})
            return
        if parsed.path == "/api/status":
            self._activity_detail = "Durum ve kaynaklar okundu"
            self._send_json(self._status_payload())
            return
        if parsed.path == "/api/activity":
            raw_limit = parse_qs(parsed.query).get("limit", ["40"])[0]
            try:
                limit = int(raw_limit)
            except ValueError:
                limit = 40
            self._send_json(
                {
                    "ok": True,
                    "events": [
                        event.as_dict()
                        for event in self.aven_server.activity.recent(limit)
                    ],
                }
            )
            return
        if parsed.path == "/api/conversation":
            raw_limit = parse_qs(parsed.query).get("limit", ["12"])[0]
            try:
                limit = max(1, min(int(raw_limit), 50))
            except ValueError:
                limit = 12
            turns = self.aven_server.aven_app.memory.recent_conversation(limit)
            self._send_json(
                {
                    "ok": True,
                    "turns": [
                        {
                            "role": turn.role,
                            "text": turn.text,
                            "created_at": turn.created_at,
                        }
                        for turn in turns
                    ],
                }
            )
            return
        if parsed.path == "/api/doctor":
            self._activity_detail = "Tanılama çalıştırıldı"
            self._send_json({"ok": True, "text": self.aven_server.aven_app.doctor.run()})
            return
        if parsed.path == "/api/capabilities":
            self._activity_detail = "Android yetenekleri okundu"
            self._send_json(
                {"ok": True, "text": self.aven_server.aven_app.android_tools.capabilities()}
            )
            return
        if parsed.path == "/api/plugins":
            self._activity_detail = "Modül listesi okundu"
            try:
                plugins = self._plugins_payload()
            except ValueError as exc:
                self._send_json({"ok": False, "error": str(exc)}, 422)
                return
            self._send_json({"ok": True, "plugins": plugins})
            return
        if parsed.path == "/api/netops":
            request = parse_qs(parsed.query).get("request", [""])[0]
            if not request:
                self._send_error_json("NetOps isteği eksik.")
                return
            self._activity_detail = "NetOps sorgusu çalıştırıldı"
            self._send_json(self._netops_payload(request))
            return
        self._serve_static(parsed.path)

    def do_POST(self) -> None:
        if not self._authorized():
            self._send_error_json("Aven erişim tokenı gerekli.", 401)
            return
        length_text = self.headers.get("Content-Length", "0")
        try:
            length = int(length_text)
        except ValueError:
            self._send_error_json("İstek boyutu geçersiz.")
            return
        if length <= 0 or length > MAX_REQUEST_BYTES:
            self._send_error_json("İstek boyutu sınırı aşıldı.", 413)
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_error_json("JSON gövdesi okunamadı.")
            return
        if not isinstance(payload, dict):
            self._send_error_json("JSON nesnesi gerekli.")
            return

        parsed = urlparse(self.path)
        if parsed.path == "/api/link/update":
            try:
                message = str(self.aven_server.aven_app.settings.update_runner())
            except Exception as exc:
                message = f"Güncelleme çalıştırılamadı: {exc}"
            failed_markers = (
                "başarısız",
                "çalıştırılamadı",
                "bulunamadı",
                "yalnızca termux",
            )
            updated = not any(marker in message.casefold() for marker in failed_markers)
            self._activity_detail = "Aven GitHub güncellemesi çalıştırıldı"
            self._send_json(
                {
                    "ok": updated,
                    "status": "updated" if updated else "failed",
                    "message": message,
                    "restart_required": updated,
                },
                200 if updated else 422,
            )
            return
        if parsed.path == "/api/link/control":
            try:
                settings = self.aven_server.control.update(payload)
            except (TypeError, ValueError) as exc:
                self._send_error_json(str(exc), 422)
                return
            self._activity_detail = "Aven Core kontrol ayarları güncellendi"
            self._send_json(
                {
                    "ok": True,
                    "protocol": PROTOCOL_VERSION,
                    "message": "Aven Core ayarları kaydedildi.",
                    "settings": settings,
                    **self.aven_server.control.snapshot(),
                }
            )
            return
        if parsed.path == "/api/link/train":
            try:
                if any(
                    key in payload
                    for key in (
                        "memory_limit",
                        "training_limit",
                        "training_delay_ms",
                        "training_budget_ms",
                        "settings",
                    )
                ):
                    self.aven_server.control.update(payload)
                status = self.aven_server.control.start_training(
                    reset=bool(payload.get("reset", False))
                )
            except (TypeError, ValueError) as exc:
                self._send_error_json(str(exc), 422)
                return
            self._activity_detail = "Aven Core yerel eğitimi başlatıldı"
            self._send_json(
                {
                    "ok": True,
                    "protocol": PROTOCOL_VERSION,
                    "status": status,
                    "message": (
                        "Aven eğitimi başladı."
                        if status == "started"
                        else "Aven eğitimi zaten çalışıyor."
                    ),
                    **self.aven_server.control.snapshot(),
                }
            )
            return
        if parsed.path == "/api/link/train/stop":
            status = self.aven_server.control.stop_training()
            self._activity_detail = "Aven Core yerel eğitimi durduruldu"
            self._send_json(
                {
                    "ok": True,
                    "protocol": PROTOCOL_VERSION,
                    "status": status,
                    "message": "Aven eğitimi durduruluyor.",
                    **self.aven_server.control.snapshot(),
                }
            )
            return
        if parsed.path == "/api/link/restart":
            self._activity_detail = "Aven Core yeniden başlatma istendi"
            self._send_json(
                {
                    "ok": True,
                    "protocol": PROTOCOL_VERSION,
                    "status": "restarting",
                    "message": "Aven yeniden başlıyor...",
                }
            )
            self.aven_server.request_restart()
            return
        if parsed.path == "/api/link/rebuild":
            if payload.get("confirm") is not True:
                self._send_error_json(
                    "Rebuild Mode geçişi için açık onay gerekli.",
                    422,
                )
                return
            app = self.aven_server.aven_app
            try:
                message = app.enter_rebuild_mode(confirmed=True)
            except ValueError as exc:
                self._send_error_json(str(exc), 422)
                return
            self._activity_detail = "Aven Rebuild Mode etkinleştirildi"
            self._send_json(
                {
                    "ok": True,
                    "protocol": PROTOCOL_VERSION,
                    "status": "rebuild",
                    "mode": app.mode,
                    "mode_label": app.mode_label,
                    "message": message,
                }
            )
            return
        if parsed.path == "/api/link/register":
            try:
                device = self.aven_server.link.register(
                    payload.get("device_id"),
                    payload.get("name"),
                    payload.get("capabilities", []),
                )
            except LinkError as exc:
                self._send_error_json(str(exc), 400)
                return
            self._activity_detail = "Aven Link cihazı kaydedildi"
            self._send_json(
                {"ok": True, "protocol": PROTOCOL_VERSION, "device": device}
            )
            return
        if parsed.path == "/api/link/status":
            device_id = payload.get("device_id")
            status_payload = {
                key: value for key, value in payload.items() if key != "device_id"
            }
            try:
                device = self.aven_server.link.update_status(device_id, status_payload)
            except LinkError as exc:
                self._send_error_json(str(exc), 400)
                return
            self._activity_detail = "Aven Link cihaz durumu güncellendi"
            self._send_json(
                {"ok": True, "protocol": PROTOCOL_VERSION, "device": device}
            )
            return
        if parsed.path == "/api/link/message":
            message = payload.get("message")
            if not isinstance(message, str) or not message.strip():
                self._send_error_json("message metni gerekli.")
                return
            app = self.aven_server.aven_app
            app.refresh_remote_profile()
            reply = app.handle(message)
            self._activity_detail = "Aven Link mesajı işlendi"
            self._send_json(
                {
                    "ok": True,
                    "protocol": PROTOCOL_VERSION,
                    "reply": reply,
                    "assistant_name": app.assistant_name,
                    "user_name": app.user_name,
                    "mode": app.mode,
                    "mode_label": app.mode_label,
                    "should_exit": app.should_exit,
                }
            )
            return
        if parsed.path == "/api/link/command":
            try:
                command = self.aven_server.link.queue_command(
                    payload.get("device_id"),
                    payload.get("action"),
                    payload.get("args", ""),
                )
            except LinkError as exc:
                self._send_error_json(str(exc), 400)
                return
            self._activity_detail = "Aven Link medya komutu kuyruğa alındı"
            self._send_json(
                {"ok": True, "protocol": PROTOCOL_VERSION, "command": command}
            )
            return
        if parsed.path == "/api/link/commands/result":
            ok = payload.get("ok")
            if not isinstance(ok, bool):
                self._send_error_json("ok doğru/yanlış olmalı.")
                return
            try:
                result = self.aven_server.link.acknowledge(
                    payload.get("device_id"),
                    payload.get("command_id"),
                    ok=ok,
                )
            except LinkError as exc:
                self._send_error_json(str(exc), 400)
                return
            self._activity_detail = "Aven Link medya komutu onaylandı"
            self._send_json(
                {"ok": True, "protocol": PROTOCOL_VERSION, "result": result}
            )
            return
        if parsed.path == "/api/chat":
            message = payload.get("message")
            if not isinstance(message, str):
                self._send_error_json("message metni gerekli.")
                return
            app = self.aven_server.aven_app
            app.refresh_remote_profile()
            previous_generation = app.last_local_generation
            reply = app.handle(message)
            self._activity_detail = (
                "Yerel cümle üretimi çalıştı"
                if app.last_local_generation is not previous_generation
                else "Yerel diyalog işlendi"
            )
            should_exit = app.should_exit
            self._send_json(
                {
                    "ok": True,
                    "reply": reply,
                    "assistant_name": app.assistant_name,
                    "user_name": app.user_name,
                    "mode": app.mode,
                    "mode_label": app.mode_label,
                    "should_exit": should_exit,
                }
            )
            if should_exit:
                # Let the response finish before stopping serve_forever().
                threading.Thread(
                    target=self.aven_server.shutdown,
                    name="aven-web-shutdown",
                    daemon=True,
                ).start()
            return
        if parsed.path == "/api/netops":
            request = payload.get("request")
            if not isinstance(request, str) or not request.strip():
                self._send_error_json("NetOps isteği eksik.")
                return
            self._activity_detail = "NetOps sorgusu çalıştırıldı"
            self._send_json(self._netops_payload(request))
            return
        self._send_error_json("API yolu bulunamadı.", 404)


def create_server(
    app: AvenApp,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    web_root: Path | None = None,
    token: str | None = None,
    control_path: Path | None = None,
    ssl_context: ssl.SSLContext | None = None,
) -> AvenWebServer:
    """Create the localhost web server without changing device system state."""

    if not _is_loopback(host):
        if not (token and token.strip()):
            raise ValueError("Yerel ağ erişimi için bir token gerekli.")
        if ssl_context is None:
            raise ValueError("Yerel ağ erişimi için TLS sertifikası gerekli.")
    root = (web_root or DEFAULT_WEB_ROOT).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Web arayüzü bulunamadı: {root}")
    if not 0 <= port <= 65535:
        raise ValueError("Port 0-65535 arasında olmalı.")
    return AvenWebServer((host, port), app, root, token, control_path, ssl_context)
