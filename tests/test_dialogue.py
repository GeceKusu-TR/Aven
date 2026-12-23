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


def test_thanks_gets_natural_local_replies_without_web_search(tmp_path):
    app = make_app(tmp_path)
    app.handle("merhaba")

    first = app.handle("teşekkürler")
    second = app.handle("teşekkürler")

    assert "rica" in first.lower() or "ne demek" in first.lower()
    assert first != second
    assert app.source.calls == []


def test_greeting_is_expanded_into_a_full_local_paragraph(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("merhaba")

    assert response.count(".") >= 3
    assert "kaynak:" not in response.lower()
    assert "http" not in response.lower()
    assert "bazen bir soruya hemen cevap bulmak yerine" not in response.lower()
    assert app.source.calls == []


def test_casual_chat_uses_the_previous_topic_without_generic_filler(tmp_path):
    app = make_app(tmp_path)
    app.handle("Ankara")

    response = app.handle("sohbet edelim")

    assert "ankara" in response.lower()
    assert "bazen bir soruya hemen cevap bulmak yerine" not in response.lower()
    assert "?" in response


def test_natural_goodbye_renders_the_name_in_the_whole_reply(tmp_path):
    app = make_app(tmp_path)
    app.handle("/ad Deniz")

    response = app.handle("görüşürüz")

    assert "Görüşürüz Deniz" in response
    assert "Ne zaman dönersen" in response
    assert "{ad}" not in response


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


def test_casual_question_gets_a_local_natural_reply(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("ne yapıyorsun")

    assert "seninle" in response.lower() or "buradayım" in response.lower()
    assert app.source.calls == []


def test_chat_invitation_stays_local(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("sohbet edelim")

    assert "konuş" in response.lower() or "konu" in response.lower()
    assert app.source.calls == []


def test_personal_statement_becomes_a_contextual_reply_without_web_search(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("Ben Aven için sesli konuşma yapıyorum.")

    assert app.source.calls == []
    assert "sesli" in response.lower() or "konuşma" in response.lower()
    assert "?" in response


def test_contextual_follow_up_keeps_the_previous_subject_local(tmp_path):
    app = make_app(tmp_path)
    app.handle("Ben Aven için sesli konuşma yapıyorum.")

    response = app.handle("Bunu daha akıllı yapabilir misin?")

    assert app.source.calls == []
    assert "sesli" in response.lower() or "konuşma" in response.lower()
    assert "?" in response


def test_voice_problem_gets_a_direct_local_troubleshooting_reply(tmp_path):
    app = make_app(tmp_path)
    app.handle("Ben Aven için sesli konuşma yapıyorum.")

    response = app.handle("Konuşamıyor.")

    assert app.source.calls == []
    assert any(word in response.lower() for word in ("mikrofon", "ses", "izin"))


def test_follow_up_after_voice_problem_returns_to_the_voice_topic(tmp_path):
    app = make_app(tmp_path)
    app.handle("Ben Aven için sesli konuşma yapıyorum.")
    app.handle("Konuşamıyor.")

    response = app.handle("Sohbet edelim.")

    assert "sesli" in response.lower() or "konuşma" in response.lower()
    assert "konuşamıyor" not in response.lower()
    assert app.source.calls == []


def test_request_for_a_story_stays_local(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("bir şey anlat")

    assert response
    assert "kaynak:" not in response.lower()
    assert app.source.calls == []


def test_tired_message_gets_empathy_instead_of_goodbye(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("ben bugün yoruldum")

    assert "görüşürüz" not in response.lower()
    assert "üzüldüm" in response.lower() or "buradayım" in response.lower()
    assert app.source.calls == []


def test_opinion_question_asks_for_a_topic_without_fabricating(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("senin fikrin ne")

    assert "hangi konu" in response.lower() or "konu" in response.lower()
    assert app.source.calls == []


def test_affection_message_stays_local(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("seni seviyorum")

    assert "teşekkür" in response.lower() or "buradayım" in response.lower()
    assert "kaynak:" not in response.lower()


def test_flash_model_handles_unmatched_chat_after_fast_rules(tmp_path):
    app = make_app(tmp_path)
    calls = []

    class FakeModel:
        def reply(self, message, session):
            calls.append((message, session.last_user_message()))
            return "Bu, modelden gelen kısa bir yanıt."

    app.dialogue.local_model = FakeModel()
    response = app.handle("Bugün kafamda dönüp duran bir düşünceyi anlamlandırmaya çalışıyorum")

    assert response == "Bu, modelden gelen kısa bir yanıt."
    assert calls == [("Bugün kafamda dönüp duran bir düşünceyi anlamlandırmaya çalışıyorum", None)]


def test_flash_model_does_not_intercept_web_research(tmp_path):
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


def test_planning_request_gets_a_local_next_step(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("bir plan yapalım")

    assert "hedef" in response.lower()
    assert "kaynak:" not in response.lower()
    assert app.source.calls == []


def test_clarification_request_stays_local(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("bunu daha basit anlatır mısın?")

    assert "basit" in response.lower() or "açıkl" in response.lower()
    assert "kaynak:" not in response.lower()
    assert app.source.calls == []


def test_frustration_message_gets_local_support(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("bu çalışmıyor, kafayı yiyeceğim")

    assert "sorun" in response.lower() or "buradayım" in response.lower()
    assert "kaynak:" not in response.lower()
    assert app.source.calls == []


def test_health_concern_gets_empathy_without_web_search(tmp_path):
    app = make_app(tmp_path)

    response = app.handle("annem hasta")

    assert "üzüldüm" in response.lower() or "buradayım" in response.lower()
    assert app.source.calls == []


def test_dialogue_pick_avoids_a_recent_assistant_reply(tmp_path):
    app = make_app(tmp_path)
    app.session.add_turn("assistant", "A")

    response = app.dialogue._pick(("A", "B"), app.session)

    assert response == "B"


def test_new_conversation_intents_get_local_replies(tmp_path):
    app = make_app(tmp_path)

    messages = (
        "sana karşı güzel duygular besliyorum",
        "bugün için bir plan çıkaralım",
        "bunu daha sade şekilde açıklar mısın",
        "bu hata beni çıldırtıyor",
        "kardeşim hastanede, çok endişeliyim",
    )

    responses = [app.handle(message) for message in messages]

    assert all(response for response in responses)
    assert all("kaynak:" not in response.lower() for response in responses)
    assert app.source.calls == []
