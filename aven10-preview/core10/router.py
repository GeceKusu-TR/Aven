from __future__ import annotations

import shlex
from collections.abc import Callable
from types import ModuleType, MappingProxyType
from .state import StateError, StateStore
from .bridge import Bridge, BridgeReply, SOURCE
from .commands import COMMANDS
from .result import RouteResult, error

RULES = MappingProxyType({"help": "/help", "status": "/status", "new": "/new"})
PluginHook = Callable[[], RouteResult]


class Router:
    def __init__(self, state: StateStore | None = None, bridge: Bridge | None = None):
        self.state = state if state is not None else StateStore()
        self.bridge = bridge if bridge is not None else Bridge(self.state)
        if self.bridge.state is not self.state:
            raise ValueError("ERR_STATE_MISMATCH")
        self._hooks: dict[str, PluginHook] = {}

    def register(self, key: str, handler: PluginHook) -> None:
        if (
            not isinstance(key, str) or not key or key != key.strip()
            or key.startswith("/") or key in RULES or key in self._hooks
            or not callable(handler)
        ):
            raise ValueError("ERR_PLUGIN_REGISTRATION")
        self._hooks[key] = handler

    def load_plugin(self, plugin: ModuleType) -> None:
        previous = self._hooks.copy()
        try:
            plugin.register(self)
        except Exception:
            self._hooks = previous
            raise ValueError("ERR_PLUGIN_REGISTRATION") from None

    def route(self, raw: str) -> RouteResult:
        text = raw.strip() if isinstance(raw, str) else ""
        command = text.split(maxsplit=1)[0] if text.startswith("/") else ""
        try:
            data = self.state.count_request()
            if not isinstance(raw, str):
                return error("ERR_INVALID_INPUT")
            if text.startswith("/"):
                try:
                    tokens = tuple(shlex.split(text))
                except ValueError:
                    if command in {"/shizuku", "/exec"}:
                        target = "pc" if command == "/exec" else "shizuku"
                        reply = BridgeReply(False, "ERR_CMD_BLOCKED", target, "blocked")
                        return RouteResult(False, SOURCE, command[1:], reply.payload())
                    return error("ERR_INVALID_ARGS")
                command = tokens[0]
                command = data["aliases"].get(command[1:], command)
                handler = COMMANDS.get(command)
                if handler is None:
                    return error("ERR_UNKNOWN_CMD")
                return handler(self, tokens[1:])
            if text in RULES:
                result = COMMANDS[RULES[text]](self, ())
                return RouteResult(result.ok, "rule", result.action, result.payload)
            if text in self._hooks:
                try:
                    result = self._hooks[text]()
                    if not isinstance(result, RouteResult):
                        return error("ERR_PLUGIN_RESULT", "plugin")
                    return RouteResult(result.ok, "plugin", result.action, result.payload)
                except Exception:
                    return error("ERR_PLUGIN_FAILURE", "plugin")
            return error("ERR_UNKNOWN_CMD")
        except StateError as exc:
            if command in {"/shizuku", "/exec"}:
                target = "pc" if command == "/exec" else "shizuku"
                reply = BridgeReply(False, str(exc), target, "error")
                return RouteResult(False, SOURCE, command[1:], reply.payload())
            return error(str(exc), "state")
