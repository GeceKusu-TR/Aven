"""Metadata-only plugin discovery with an explicit capability boundary."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re


class PluginError(ValueError):
    pass


@dataclass(frozen=True)
class PluginManifest:
    name: str
    version: str
    capabilities: tuple[str, ...]
    description: str = ""
    commands: tuple[str, ...] = ()
    providers: tuple[str, ...] = ()


class PluginRegistry:
    ALLOWED_CAPABILITIES = frozenset(
        {"web", "netops", "android", "memory", "files", "reminders"}
    )
    TOKEN_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")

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
        raw_commands = payload.get("commands", [])
        raw_providers = payload.get("providers", [])
        if not isinstance(raw_commands, list) or not isinstance(raw_providers, list):
            raise PluginError(f"Eklenti komutları/sağlayıcıları liste olmalı: {path.name}")
        commands = self._metadata_tokens(raw_commands, "komut", path)
        providers = self._metadata_tokens(raw_providers, "sağlayıcı", path)
        return PluginManifest(
            name=name[:80],
            version=version[:40],
            capabilities=capabilities,
            description=str(payload.get("description", ""))[:300],
            commands=commands,
            providers=providers,
        )

    @classmethod
    def _metadata_tokens(
        cls, values: list[object], label: str, path: Path
    ) -> tuple[str, ...]:
        tokens: list[str] = []
        for value in values:
            token = str(value).strip().casefold()
            if not cls.TOKEN_RE.fullmatch(token):
                raise PluginError(f"Eklenti {label} adı geçersiz: {path.name}")
            tokens.append(token)
        return tuple(tokens)
