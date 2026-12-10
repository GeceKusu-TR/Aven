from main import build_banner
import json

from aven.banner import render_logo, render_logo_lines, render_startup_panel
from aven.__main__ import format_chat_turn, input_prompt
from aven.__main__ import link_token


def test_terminal_banner_mentions_power_commands():
    banner = build_banner()

    assert "Aven 6.0" in banner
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
