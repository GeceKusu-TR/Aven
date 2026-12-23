from aven.rivescript_engine import RiveScriptFastEngine
from aven.session import SessionState


def test_rivescript_greeting_is_local_and_turkish():
    engine = RiveScriptFastEngine()

    reply = engine.reply("Merhaba!", SessionState(), display_name="Deniz")

    assert reply is not None
    assert "Merhaba Deniz" in reply
    assert "http" not in reply.lower()


def test_rivescript_normalizes_turkish_uppercase_i():
    engine = RiveScriptFastEngine()

    reply = engine.reply("İYİ AKŞAMLAR", SessionState())

    assert reply is not None
    assert "İyi akşamlar" in reply


def test_rivescript_uses_session_topic_for_follow_up():
    engine = RiveScriptFastEngine()
    session = SessionState()
    session.last_topic = "Termux kurulumu"

    reply = engine.reply("sohbet edelim", session, display_name="Deniz")

    assert reply is not None
    assert "Termux kurulumu" in reply


def test_unmatched_text_falls_through_to_existing_dialogue():
    engine = RiveScriptFastEngine()

    assert engine.reply("bu cümle için kural yok", SessionState()) is None


def test_rivescript_reply_is_bounded_and_varies_for_repeated_thanks():
    engine = RiveScriptFastEngine()
    session = SessionState()

    first = engine.reply("teşekkürler", session)
    second = engine.reply("teşekkürler", session)

    assert first != second
    assert first is not None
    assert len(first) <= 240
