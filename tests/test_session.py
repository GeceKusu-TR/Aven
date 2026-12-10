from aven.commands import parse_command
from aven.session import SessionState, Turn
from aven.sources import SourceDocument


def test_command_parser_supports_core_terminal_commands():
    research = parse_command("/ara Ankara")
    sources = parse_command("/kaynaklar")
    exit_command = parse_command("/exit")

    assert research.name == "research"
    assert research.args == "Ankara"
    assert sources.name == "sources"
    assert exit_command.name == "exit"


def test_command_parser_keeps_netops_and_page_reading_explicit():
    net = parse_command("/net dns example.com")
    read = parse_command("/oku https://example.com")

    assert net.name == "netops"
    assert net.args == "dns example.com"
    assert read.name == "read_url"
    assert read.args == "https://example.com"


def test_command_parser_supports_explicit_teaching():
    teach = parse_command("/öğret merhaba => Selam, buradayım.")

    assert teach.name == "teach"
    assert teach.args == "merhaba => Selam, buradayım."


def test_session_keeps_bounded_turns_and_research_context():
    state = SessionState(max_turns=2)
    source = SourceDocument(
        title="Ankara",
        url="https://example.test/ankara",
        text="Ankara, Türkiye'nin başkentidir.",
    )

    state.add_turn("user", "bir")
    state.add_turn("assistant", "iki")
    state.add_turn("user", "üç")
    state.set_research_context("Ankara", [source])

    assert [turn.text for turn in state.recent_turns()] == ["iki", "üç"]
    assert state.last_topic == "Ankara"
    assert state.last_sources[0].title == "Ankara"


def test_session_can_replace_turns_from_shared_storage():
    state = SessionState(max_turns=2)

    state.replace_turns(
        [
            Turn(role="user", text="bir"),
            Turn(role="assistant", text="iki"),
            Turn(role="user", text="üç"),
        ]
    )

    assert [turn.text for turn in state.recent_turns()] == ["iki", "üç"]


def test_session_exports_markdown_without_ui_dependency():
    state = SessionState()
    state.add_turn("user", "Merhaba")
    state.add_turn("assistant", "Merhaba, ben Aven.")

    markdown = state.to_markdown()

    assert "# Aven Sohbeti" in markdown
    assert "## Kullanıcı" in markdown
    assert "## Aven" in markdown
