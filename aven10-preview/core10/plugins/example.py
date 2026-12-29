from ..result import RouteResult


def version() -> RouteResult:
    return RouteResult(True, "plugin", "version", {"version": "10.0"})


def register(router) -> None:
    router.register("version", version)
