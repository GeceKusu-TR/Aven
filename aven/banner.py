"""Terminal-friendly Aven logo and startup banner."""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil


PIXEL_LOGO_PATH = Path(__file__).resolve().parent.parent / "data" / "aven_logo.ansi"
ANSI_SGR = re.compile(r"\x1b\[[0-9;]*m")
ANSI_CELL = re.compile(
    r"\x1b\[38;2;(\d+);(\d+);(\d+)m"
    r"\x1b\[48;2;(\d+);(\d+);(\d+)m▀"
)
_ANSI_ENABLED: bool | None = None


def set_ansi_enabled(enabled: bool) -> None:
    """Set whether the active console can interpret ANSI color sequences."""

    global _ANSI_ENABLED
    _ANSI_ENABLED = enabled


def _color_enabled() -> bool:
    if _ANSI_ENABLED is not None:
        return _ANSI_ENABLED
    return not os.getenv("NO_COLOR")


def ansi_enabled() -> bool:
    """Return whether terminal output should include ANSI color sequences."""

    return _color_enabled()


def colorize(text: str, code: str, *, enabled: bool | None = None) -> str:
    """Apply a terminal color without leaking escape codes to plain consoles."""

    if enabled is None:
        enabled = ansi_enabled()
    return f"{code}{text}\x1b[0m" if enabled else text


def _plain_logo_lines(content: str) -> list[str]:
    """Turn colored ANSI cells into a sparse fallback for plain consoles."""

    rows: list[str] = []
    for line in content.splitlines():
        cells: list[str] = []
        cursor = 0
        for match in ANSI_CELL.finditer(line):
            gap = ANSI_SGR.sub("", line[cursor : match.start()])
            cells.append(gap)
            top = sum(int(match.group(index)) for index in (1, 2, 3))
            bottom = sum(int(match.group(index)) for index in (4, 5, 6))
            cells.append("#" if max(top, bottom) > 45 else " ")
            cursor = match.end()
        cells.append(ANSI_SGR.sub("", line[cursor:]))
        rows.append("".join(cells).rstrip() if cells else "")
    return rows or ["Aven"]


def _read_logo_lines(color: bool) -> list[str]:
    if not PIXEL_LOGO_PATH.exists():
        return ["Aven"]

    content = PIXEL_LOGO_PATH.read_text(encoding="utf-8").lstrip("\ufeff")
    if not color:
        return _plain_logo_lines(content)
    return content.splitlines() or ["Aven"]


def render_logo_lines(color: bool | None = None) -> list[str]:
    """Return the real PNG-derived logo as terminal-ready lines."""

    if color is None:
        color = PIXEL_LOGO_PATH.exists() and _color_enabled()
    return _read_logo_lines(bool(color))


def render_logo(color: bool | None = None) -> str:
    """Render the Aven mark with ANSI color when the terminal supports it."""

    if color is None:
        color = PIXEL_LOGO_PATH.exists() and not os.getenv("NO_COLOR")
    if not color or not PIXEL_LOGO_PATH.exists():
        return "Aven"

    lines = _read_logo_lines(True)
    visible_width = max(
        (len(ANSI_SGR.sub("", line)) for line in lines),
        default=0,
    )
    terminal_width = shutil.get_terminal_size((120, 40)).columns
    padding = max(0, terminal_width - visible_width - 2)
    return "\n".join((" " * padding) + line for line in lines)


def render_startup_panel(
    *,
    version: str = "9.0 Flash",
    engine_name: str = "Aven",
    mode_label: str = "VERIFIED MODE",
    device_name: str | None = None,
    user_name: str | None = None,
    color: bool | None = None,
    terminal_width: int | None = None,
) -> str:
    """Render the compact text-only startup dashboard."""

    if color is None:
        color = _color_enabled()
    from .system_info import (
        collect_startup_capabilities,
        collect_system_info,
        render_startup_dashboard,
    )

    return render_startup_dashboard(
        collect_system_info(),
        collect_startup_capabilities(),
        version=version,
        engine_name=engine_name,
        mode_label=mode_label,
        device_name=device_name,
        user_name=user_name,
        color=color,
        terminal_width=terminal_width,
    )
