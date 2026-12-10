from dataclasses import dataclass

import pytest

from aven.module_contract import ModuleError, ModuleRequest, ModuleResult, ModuleRouter


@dataclass
class EchoModule:
    name: str = "echo"
    commands: tuple[str, ...] = ("echo",)
    providers: tuple[str, ...] = ("text",)

    def handle(self, request: ModuleRequest) -> ModuleResult:
        return ModuleResult(
            ok=True,
            text=f"Echo: {request.args}",
            module=self.name,
        )


def test_module_router_dispatches_a_declared_command_without_importing_plugins():
    router = ModuleRouter([EchoModule()])

    result = router.dispatch("echo", "merhaba")

    assert result == ModuleResult(ok=True, text="Echo: merhaba", module="echo")
    assert router.dispatch("missing", "test") is None
    assert router.descriptors() == [
        {
            "name": "echo",
            "commands": ["echo"],
            "providers": ["text"],
        }
    ]


def test_module_router_rejects_unsafe_or_duplicate_command_names():
    @dataclass
    class UnsafeModule:
        name: str = "unsafe"
        commands: tuple[str, ...] = ("../shell",)
        providers: tuple[str, ...] = ()

        def handle(self, request: ModuleRequest) -> ModuleResult:
            raise AssertionError("unsafe module must never be called")

    with pytest.raises(ModuleError, match="komut"):
        ModuleRouter([UnsafeModule()])

    with pytest.raises(ModuleError, match="zaten kayıtlı"):
        ModuleRouter([EchoModule(), EchoModule(name="second")])
