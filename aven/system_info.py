"""Portable system details for Aven's terminal startup panel."""

from __future__ import annotations

from dataclasses import dataclass
import ctypes
import os
from pathlib import Path
import platform
import shutil


@dataclass(frozen=True)
class SystemInfo:
    platform: str
    python: str
    shell: str
    terminal: str
    cpu: str
    memory: str
    web: str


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


def _line(label: str, value: str, color: bool) -> str:
    if not color:
        return f"{label}: {value}"
    label_code = "\x1b[38;5;203m"
    value_code = "\x1b[97m"
    reset = "\x1b[0m"
    return f"{label_code}{label}:{reset} {value_code}{value}{reset}"


def render_system_info(
    info: SystemInfo,
    *,
    version: str = "5.0",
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
