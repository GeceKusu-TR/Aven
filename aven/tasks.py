"""Allowlisted local tasks with explicit confirmation."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import sys
from typing import Callable

from .sources import normalize_text
from .system_info import collect_system_info, render_system_info


DirectoryOpener = Callable[[Path], object]


@dataclass(frozen=True)
class PendingTask:
    kind: str
    path: Path


def _open_directory(path: Path) -> None:
    if os.name == "nt":
        startfile = getattr(os, "startfile", None)
        if startfile is None:
            raise OSError("Windows klasör açma desteği bulunamadı.")
        startfile(str(path))
        return
    if sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
        return
    subprocess.Popen(["xdg-open", str(path)])


class TaskRunner:
    """Run only explicit, confirmed, non-shell local tasks."""

    def __init__(self, *, opener: DirectoryOpener | None = None) -> None:
        self._opener = opener or _open_directory
        self._pending: PendingTask | None = None

    @property
    def has_pending(self) -> bool:
        return self._pending is not None

    def propose(self, request: str) -> str:
        clean = request.strip()
        normalized = normalize_text(clean)
        if normalized == "sistem durumu":
            return render_system_info(collect_system_info(), color=False)

        parts = clean.split(maxsplit=2)
        if len(parts) >= 3 and normalize_text(parts[0]) in {"klasör", "klasor"}:
            if normalize_text(parts[1]) not in {"aç", "ac"}:
                return self._allowlist_message()
            raw_path = parts[2].strip().strip('"')
            path = Path(raw_path).expanduser()
            if not path.exists():
                return "Bu yol bulunamadı veya klasör değil."
            if not path.is_dir():
                return "Görev yalnızca klasör açabilir; dosya yolu kabul edilmedi."
            resolved = path.resolve()
            self._pending = PendingTask(kind="open_directory", path=resolved)
            return (
                f"Onay bekleniyor: {resolved} klasörü açılacak.\n"
                "Devam etmek için /onayla, iptal için /reddet yaz."
            )

        return self._allowlist_message()

    @staticmethod
    def _allowlist_message() -> str:
        return "izin verilen görevler: /görev sistem durumu veya /görev klasör aç <yol>"

    def approve(self) -> str:
        task = self._pending
        if task is None:
            return "Onay bekleyen görev yok."
        self._pending = None
        try:
            self._opener(task.path)
        except OSError as exc:
            return f"Klasör açılamadı: {exc}"
        return f"Klasör açılıyor: {task.path}"

    def reject(self) -> str:
        if self._pending is None:
            return "İptal edilecek bekleyen görev yok."
        self._pending = None
        return "Bekleyen görev iptal edildi."
