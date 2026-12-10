"""Safe in-process contract for Aven modules and data providers."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import re
from typing import Protocol


_TOKEN_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
MAX_MODULE_TEXT = 8_000


class ModuleError(ValueError):
    """Raised when a module does not satisfy the Aven contract."""


@dataclass(frozen=True)
class ModuleRequest:
    command: str
    args: str


@dataclass(frozen=True)
class ModuleResult:
    ok: bool
    text: str
    module: str
    action: str = "handled"


class AvenModule(Protocol):
    name: str
    commands: tuple[str, ...]
    providers: tuple[str, ...]

    def handle(self, request: ModuleRequest) -> ModuleResult:
        """Handle one already-authorized module command."""


def _tokens(values: object, label: str) -> tuple[str, ...]:
    if isinstance(values, str) or not isinstance(values, Iterable):
        raise ModuleError(f"{label} listesi geçersiz.")
    tokens: list[str] = []
    for raw in values:
        token = str(raw).strip().casefold()
        if not _TOKEN_RE.fullmatch(token):
            raise ModuleError(f"Geçersiz {label}: {token or '<boş>'}.")
        tokens.append(token)
    return tuple(tokens)


class ModuleRouter:
    """Route declared commands without loading arbitrary plugin code."""

    def __init__(self, modules: Iterable[AvenModule] = ()) -> None:
        self._modules: dict[str, AvenModule] = {}
        self._commands: dict[str, AvenModule] = {}
        for module in modules:
            self.register(module)

    def register(self, module: AvenModule) -> None:
        name = str(getattr(module, "name", "")).strip().casefold()
        if not _TOKEN_RE.fullmatch(name):
            raise ModuleError(f"Geçersiz modül adı: {name or '<boş>'}.")
        if name in self._modules:
            raise ModuleError(f"Modül zaten kayıtlı: {name}.")
        commands = _tokens(getattr(module, "commands", ()), "komut")
        if not commands:
            raise ModuleError(f"Modül en az bir komut sunmalı: {name}.")
        providers = _tokens(getattr(module, "providers", ()), "sağlayıcı")
        del providers  # Validate metadata now; descriptors read it from the module.
        for command in commands:
            if command in self._commands:
                raise ModuleError(f"Komut zaten kayıtlı: {command}.")
        self._modules[name] = module
        for command in commands:
            self._commands[command] = module

    def dispatch(self, command: str, args: str = "") -> ModuleResult | None:
        key = str(command).strip().casefold()
        if not _TOKEN_RE.fullmatch(key):
            return None
        module = self._commands.get(key)
        if module is None:
            return None
        result = module.handle(ModuleRequest(command=key, args=str(args)[:4_000]))
        if not isinstance(result, ModuleResult):
            raise ModuleError(f"Modül geçersiz yanıt döndürdü: {module.name}.")
        if not isinstance(result.text, str):
            raise ModuleError(f"Modül metin olmayan yanıt döndürdü: {module.name}.")
        text = result.text if len(result.text) <= MAX_MODULE_TEXT else (
            result.text[:MAX_MODULE_TEXT] + "\n[Modül çıktısı kısaltıldı.]"
        )
        return ModuleResult(
            ok=bool(result.ok),
            text=text,
            module=str(result.module)[:80],
            action=str(result.action)[:40],
        )

    def descriptors(self) -> list[dict[str, list[str] | str]]:
        return [
            {
                "name": str(getattr(module, "name", "")),
                "commands": list(_tokens(getattr(module, "commands", ()), "komut")),
                "providers": list(
                    _tokens(getattr(module, "providers", ()), "sağlayıcı")
                ),
            }
            for module in self._modules.values()
        ]
