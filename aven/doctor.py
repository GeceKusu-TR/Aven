"""Runtime diagnostics that report capability state without hiding failures."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Callable

from .sources import web_dependencies_available


class Doctor:
    def __init__(
        self,
        *,
        memory_path: Path,
        web_probe: Callable[[], bool] | None = None,
    ) -> None:
        self.memory_path = Path(memory_path)
        self.web_probe = web_probe or web_dependencies_available

    def run(self) -> str:
        python_ok = sys.version_info >= (3, 10)
        memory_ok = self.memory_path.parent.exists()
        web_ok = bool(self.web_probe())
        lines = [
            "Aven tanılama",
            f"Python: {'hazır' if python_ok else 'eksik'} ({sys.version.split()[0]})",
            f"Web: {'hazır' if web_ok else 'eksik'} (requests + beautifulsoup4)",
            f"Hafıza: {'hazır' if memory_ok else 'eksik'} ({self.memory_path})",
        ]
        return "\n".join(lines)
