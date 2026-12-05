"""Local-only text file indexing for Aven."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .sources import normalize_text


@dataclass(frozen=True)
class FileHit:
    path: Path
    excerpt: str


class LocalFileIndex:
    SUPPORTED_SUFFIXES = {".txt", ".md", ".json"}

    def __init__(self, *, max_bytes: int = 1_000_000) -> None:
        self.max_bytes = max(1, max_bytes)
        self.root: Path | None = None
        self._documents: dict[Path, str] = {}

    def index(self, root: Path) -> int:
        candidate = Path(root).expanduser().resolve()
        if not candidate.is_dir():
            raise ValueError("Dosya indeksi için geçerli bir klasör seçmelisin.")
        self.root = candidate
        self._documents = {}
        for path in candidate.rglob("*"):
            if path.is_symlink() or not path.is_file():
                continue
            if path.suffix.casefold() not in self.SUPPORTED_SUFFIXES:
                continue
            try:
                if path.stat().st_size > self.max_bytes:
                    continue
                self._documents[path.resolve()] = path.read_text(
                    encoding="utf-8",
                    errors="replace",
                )
            except OSError:
                continue
        return len(self._documents)

    def _safe_path(self, path: Path) -> Path:
        if self.root is None:
            raise ValueError("Önce bir klasörü indekslemelisin.")
        candidate = Path(path).expanduser()
        if not candidate.is_absolute():
            candidate = self.root / candidate
        resolved = candidate.resolve()
        try:
            resolved.relative_to(self.root)
        except ValueError as exc:
            raise ValueError("Dosya seçilen klasör kökünün dışında.") from exc
        return resolved

    def read(self, path: Path) -> str:
        resolved = self._safe_path(path)
        if resolved.suffix.casefold() not in self.SUPPORTED_SUFFIXES:
            raise ValueError("Bu dosya türü desteklenmiyor.")
        try:
            if resolved.stat().st_size > self.max_bytes:
                raise ValueError("Dosya boyut sınırını aşıyor.")
            return resolved.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise ValueError("Dosya okunamadı.") from exc

    def search(self, query: str, limit: int = 20) -> list[FileHit]:
        if not query.strip() or limit <= 0:
            return []
        terms = normalize_text(query).split()
        hits: list[FileHit] = []
        for path, text in self._documents.items():
            normalized = normalize_text(text)
            if not all(term in normalized for term in terms):
                continue
            index = normalized.find(terms[0])
            start = max(0, index - 100)
            excerpt = " ".join(text[start : start + 260].split())
            hits.append(FileHit(path=path, excerpt=excerpt))
            if len(hits) >= min(limit, 100):
                break
        return hits
