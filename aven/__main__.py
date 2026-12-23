"""Portable terminal entry point for Windows and Android Termux."""

from __future__ import annotations

import argparse
import ctypes
import os
from pathlib import Path
import ssl
import sys

from . import __version__
from .banner import ansi_enabled, colorize, render_startup_panel, set_ansi_enabled
from .incremental_learning import IncrementalLearner
from .link_identity import load_or_create
from .netops import NetOpsEngine
from .trainer import LocalCorpusTrainer


AVEN_BLUE = "\x1b[38;5;45m"
WHITE = "\x1b[97m"
AvenApp = None


def _load_app_class():
    global AvenApp
    if AvenApp is None:
        from .cli import AvenApp as loaded_app

        AvenApp = loaded_app
    return AvenApp


def resolve_web_binding(
    profile,
    requested_host: str | None = None,
    requested_port: int | None = None,
) -> tuple[str, int, bool]:
    """Resolve the web address without letting a disabled profile block ``serve``.

    A direct ``aven serve`` request is an explicit request to start the local
    interface.  When the saved profile has localhost disabled, keep that
    request safe by falling back to loopback instead of exposing the service
    or silently exiting.
    """

    forced_loopback = not profile.localhost_enabled and requested_host is None
    host = requested_host or ("127.0.0.1" if forced_loopback else profile.localhost_host)
    port = requested_port if requested_port is not None else profile.localhost_port
    return host, port, forced_loopback


def is_address_in_use_error(error: OSError) -> bool:
    """Recognize the platform-specific error raised for an occupied port."""

    return error.errno in {48, 98, 10048} or "address already in use" in str(
        error
    ).casefold()


def format_chat_turn(
    speaker: str,
    text: str,
    *,
    color: bool | None = None,
) -> str:
    """Render Aven's cyan output and the user's white terminal text."""

    tone = AVEN_BLUE if speaker.casefold() not in {"sen", "kullanıcı"} else WHITE
    return colorize(f"{speaker}: {text}", tone, enabled=color)


def input_prompt(*, color: bool | None = None) -> str:
    """Keep the prompt and the text typed after it white."""

    if color is None:
        color = ansi_enabled()
    if not color:
        return "Sen: "
    return f"{WHITE}Sen: "


def _enable_windows_ansi() -> bool:
    if os.name != "nt":
        return True

    try:
        kernel32 = ctypes.windll.kernel32
        stdout_handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(stdout_handle, ctypes.byref(mode)):
            return False
        if not kernel32.SetConsoleMode(stdout_handle, mode.value | 0x0004):
            return False
        kernel32.SetConsoleOutputCP(65001)
        return True
    except (AttributeError, OSError, TypeError):
        return False


def configure_console(streams=None) -> None:
    for stream in streams or (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")
    set_ansi_enabled(_enable_windows_ansi())


def build_banner(
    engine_name: str = "Aven",
    mode_label: str = "VERIFIED MODE",
    device_name: str | None = None,
    user_name: str | None = None,
) -> str:
    display_version = (
        "10.0"
        if __version__.startswith("10.0.")
        else ".".join(__version__.split(".")[:2])
    )
    return (
        f"{render_startup_panel(version=display_version, engine_name=engine_name, mode_label=mode_label, device_name=device_name, user_name=user_name)}\n\n"
        "Aven 9.0 Fast yerel sohbeti, kaynak kontrollü web araştırması ve NetOps.\n"
        "Örnekler: /ara Ankara | Benim adım Deniz | /yardım | /çık"
    )


def serve_web(argv: list[str] | None = None) -> None:
    """Run the responsive localhost interface on top of the Aven core."""

    from .web_server import create_server

    parser = argparse.ArgumentParser(prog="aven serve")
    parser.add_argument(
        "--host",
        default=os.getenv("AVEN_WEB_HOST"),
        help="Bağlanılacak adres; varsayılan yalnızca bu cihazdır.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("AVEN_WEB_PORT")) if os.getenv("AVEN_WEB_PORT") else None,
        help="Web portu (varsayılan: 8765).",
    )
    parser.add_argument(
        "--token",
        default=os.getenv("AVEN_WEB_TOKEN"),
        help="Yerel ağ erişimi için erişim tokenı.",
    )
    parser.add_argument(
        "--tls-cert",
        default=os.getenv("AVEN_WEB_TLS_CERT"),
        help="Harici ağ erişimi için TLS sertifikası PEM dosyası.",
    )
    parser.add_argument(
        "--tls-key",
        default=os.getenv("AVEN_WEB_TLS_KEY"),
        help="Harici ağ erişimi için TLS özel anahtarı PEM dosyası.",
    )
    options = parser.parse_args(argv)
    if bool(options.tls_cert) != bool(options.tls_key):
        parser.error("--tls-cert ve --tls-key birlikte verilmelidir.")
    tls_context = None
    if options.tls_cert and options.tls_key:
        tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls_context.minimum_version = ssl.TLSVersion.TLSv1_2
        tls_context.load_cert_chain(options.tls_cert, options.tls_key)
    configure_console()
    app_class = _load_app_class()
    profile_app = app_class()
    host, port, forced_loopback = resolve_web_binding(
        profile_app.device_profile,
        options.host,
        options.port,
    )
    if forced_loopback:
        print(
            "Aven localhost profilde kapalı; açıkça 'aven serve' istendiği için "
            "yalnızca bu cihazda (127.0.0.1) başlatılıyor."
        )
    display_host = "127.0.0.1" if host == "0.0.0.0" else host
    while True:
        app = app_class()
        try:
            server = create_server(
                app,
                host=host,
                port=port,
                token=options.token,
                ssl_context=tls_context,
            )
        except OSError as error:
            if not is_address_in_use_error(error):
                raise
            print(
                f"Aven localhost zaten çalışıyor veya {display_host}:{port} "
                "portu başka bir süreç tarafından kullanılıyor. "
                "Aven Link mevcut Core'a bağlanabilir."
            )
            break
        print(build_banner(app.engine_name, app.mode_label, app.device_name, app.user_name))
        scheme = "https" if tls_context is not None else "http"
        print(f"\nAven localhost hazır: {scheme}://{display_host}:{server.server_port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nAven localhost kapatıldı.")
            break
        finally:
            should_restart = server.restart_requested.is_set()
            server.server_close()
        if not should_restart:
            print("\nAven localhost kapatıldı.")
            break
        print("Aven yeniden başladı.", flush=True)


def link_token(argv: list[str] | None = None) -> None:
    """Create or display the explicit Aven Link pairing token."""

    parser = argparse.ArgumentParser(prog="aven link-token")
    parser.add_argument("--path", type=Path, default=None)
    parser.add_argument("--name", default=None)
    parser.add_argument("--show", action="store_true")
    options = parser.parse_args(argv)
    identity = load_or_create(options.path, name=options.name)
    print(identity.safe_summary())
    if options.show:
        print(f"Token: {identity.token}")


def train_local(argv: list[str] | None = None) -> None:
    """Train the bounded local profile from a JSON corpus and resume safely."""

    project_root = Path(__file__).resolve().parent.parent
    default_source = project_root / "data" / "turkish_dialogue_corpus.json"
    default_state = Path.home() / ".aven" / "training_state.json"
    default_memory = Path.home() / ".aven" / "memory.db"
    parser = argparse.ArgumentParser(prog="aven train")
    parser.add_argument("--source", type=Path, default=default_source)
    parser.add_argument("--checkpoint", type=Path, default=default_state)
    parser.add_argument("--delay-ms", type=int, default=100)
    parser.add_argument("--budget-ms", type=float, default=4.0)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--reset", action="store_true")
    options = parser.parse_args(argv)
    configure_console()
    learner = IncrementalLearner(default_memory, step_budget_ms=options.budget_ms)
    trainer = LocalCorpusTrainer(
        learner,
        options.source,
        checkpoint_path=options.checkpoint,
        delay_ms=options.delay_ms,
        reset=options.reset,
    )
    print("Aven yerel eğitim başladı.")
    print(f"Kaynak: {trainer.source_path}")
    print(f"İlerleme: {trainer.index}/{len(trainer.records)} | CPU bütçesi: {options.budget_ms:g} ms")
    try:
        stats = trainer.run(max_examples=options.limit)
    except KeyboardInterrupt:
        print(f"\nEğitim durduruldu. Checkpoint: {options.checkpoint}")
        return
    print(
        f"Eğitim ilerlemesi: {stats.index}/{stats.total} | "
        f"bu çalışmada: {stats.processed} | "
        f"durum: {'tamamlandı' if stats.completed else 'bekliyor'}"
    )


def rebuild_mode(argv: list[str] | None = None) -> None:
    """Enter the local experimental mode from Termux with explicit confirmation."""

    parser = argparse.ArgumentParser(prog="aven rebuild")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="onayı komut satırından açıkça ver",
    )
    options = parser.parse_args(argv)
    configure_console()
    app = _load_app_class()(status_output=print)
    if options.yes:
        print(app.enter_rebuild_mode(confirmed=True))
    else:
        print(app.confirm_rebuild_mode())


def netops_command(argv: list[str] | None = None, *, engine: NetOpsEngine | None = None) -> int:
    """Run the same bounded NetOps engine from Termux or a desktop terminal."""

    request = " ".join(argv or [])
    result = (engine or NetOpsEngine()).execute(request)
    print(result.text)
    return 0 if result.ok else 2


def main(argv: list[str] | None = None) -> None:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0].casefold() in {".recovery", "recovery"}:
        from .recovery import recovery_command

        recovery_command(arguments[1:])
        return
    if arguments and arguments[0].casefold() == "core":
        from .recovery import core_command

        core_command(arguments[1:])
        return
    if arguments and arguments[0].casefold() in {"serve", "web"}:
        serve_web(arguments[1:])
        return
    if arguments and arguments[0].casefold() in {"net", "netops", "network"}:
        raise SystemExit(netops_command(arguments[1:]))
    if arguments and arguments[0].casefold() in {"train", "egit", "eğit"}:
        train_local(arguments[1:])
        return
    if arguments and arguments[0].casefold() in {"rebuild", "rebuild-mode"}:
        rebuild_mode(arguments[1:])
        return
    if arguments and arguments[0].casefold() in {"link-token", "linktoken"}:
        link_token(arguments[1:])
        return
    configure_console()
    app = _load_app_class()(status_output=print)
    print(build_banner(app.engine_name, app.mode_label, app.device_name, app.user_name))
    while not app.should_exit:
        try:
            message = input(input_prompt())
        except (EOFError, KeyboardInterrupt):
            print(format_chat_turn(app.assistant_name, "Görüşürüz."))
            break
        print(format_chat_turn(app.assistant_name, app.handle(message)))


if __name__ == "__main__":
    main()
