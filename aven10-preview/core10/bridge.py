from __future__ import annotations

from dataclasses import dataclass
from .state import StateStore

SOURCE = "aven_bridge"
SIMULATION_LABELS = frozenset({
    ("pm", "list", "packages"),
    ("pm", "clear"),
    ("dumpsys", "battery"),
    ("cmd", "package"),
})


@dataclass(frozen=True)
class BridgeReply:
    ok: bool
    code: str
    target: str
    status: str

    def payload(self) -> dict:
        return {
            "ok": self.ok, "code": self.code,
            "target": self.target, "status": self.status,
        }


class Bridge:
    """Local simulation only; no device, shell or network connector."""

    def __init__(self, state: StateStore, service_state: str = "offline"):
        if service_state not in {"offline", "no_permission", "simulated"}:
            raise ValueError("ERR_INVALID_SERVICE_STATE")
        self.state = state
        self.service_state = service_state

    def shizuku(self, args: tuple[str, ...]) -> BridgeReply:
        target = "shizuku"
        if args not in SIMULATION_LABELS:
            return BridgeReply(False, "ERR_CMD_BLOCKED", target, "blocked")
        if self.service_state == "offline":
            return BridgeReply(False, "ERR_SHIZUKU_OFFLINE", target, "offline")
        if self.service_state == "no_permission":
            return BridgeReply(False, "ERR_SHIZUKU_PERM", target, "denied")
        return BridgeReply(True, "OK_SIMULATED", target, "simulated")

    def execute(self, args: tuple[str, ...]) -> BridgeReply:
        target = "pc"
        if args not in {("run",), ("sync",), ("status",)}:
            return BridgeReply(False, "ERR_CMD_BLOCKED", target, "blocked")
        if args == ("run",):
            def enqueue(data: dict) -> None:
                data["queue"]["pending"] += 1
            self.state.update(enqueue)
            return BridgeReply(True, "OK_SIMULATED", target, "queued")
        if args == ("sync",):
            def sync(data: dict) -> None:
                queue = data["queue"]
                queue["completed"] += queue["pending"]
                queue["pending"] = 0
            self.state.update(sync)
            return BridgeReply(True, "OK_SIMULATED", target, "simulated")
        queue = self.state.read()["queue"]
        status = "queued" if queue["pending"] else "idle"
        return BridgeReply(True, "OK_SIMULATED", target, status)
