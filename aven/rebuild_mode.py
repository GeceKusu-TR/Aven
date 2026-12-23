"""Local Aven 10.0 integrity state and file-safety labels."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import time


VERIFIED_MODE = "verified"
REBUILD_MODE = "rebuild"


@dataclass(frozen=True)
class RebuildModeState:
    mode: str = VERIFIED_MODE
    entered_at: float = 0.0

    @property
    def is_rebuild(self) -> bool:
        return self.mode == REBUILD_MODE

    @property
    def label(self) -> str:
        return "REBUILD MODE" if self.is_rebuild else "VERIFIED MODE"

    def as_dict(self) -> dict[str, object]:
        return {"mode": self.mode, "entered_at": self.entered_at}


class RebuildModeStore:
    """Persist the one-way experimental state outside the installed source tree."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path or Path.home() / ".aven" / "mode_state.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> RebuildModeState:
        if not self.path.exists():
            return RebuildModeState()
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, TypeError, ValueError, json.JSONDecodeError):
            return RebuildModeState()
        mode = payload.get("mode") if isinstance(payload, dict) else None
        if mode not in {VERIFIED_MODE, REBUILD_MODE}:
            return RebuildModeState()
        try:
            entered_at = float(payload.get("entered_at", 0.0))
        except (TypeError, ValueError):
            entered_at = 0.0
        return RebuildModeState(mode=mode, entered_at=entered_at)

    def save(self, state: RebuildModeState) -> RebuildModeState:
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(state.as_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        temporary.replace(self.path)
        return state

    def enter_rebuild(self, *, confirmed: bool) -> RebuildModeState:
        state = self.load()
        if state.is_rebuild:
            return state
        if not confirmed:
            raise ValueError("Rebuild Mode geçişi açık onay gerektirir.")
        return self.save(
            RebuildModeState(mode=REBUILD_MODE, entered_at=time.time())
        )


def file_safety_label(path: Path) -> tuple[str, str]:
    """Return a visible safety class without deleting or changing the file."""

    candidate = Path(path).expanduser()
    name = candidate.name.casefold()
    parts = {part.casefold() for part in candidate.parts}
    protected_names = {
        "memory.db",
        "profile.json",
        "device_profile.json",
        "core_control.json",
        "training_state.json",
        "remote_profile_state.json",
        "mode_state.json",
    }
    if name in protected_names or ".aven" in parts:
        return (
            "CORE - SİLME",
            "Aven'in çalışması veya kişisel hafızası için kritik; önce yedekle.",
        )
    if name in {"__init__.py", "pyproject.toml", "requirements.txt"}:
        return "CORE - DİKKAT", "Çekirdek kurulum dosyası; değişiklik Aven'i bozabilir."
    if name.endswith(".db") or name.endswith(".log"):
        return "LOCAL - YEDEKLE", "Yerel veri dosyası; silmeden önce yedek al."
    return "LOCAL - DÜZENLENEBİLİR", "Deneysel değişiklik bu cihazla sınırlı kalır."
