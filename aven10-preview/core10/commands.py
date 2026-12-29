from __future__ import annotations

from types import MappingProxyType
from typing import Callable, Mapping, TYPE_CHECKING
from .bridge import SOURCE, BridgeReply
from .result import RouteResult, error

if TYPE_CHECKING:
    from .router import Router

Args = tuple[str, ...]
Handler = Callable[["Router", Args], RouteResult]


def _done(action: str, payload: dict) -> RouteResult:
    return RouteResult(True, "command", action, payload)


def _bad(action: str) -> RouteResult:
    return error("ERR_INVALID_ARGS", "command", action)


def help_command(router: Router, args: Args) -> RouteResult:
    if args:
        return _bad("help")
    return _done("help", {"commands": list(COMMANDS)})


def status_command(router: Router, args: Args) -> RouteResult:
    if args:
        return _bad("status")
    data = router.state.read()
    return _done("status", {
        "schema": data["schema"],
        "session": data["session"],
        "requests": data["requests"],
        "aliases": len(data["aliases"]),
        "queue": data["queue"],
    })


def new_command(router: Router, args: Args) -> RouteResult:
    if args:
        return _bad("new")
    data = router.state.new_session()
    return _done("new", {"session": data["session"]})


def alias_command(router: Router, args: Args) -> RouteResult:
    if args == ("list",) or not args:
        return _done("alias", {"aliases": router.state.read()["aliases"]})
    if len(args) == 3 and args[0] == "add":
        data = router.state.set_alias(args[1], args[2])
    elif len(args) == 2 and args[0] == "remove":
        data = router.state.remove_alias(args[1])
    else:
        return _bad("alias")
    return _done("alias", {"aliases": data["aliases"]})


def _bridge(action: str, reply: BridgeReply) -> RouteResult:
    return RouteResult(reply.ok, SOURCE, action, reply.payload())


def shizuku_command(router: Router, args: Args) -> RouteResult:
    return _bridge("shizuku", router.bridge.shizuku(args))


def exec_command(router: Router, args: Args) -> RouteResult:
    return _bridge("exec", router.bridge.execute(args))


COMMANDS: Mapping[str, Handler] = MappingProxyType({
    "/help": help_command,
    "/status": status_command,
    "/new": new_command,
    "/alias": alias_command,
    "/shizuku": shizuku_command,
    "/exec": exec_command,
})
