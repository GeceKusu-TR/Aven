from aven.cli import AvenApp
from aven.dialogue import DialogueEngine
from aven.sources import SourceDocument


class FakeSource:
    def __init__(self):
        self.calls = []

    def search(self, query):
        self.calls.append(query)
        return [
            SourceDocument(
                title="Ankara",
                url="https://tr.wikipedia.org/wiki/Ankara",
                text="Ankara, Türkiye'nin başkentidir.",
            )
        ]


def make_app(tmp_path):
    return AvenApp(
        source=FakeSource(),
        memory_path=tmp_path / "memory.db",
        profile_path=tmp_path / "profile.json",
    )


def test_direct_phrase_parser_keeps_supported_turkish_forms():
    assert DialogueEngine._direct_phrase("Bana merhaba de") == "merhaba"
    assert DialogueEngine._direct_phrase("şunu güzel bir gün söyle") == "güzel bir gün"
    assert DialogueEngine._direct_phrase("düz bir cümle") is None


def test_qwen_is_the_first_handler_for_chat_and_keeps_context(tmp_path):
    app = make_app(tmp_path)
    calls = []

    class FakeModel:
        def reply(self, message, session):
            calls.append((message, [turn.text for turn in session.recent_turns()]))
            return "Qwen tarafından üretilen cevap."

    app.dialogue.local_model = FakeModel()
    app.handle("merhaba")
    response = app.handle("sohbet edelim")

    assert response == "Qwen tarafından üretilen cevap."
    assert calls[0][0] == "merhaba"
    assert "merhaba" in calls[1][1]
    assert app.source.calls == []


def test_chat_does_not_fall_back_to_canned_replies_when_model_is_unavailable(tmp_path):
    app = make_app(tmp_path)
    app.dialogue.local_model = type("UnavailableModel", (), {"reply": lambda *_: None})()

    response = app.handle("merhaba")

    assert "Aven 9.0 Fast" in response
    assert "İki Qwen GGUF parçasını" in response
    assert "yerel sohbet motoru" in response
    assert "Hayat, her gün" not in response
    assert app.source.calls == []


def test_single_unknown_word_is_sent_to_qwen_instead_of_local_research(tmp_path):
    app = make_app(tmp_path)
    calls = []

    class FakeModel:
        def reply(self, message, session):
            calls.append(message)
            return "Qwen yanıtı."

    app.dialogue.local_model = FakeModel()

    assert app.handle("dal") == "Qwen yanıtı."
    assert calls == ["dal"]
    assert app.source.calls == []


def test_direct_say_request_does_not_load_the_model_or_search(tmp_path):
    app = make_app(tmp_path)
    app.dialogue.local_model = type(
        "UnexpectedModel",
        (),
        {"reply": lambda *_: (_ for _ in ()).throw(AssertionError("model called"))},
    )()

    assert app.handle("bana NetOps de") == "NetOps"
    assert app.source.calls == []


def test_qwen_does_not_intercept_web_research(tmp_path):
    app = make_app(tmp_path)
    calls = []

    class FakeModel:
        def reply(self, message, session):
            calls.append(message)
            return "Model yanıtı"

    app.dialogue.local_model = FakeModel()
    response = app.handle("Türkiye'nin başkenti neresi?")

    assert response
    assert calls == []
    assert app.source.calls


def test_qwen_does_not_intercept_device_utilities(tmp_path):
    app = make_app(tmp_path)
    calls = []

    class FakeModel:
        def reply(self, message, session):
            calls.append(message)
            return "Model yanıtı"

    app.dialogue.local_model = FakeModel()
    response = app.handle("saat kaç")

    assert response
    assert calls == []
