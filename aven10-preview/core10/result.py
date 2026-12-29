from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RouteResult:
    ok: bool
    source: str
    action: str
    payload: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "ok": self.ok,
            "source": self.source,
            "action": self.action,
            "payload": self.payload,
        }

    def output(self) -> dict:
        if self.source == "aven_bridge":
            return {"source": self.source, **self.payload}
        return self.as_dict()


def error(code: str, source: str = "router", action: str = "error") -> RouteResult:
    return RouteResult(False, source, action, {"code": code})
