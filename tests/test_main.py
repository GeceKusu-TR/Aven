from main import build_banner
import json

from aven.banner import render_logo, render_logo_lines, render_startup_panel
from aven.__main__ import format_chat_turn, input_prompt, link_token
from aven.__main__ import (
    is_address_in_use_error,
    rebuild_mode,
    resolve_web_binding,
    serve_web,
)
from aven.device_profile import DeviceProfile


def test_terminal_banner_mentions_power_commands():
    banner = build_banner()

    assert "Aven 9.0 Flash" in banner
    assert "/ara" in banner
    assert "/yardım" in banner
    assert "Web:" in banner
    assert "Model:" not in banner


def test_terminal_logo_has_plain_and_color_rendering():
    plain = render_logo(color=False)
    colored = render_logo(color=True)

    assert plain == "Aven"
    assert "\x1b[" not in plain
    assert "\x1b[" in colored
    assert "▀" in colored
    assert "██" not in colored


def test_terminal_banner_does_not_use_the_old_hand_drawn_logo():
    assert "██" not in build_banner()


def test_rebuild_banner_shows_installed_device_name():
    banner = build_banner("Nova", "REBUILD MODE", "RMX3890")

    assert "Cihaz: RMX3890" in banner


def test_terminal_banner_uses_profile_user_name_when_available():
    banner = build_banner("Aven", "VERIFIED MODE", None, "Deniz")

    assert "Kullanıcı: Deniz" in banner


def test_startup_panel_is_a_compact_text_only_dashboard():
    panel = render_startup_panel(version="6.0", color=False, terminal_width=100)

    assert "Aven 6.0" in panel
    assert "Web:" in panel
    assert "Model:" not in panel
    assert "#" not in panel
    assert "▀" not in panel
    assert "Aven 0.2" not in panel


def test_startup_dashboard_does_not_draw_logo_or_half_block_lines():
    panel = render_startup_panel(version="6.0", color=False, terminal_width=100)

    assert "▀" not in panel
    assert "#" not in panel


def test_color_logo_resets_background_before_transparent_pixels():
    logo = "\n".join(render_logo_lines(color=True))

    assert "\x1b[48;2;0;0;0m " in logo


def test_logo_asset_keeps_the_symbol_but_drops_the_wordmark():
    rows = render_logo_lines(color=False)

    assert 0 < len(rows) < 30
    assert max(map(len, rows)) <= 48
    assert sum(row.count("#") for row in rows) > 300


def test_chat_turns_use_blue_for_aven_and_white_for_user():
    aven = format_chat_turn("Aven", "hazırım", color=True)
    user = format_chat_turn("Sen", "merhaba", color=True)

    assert aven.startswith("\x1b[38;5;45mAven:")
    assert user.startswith("\x1b[97mSen:")


def test_input_prompt_keeps_typed_user_text_white():
    assert input_prompt(color=True) == "\x1b[97mSen: "
    assert input_prompt(color=False) == "Sen: "


def test_link_token_command_only_prints_secret_when_requested(tmp_path, capsys):
    path = tmp_path / "link.json"

    link_token(["--path", str(path)])
    hidden = capsys.readouterr().out
    link_token(["--path", str(path), "--show"])
    shown = capsys.readouterr().out
    token = json.loads(path.read_text(encoding="utf-8"))["token"]

    assert token not in hidden
    assert "gizli" in hidden.lower()
    assert "Token:" in shown
    assert token in shown


def _profile(*, localhost_enabled: bool) -> DeviceProfile:
    return DeviceProfile(
        platform="Linux",
        machine="aarch64",
        cpu_cores=4,
        tier="balanced",
        search_max_results=5,
        cache_age_seconds=60,
        localhost_enabled=localhost_enabled,
        localhost_host="127.0.0.1",
        localhost_port=8765,
    )


def test_serve_falls_back_to_loopback_when_saved_profile_is_disabled():
    host, port, forced_loopback = resolve_web_binding(
        _profile(localhost_enabled=False),
    )

    assert (host, port) == ("127.0.0.1", 8765)
    assert forced_loopback is True


def test_serve_keeps_explicit_binding_over_profile_defaults():
    host, port, forced_loopback = resolve_web_binding(
        _profile(localhost_enabled=False),
        requested_host="127.0.0.1",
        requested_port=9876,
    )

    assert (host, port) == ("127.0.0.1", 9876)
    assert forced_loopback is False


def test_serve_recognizes_address_in_use_errors_across_platforms():
    assert is_address_in_use_error(OSError(98, "Address already in use"))
    assert is_address_in_use_error(OSError(10048, "Only one usage of each socket"))
    assert not is_address_in_use_error(OSError(13, "Permission denied"))


def test_serve_reports_occupied_port_without_traceback(monkeypatch, capsys):
    class FakeApp:
        device_profile = _profile(localhost_enabled=True)

    def occupied_server(*_args, **_kwargs):
        raise OSError(98, "Address already in use")

    monkeypatch.setattr("aven.__main__.AvenApp", lambda: FakeApp())
    monkeypatch.setattr("aven.__main__.configure_console", lambda: None)
    monkeypatch.setattr("aven.web_server.create_server", occupied_server)

    serve_web(["--host", "127.0.0.1", "--port", "18765"])

    output = capsys.readouterr().out
    assert "zaten çalışıyor" in output
    assert "traceback" not in output.casefold()


def test_rebuild_mode_command_supports_explicit_yes(monkeypatch, capsys):
    class FakeApp:
        def enter_rebuild_mode(self, *, confirmed):
            assert confirmed is True
            return "REBUILD MODE etkin."

    monkeypatch.setattr("aven.__main__.AvenApp", lambda **_kwargs: FakeApp())

    rebuild_mode(["--yes"])

    assert "REBUILD MODE etkin" in capsys.readouterr().out


import builtins
import ctypes
from types import SimpleNamespace

import aven.__main__ as aven_main
from aven.__main__ import main, train_local


def test_enable_windows_ansi_returns_true_on_non_windows(monkeypatch):
    monkeypatch.setattr(aven_main.os, "name", "posix")
    assert aven_main._enable_windows_ansi() is True


def test_enable_windows_ansi_handles_console_api_success_and_failures(monkeypatch):
    class Kernel:
        def __init__(self, get_ok=True, set_ok=True):
            self.get_ok = get_ok
            self.set_ok = set_ok
            self.code_page = None
        def GetStdHandle(self, _handle):
            return 17
        def GetConsoleMode(self, _handle, pointer):
            if self.get_ok:
                ctypes.cast(pointer, ctypes.POINTER(ctypes.c_uint32)).contents.value = 1
                return 1
            return 0
        def SetConsoleMode(self, _handle, _mode):
            return int(self.set_ok)
        def SetConsoleOutputCP(self, code_page):
            self.code_page = code_page
            return 1

    kernel = Kernel()
    monkeypatch.setattr(aven_main.os, "name", "nt")
    monkeypatch.setattr(aven_main.ctypes, "windll", SimpleNamespace(kernel32=kernel), raising=False)
    assert aven_main._enable_windows_ansi() is True
    assert kernel.code_page == 65001

    monkeypatch.setattr(aven_main.ctypes, "windll", SimpleNamespace(kernel32=Kernel(get_ok=False)), raising=False)
    assert aven_main._enable_windows_ansi() is False
    monkeypatch.setattr(aven_main.ctypes, "windll", SimpleNamespace(kernel32=Kernel(set_ok=False)), raising=False)
    assert aven_main._enable_windows_ansi() is False


def test_enable_windows_ansi_handles_missing_or_incompatible_api(monkeypatch):
    monkeypatch.setattr(aven_main.os, "name", "nt")
    monkeypatch.setattr(aven_main.ctypes, "windll", SimpleNamespace(), raising=False)
    assert aven_main._enable_windows_ansi() is False


def test_configure_console_reconfigures_streams_and_sets_ansi(monkeypatch):
    calls = []
    class Stream:
        def reconfigure(self, **kwargs):
            calls.append(kwargs)
    enabled = []
    monkeypatch.setattr(aven_main, "_enable_windows_ansi", lambda: True)
    monkeypatch.setattr(aven_main, "set_ansi_enabled", enabled.append)
    aven_main.configure_console([Stream()])
    assert calls == [{"encoding": "utf-8", "errors": "replace"}]
    assert enabled == [True]


def test_serve_web_runs_and_closes_server_on_keyboard_interrupt(monkeypatch, capsys):
    class Server:
        server_port = 18765
        restart_requested = SimpleNamespace(is_set=lambda: False)
        closed = False
        def serve_forever(self):
            raise KeyboardInterrupt
        def server_close(self):
            self.closed = True
    server = Server()
    class App:
        device_profile = _profile(localhost_enabled=True)
        engine_name = "Aven"
        mode_label = "VERIFIED MODE"
        device_name = "test-device"
        user_name = None
    monkeypatch.setattr(aven_main, "_load_app_class", lambda: App)
    monkeypatch.setattr(aven_main, "configure_console", lambda: None)
    monkeypatch.setattr("aven.web_server.create_server", lambda *_a, **_kw: server)
    serve_web(["--host", "0.0.0.0", "--port", "18765"])
    output = capsys.readouterr().out
    assert "127.0.0.1:18765" in output
    assert "localhost kapatıldı" in output
    assert server.closed


def test_serve_web_restarts_when_server_requests_restart(monkeypatch, capsys):
    class Server:
        server_port = 8765
        def __init__(self, restart):
            self.restart_requested = SimpleNamespace(is_set=lambda: restart)
            self.closed = False
        def serve_forever(self):
            if not self.restart_requested.is_set():
                raise KeyboardInterrupt
        def server_close(self):
            self.closed = True
    servers = iter([Server(True), Server(False)])
    class App:
        device_profile = _profile(localhost_enabled=True)
        engine_name = "Aven"
        mode_label = "VERIFIED MODE"
        device_name = None
        user_name = None
    monkeypatch.setattr(aven_main, "_load_app_class", lambda: App)
    monkeypatch.setattr(aven_main, "configure_console", lambda: None)
    monkeypatch.setattr("aven.web_server.create_server", lambda *_a, **_kw: next(servers))
    serve_web(["--port", "8765"])
    output = capsys.readouterr().out
    assert "Aven yeniden başladı." in output
    assert output.count("Aven localhost hazır") == 2


def test_serve_web_rethrows_non_port_os_errors(monkeypatch):
    class App:
        device_profile = _profile(localhost_enabled=True)
    monkeypatch.setattr(aven_main, "_load_app_class", lambda: App)
    monkeypatch.setattr(aven_main, "configure_console", lambda: None)
    monkeypatch.setattr("aven.web_server.create_server", lambda *_a, **_kw: (_ for _ in ()).throw(OSError(13, "Permission denied")))
    import pytest
    with pytest.raises(OSError, match="Permission denied"):
        serve_web(["--host", "127.0.0.1"])


def test_serve_web_uses_environment_defaults(monkeypatch):
    captured = []
    class Server:
        server_port = 9000
        restart_requested = SimpleNamespace(is_set=lambda: False)
        def serve_forever(self):
            raise KeyboardInterrupt
        def server_close(self):
            pass
    class App:
        device_profile = _profile(localhost_enabled=True)
        engine_name = "Aven"
        mode_label = "VERIFIED MODE"
        device_name = None
        user_name = None
    monkeypatch.setenv("AVEN_WEB_HOST", "127.0.0.1")
    monkeypatch.setenv("AVEN_WEB_PORT", "9000")
    monkeypatch.setenv("AVEN_WEB_TOKEN", "local-token")
    monkeypatch.setattr(aven_main, "_load_app_class", lambda: App)
    monkeypatch.setattr(aven_main, "configure_console", lambda: None)
    monkeypatch.setattr("aven.web_server.create_server", lambda app, **kwargs: captured.append(kwargs) or Server())
    serve_web([])
    assert captured[0]["host"] == "127.0.0.1"
    assert captured[0]["port"] == 9000
    assert captured[0]["token"] == "local-token"


def test_train_local_reports_progress_and_keyboard_interrupt(monkeypatch, capsys, tmp_path):
    created = {}
    class Learner:
        def __init__(self, memory_path, *, step_budget_ms):
            created["memory"] = memory_path
            created["budget"] = step_budget_ms
    class Trainer:
        def __init__(self, learner, source, *, checkpoint_path, delay_ms, reset):
            created.update(source=source, checkpoint=checkpoint_path, delay=delay_ms, reset=reset)
            self.source_path = source
            self.index = 2
            self.records = [1, 2, 3]
        def run(self, *, max_examples):
            created["limit"] = max_examples
            return SimpleNamespace(index=3, total=3, processed=1, completed=True)
    monkeypatch.setattr(aven_main, "IncrementalLearner", Learner)
    monkeypatch.setattr(aven_main, "LocalCorpusTrainer", Trainer)
    monkeypatch.setattr(aven_main, "configure_console", lambda: None)
    train_local(["--source", str(tmp_path / "corpus.json"), "--checkpoint", str(tmp_path / "state.json"), "--delay-ms", "7", "--budget-ms", "2", "--limit", "1", "--reset"])
    output = capsys.readouterr().out
    assert "Eğitim ilerlemesi: 3/3" in output
    assert created["budget"] == 2
    assert created["delay"] == 7
    assert created["limit"] == 1
    assert created["reset"] is True

    class Interrupted(Trainer):
        def run(self, *, max_examples):
            raise KeyboardInterrupt
    monkeypatch.setattr(aven_main, "LocalCorpusTrainer", Interrupted)
    train_local(["--source", str(tmp_path / "corpus.json"), "--checkpoint", str(tmp_path / "state.json")])
    assert "Eğitim durduruldu" in capsys.readouterr().out


def test_rebuild_mode_confirmation_path(monkeypatch, capsys):
    class App:
        def __init__(self, **_kwargs):
            pass
        def confirm_rebuild_mode(self):
            return "Onay bekleniyor."
    monkeypatch.setattr(aven_main, "_load_app_class", lambda: App)
    monkeypatch.setattr(aven_main, "configure_console", lambda: None)
    rebuild_mode([])
    assert "Onay bekleniyor" in capsys.readouterr().out


def test_main_dispatches_recovery_core_serve_train_rebuild_and_token(monkeypatch):
    from aven import recovery
    calls = []
    monkeypatch.setattr(recovery, "recovery_command", lambda args: calls.append(("recovery", args)))
    monkeypatch.setattr(recovery, "core_command", lambda args: calls.append(("core", args)))
    monkeypatch.setattr(aven_main, "serve_web", lambda args: calls.append(("serve", args)))
    monkeypatch.setattr(aven_main, "train_local", lambda args: calls.append(("train", args)))
    monkeypatch.setattr(aven_main, "rebuild_mode", lambda args: calls.append(("rebuild", args)))
    monkeypatch.setattr(aven_main, "link_token", lambda args: calls.append(("token", args)))
    for args in [
        [".recovery", "--latest"], ["core", "backups"], ["serve", "--port", "7"],
        ["eğit", "--limit", "3"], ["rebuild-mode", "--yes"], ["linktoken", "--show"],
    ]:
        main(args)
    assert [row[0] for row in calls] == ["recovery", "core", "serve", "train", "rebuild", "token"]
    assert calls[0][1] == ["--latest"]


def test_main_interactive_chat_and_eof_goodbye(monkeypatch, capsys):
    class App:
        def __init__(self, **_kwargs):
            pass
        engine_name = "Aven"
        mode_label = "VERIFIED MODE"
        device_name = None
        user_name = None
        assistant_name = "Aven"
        should_exit = False
        def handle(self, message):
            self.should_exit = True
            return "Yanıt."
    monkeypatch.setattr(aven_main, "configure_console", lambda: None)
    monkeypatch.setattr(aven_main, "_load_app_class", lambda: App)
    monkeypatch.setattr(aven_main, "build_banner", lambda *_args: "Aven banner")
    monkeypatch.setattr(builtins, "input", lambda _prompt: "merhaba")
    main([])
    output = capsys.readouterr().out
    assert "Aven banner" in output and "Aven: Yanıt." in output

    monkeypatch.setattr(builtins, "input", lambda _prompt: (_ for _ in ()).throw(EOFError()))
    main([])
    assert "Görüşürüz" in capsys.readouterr().out


def test_main_uses_sys_argv_when_arguments_are_omitted(monkeypatch):
    calls = []
    monkeypatch.setattr(aven_main.sys, "argv", ["aven", "serve", "--port", "7654"])
    monkeypatch.setattr(aven_main, "serve_web", lambda args: calls.append(args))
    main()
    assert calls == [["--port", "7654"]]
