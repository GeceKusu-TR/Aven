from aven.cli import AvenApp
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


def test_thanks_gets_natural_local_replies_without_web_search(tmp_path):
    app = make_app(tmp_path)
    app.handle("merhaba")

    first = app.handle("teşekkürler")
    second = app.handle("teşekkürler")

    assert "rica" in first.lower() or "ne demek" in first.lower()
    assert first != second
    assert app.source.calls == []


def test_agreement_uses_the_previous_research_topic(tmp_path):
    app = make_app(tmp_path)
    app.handle("Ankara")

    response = app.handle("tamam")

    assert "Ankara" in response
    assert any(
        phrase in response.lower()
        for phrase in ("devam", "açalım", "sıradaki")
    )


def test_empathy_message_stays_local(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("canım sıkkın")

    assert "üzüldüm" in response.lower()
    assert app.source.calls == []


def test_empathy_variations_do_not_fall_back_to_random_web_results(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("canım sıkılıyor")

    assert "üzüldüm" in response.lower() or "buradayım" in response.lower()
    assert app.source.calls == []


def test_direct_say_request_is_answered_without_web_search(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("bana NetOps de")

    assert response == "NetOps"
    assert app.source.calls == []
