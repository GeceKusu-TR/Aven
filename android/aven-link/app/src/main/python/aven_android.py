"""Embedded Aven Core runtime for the Aven Android application."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import threading
import time

_lock = threading.RLock()
_server = None
_thread = None
_stop_requested = False
_startup_error = None


def _serve(core_root: str, home: str) -> None:
    global _server, _startup_error
    os.environ["HOME"] = home
    os.environ["AVEN_WEB_HOST"] = "127.0.0.1"
    Path(home, ".aven").mkdir(parents=True, exist_ok=True)
    if core_root not in sys.path:
        sys.path.insert(0, core_root)

    try:
        from aven.cli import AvenApp
        from aven.web_server import create_server

        while True:
            app = AvenApp()
            server = create_server(
                app,
                host="127.0.0.1",
                port=8765,
                web_root=Path(core_root) / "web",
                control_path=Path(home) / ".aven" / "core_control.json",
            )
            with _lock:
                _server = server
                _startup_error = None
            server.serve_forever()
            restart = server.restart_requested.is_set()
            server.server_close()
            with _lock:
                _server = None
                if _stop_requested or not restart:
                    return
    except BaseException as error:
        with _lock:
            _startup_error = f"{type(error).__name__}: {error}"
            _server = None


def start_server(core_root: str, home: str) -> str:
    global _thread, _stop_requested, _startup_error
    with _lock:
        if _server is not None:
            return "Aven Core zaten çalışıyor."
        if _thread is not None and _thread.is_alive():
            raise RuntimeError("Aven Core başlatılıyor.")
        _stop_requested = False
        _startup_error = None
        _thread = threading.Thread(
            target=_serve,
            args=(core_root, home),
            name="AvenCoreServer",
            daemon=True,
        )
        _thread.start()

    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        with _lock:
            if _server is not None:
                return f"Aven Core hazır: 127.0.0.1:{_server.server_port}"
            if _startup_error:
                raise RuntimeError(_startup_error)
        if _thread is not None and not _thread.is_alive():
            raise RuntimeError("Aven Core başlatılamadı.")
        time.sleep(0.1)
    raise TimeoutError("Aven Core 30 saniyede başlamadı.")


def stop_server() -> str:
    global _server, _thread, _stop_requested
    with _lock:
        server = _server
        thread = _thread
        _stop_requested = True
    if server is not None:
        server.shutdown()
    if thread is not None and thread.is_alive():
        thread.join(timeout=5)
    with _lock:
        _server = None
        _thread = None
    return "Aven Core kapatıldı."
