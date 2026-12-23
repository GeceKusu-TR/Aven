"""Portable system details for Aven's terminal startup panel."""

from __future__ import annotations

from dataclasses import dataclass
import ctypes
import getpass
import os
from pathlib import Path
import platform
import shutil
from typing import Callable

from .sources import web_dependencies_available


@dataclass(frozen=True)
class SystemInfo:
    platform: str
    python: str
    shell: str
    terminal: str
    cpu: str
    memory: str
    web: str


@dataclass(frozen=True)
class StartupCapability:
    """A capability state shown at startup without claiming a live probe."""

    label: str
    state: str
    detail: str


def _format_gb(value: int) -> str:
    return f"{value / (1024**3):.1f}"


def _windows_memory() -> str | None:
    if os.name != "nt":
        return None

    try:
        class MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatusEx()
        status.dwLength = ctypes.sizeof(MemoryStatusEx)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            used = status.ullTotalPhys - status.ullAvailPhys
            return f"{_format_gb(used)} / {_format_gb(status.ullTotalPhys)} GB"
    except (AttributeError, OSError, TypeError):
        return None
    return None


def _linux_memory() -> str | None:
    meminfo = Path("/proc/meminfo")
    if not meminfo.exists():
        return None

    try:
        values: dict[str, int] = {}
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition(":")
            number = value.strip().split(maxsplit=1)[0]
            values[key] = int(number) * 1024
        total = values.get("MemTotal")
        available = values.get("MemAvailable")
        if total is not None and available is not None:
            return f"{_format_gb(total - available)} / {_format_gb(total)} GB"
    except (OSError, ValueError, IndexError):
        return None
    return None


def _memory_text() -> str:
    return _windows_memory() or _linux_memory() or "bilinmiyor"


def _shell_name() -> str:
    if os.name == "nt":
        if os.environ.get("PSModulePath"):
            return "PowerShell"
        return Path(os.environ.get("COMSPEC", "cmd")).name
    return Path(os.environ.get("SHELL", "sh")).name


def collect_system_info() -> SystemInfo:
    """Collect display-safe details without requiring third-party packages."""

    system = platform.system() or "Bilinmiyor"
    release = platform.release()
    machine = platform.machine()
    platform_name = " ".join(part for part in (system, release, machine) if part)
    terminal_size = shutil.get_terminal_size((120, 40))
    cpu_count = os.cpu_count() or 0

    return SystemInfo(
        platform=platform_name,
        python=platform.python_version(),
        shell=_shell_name(),
        terminal=f"{terminal_size.columns}x{terminal_size.lines}",
        cpu=f"{cpu_count} logical çekirdek" if cpu_count else "bilinmiyor",
        memory=_memory_text(),
        web="DuckDuckGo + Türkçe Wikipedia",
    )


def collect_startup_capabilities(
    *,
    command_finder: Callable[[str], str | None] | None = None,
) -> tuple[StartupCapability, ...]:
    """Report local subsystems Aven can verify without making a network call."""

    find_command = command_finder or shutil.which
    try:
        memory_root = Path.home() / ".aven"
        memory_ready = memory_root.exists() or os.access(memory_root.parent, os.W_OK)
    except OSError:
        memory_ready = False

    if web_dependencies_available():
        web_state = StartupCapability(
            "Ağ & arama",
            "HAZIR",
            "DuckDuckGo + Türkçe Wikipedia",
        )
    else:
        web_state = StartupCapability(
            "Ağ & arama",
            "EKSİK",
            "requests ve BeautifulSoup kurulmalı",
        )

    audio_commands = (
        "termux-media-player",
        "termux-tts-speak",
        "termux-speech-to-text",
    )
    try:
        available_audio = tuple(
            command for command in audio_commands if find_command(command)
        )
    except OSError:
        available_audio = ()

    if available_audio:
        audio_state = StartupCapability(
            "Ses motoru",
            "HAZIR",
            f"Termux:API ({len(available_audio)}/{len(audio_commands)} komut)",
        )
    else:
        audio_state = StartupCapability(
            "Ses motoru",
            "OPSİYONEL",
            "Termux:API yardımcı uygulaması bulunamadı",
        )

    return (
        StartupCapability(
            "Yerel hafıza",
            "HAZIR" if memory_ready else "SINIRLI",
            "SQLite + cihaz içi profil",
        ),
        web_state,
        audio_state,
        StartupCapability(
            "Güvenlik kalkanı",
            "AKTİF",
            "+18 ve küfür filtresi",
        ),
    )


def _line(label: str, value: str, color: bool) -> str:
    if not color:
        return f"{label}: {value}"
    label_code = "\x1b[38;5;203m"
    value_code = "\x1b[97m"
    reset = "\x1b[0m"
    return f"{label_code}{label}:{reset} {value_code}{value}{reset}"


def _user_name() -> str:
    try:
        return getpass.getuser() or "yerel"
    except (OSError, KeyError):
        return "yerel"


def _turkish_upper(value: str) -> str:
    """Uppercase a display label while preserving Turkish dotted i."""

    marker = "\ue000"
    return value.replace("i", marker).replace("ı", "I").upper().replace(marker, "İ")


def _capability_line(capability: StartupCapability, color: bool) -> str:
    plain = (
        f"• {_turkish_upper(capability.label):<19} "
        f"[{_turkish_upper(capability.state):<10}] // {capability.detail}"
    )
    if not color:
        return plain

    state_colors = {
        "AKTİF": "\x1b[38;5;46m",
        "HAZIR": "\x1b[38;5;46m",
        "OPSİYONEL": "\x1b[38;5;220m",
        "SINIRLI": "\x1b[38;5;220m",
        "EKSİK": "\x1b[38;5;203m",
    }
    label_code = "\x1b[38;5;45m"
    state_code = state_colors.get(capability.state.upper(), "\x1b[97m")
    reset = "\x1b[0m"
    return (
        f"{label_code}• {_turkish_upper(capability.label):<19}{reset} "
        f"{state_code}[{_turkish_upper(capability.state):<10}]{reset}"
        f" {label_code}//{reset} {capability.detail}"
    )


def render_startup_dashboard(
    info: SystemInfo,
    capabilities: tuple[StartupCapability, ...],
    *,
    version: str = "9.0 Flash",
    engine_name: str = "Aven",
    mode_label: str = "VERIFIED MODE",
    device_name: str | None = None,
    user_name: str | None = None,
    color: bool = True,
    terminal_width: int | None = None,
) -> str:
    """Render the truthful Aven Core terminal dashboard."""

    del terminal_width  # Keep the signature stable for terminal callers.
    title = f"{engine_name} {version} // CORE"
    subtitle = "TERMINAL HUB // yerel CPU + SQLite çekirdeği"
    if color:
        title = f"\x1b[38;5;45m{title}\x1b[0m"
        subtitle = f"\x1b[38;5;39m{subtitle}\x1b[0m"

    lines = [title, subtitle, ""]
    lines.extend(_capability_line(capability, color) for capability in capabilities)
    lines.extend(
        [
            "",
            "ÇEKİRDEK DURUMU  [==========] 100% // HAZIR",
            f"MOD: {mode_label}",
            f"{engine_name} {version} - TERMINAL HUB | Kullanıcı: {user_name or _user_name()} | RAM: {info.memory}",
            f"Web: {info.web}",
        ]
    )
    if mode_label == "REBUILD MODE" and device_name:
        lines.insert(-1, f"Cihaz: {device_name}")
    return "\n".join(lines)


def render_system_info(
    info: SystemInfo,
    *,
    version: str = "9.0 Flash",
    color: bool = True,
) -> str:
    """Render the compact startup system-information block."""

    title = f"Aven {version}"
    if color:
        title = f"\x1b[38;5;45m{title}\x1b[0m"
    lines = [
        title,
        "",
        _line("Platform", info.platform, color),
        _line("Python", info.python, color),
        _line("Shell", info.shell, color),
        _line("Terminal", info.terminal, color),
        _line("CPU", info.cpu, color),
        _line("RAM", info.memory, color),
        _line("Web", info.web, color),
    ]
    return "\n".join(lines)
