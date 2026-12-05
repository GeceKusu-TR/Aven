"""Metadata-only plugin discovery with an explicit capability boundary."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


class PluginError(ValueError):
    pass


@dataclass(frozen=True)
class PluginManifest:
    name: str
    version: str
    capabilities: tuple[str, ...]
    description: str = ""


class PluginRegistry:
    ALLOWED_CAPABILITIES = frozenset(
        {"web", "netops", "android", "memory", "files", "reminders"}
    )

    def __init__(self, root: Path) -> None:
        self.root = Path(root).expanduser()

    def discover(self) -> list[PluginManifest]:
        if not self.root.exists():
            return []
        manifests: list[PluginManifest] = []
        for path in sorted(self.root.glob("*.json")):
            manifests.append(self._load(path))
        return manifests

    def _load(self, path: Path) -> PluginManifest:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise PluginError(f"Eklenti manifesti okunamadı: {path.name}") from exc
        if not isinstance(payload, dict):
            raise PluginError(f"Eklenti manifesti nesne olmalı: {path.name}")
        name = str(payload.get("name", "")).strip()
        version = str(payload.get("version", "")).strip()
        raw_capabilities = payload.get("capabilities", [])
        if not name or not version or not isinstance(raw_capabilities, list):
            raise PluginError(f"Eklenti manifesti eksik: {path.name}")
        capabilities = tuple(str(item).strip().casefold() for item in raw_capabilities)
        unknown = sorted(set(capabilities) - self.ALLOWED_CAPABILITIES)
        if unknown:
            raise PluginError(
                f"Eklenti izinleri desteklenmiyor: {', '.join(unknown)}"
            )
        return PluginManifest(
            name=name[:80],
            version=version[:40],
            capabilities=capabilities,
            description=str(payload.get("description", ""))[:300],
        )
