"""Portable terminal entry point for Windows and Android Termux."""

from __future__ import annotations

import sys
import ctypes
import os

from . import __version__
from .banner import ansi_enabled, colorize, render_startup_panel, set_ansi_enabled
from .cli import AvenApp


AVEN_BLUE = "\x1b[38;5;45m"
WHITE = "\x1b[97m"


def format_chat_turn(
    speaker: str,
    text: str,
    *,
    color: bool | None = None,
) -> str:
    """Render Aven's cyan output and the user's white terminal text."""

    tone = AVEN_BLUE if speaker == "Aven" else WHITE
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


def build_banner() -> str:
    display_version = ".".join(__version__.split(".")[:2])
    return (
        f"{render_startup_panel(version=display_version)}\n\n"
        "Türkçe web araştırması, yerel hafıza ve diyalog hazır.\n"
        "Örnekler: /ara Ankara | Benim adım Deniz | /yardım | /çık"
    )


def main() -> None:
    configure_console()
    app = AvenApp()
    print(build_banner())
    while not app.should_exit:
        try:
            message = input(input_prompt())
        except (EOFError, KeyboardInterrupt):
            print(format_chat_turn("Aven", "Görüşürüz."))
            break
        print(format_chat_turn("Aven", app.handle(message)))


if __name__ == "__main__":
    main()
