from aven.local_generation import LocalSentenceEngine


def test_local_sentence_engine_generates_from_cpu_local_candidates():
    engine = LocalSentenceEngine(cpu_cores=4)

    result = engine.generate(
        "Aven web paneli neden yavaş?",
        context=("NetOps paneli açıldı",),
        memory=("Yerel işlem günlüğü tutuluyor",),
    )

    assert result.backend == "local-python"
    assert result.cpu_cores == 4
    assert result.candidate_count > 1
    assert result.context_tokens > 0
    assert "web" in result.text.lower()
    assert result.text.count(".") >= 2


def test_local_sentence_engine_is_repeatable_for_same_context():
    engine = LocalSentenceEngine(cpu_cores=2)
    context = ("Önceki konu: yerel ağ kontrolü",)

    first = engine.generate("bunu nasıl daha anlaşılır yaparım?", context=context)
    second = engine.generate("bunu nasıl daha anlaşılır yaparım?", context=context)

    assert first == second


def test_local_sentence_engine_avoids_a_recent_reply_when_possible():
    engine = LocalSentenceEngine(cpu_cores=2)
    first = engine.generate("yerel plan", context=("yerel plan",))

    second = engine.generate(
        "yerel plan",
        context=("yerel plan",),
        avoid=(first.text,),
    )

    assert second.text != first.text


def test_local_sentence_engine_uses_a_question_quality_blueprint():
    engine = LocalSentenceEngine(cpu_cores=2)

    result = engine.generate(
        "Aven web paneli neden yavaş?",
        context=("Aven web paneli açıldı",),
    )

    assert "belirti" in result.text.lower()
    assert "hayat, her gün" not in result.text.lower()
    assert "bazen bir soruya" not in result.text.lower()


def test_local_sentence_engine_does_not_join_a_context_verb_to_the_topic():
    engine = LocalSentenceEngine(cpu_cores=2)

    result = engine.generate(
        "Aven web paneli neden yavaş?",
        context=("Aven web paneli açıldı",),
    )

    assert "açıldı için" not in result.text.lower()
    assert "aven web paneli" in result.text.lower()


def test_local_sentence_engine_uses_actionable_steps_for_how_questions():
    engine = LocalSentenceEngine(cpu_cores=2)

    result = engine.generate(
        "Aven Link nasıl güncellenir?",
        context=("Telefon bağlı",),
    )

    assert any(word in result.text.lower() for word in ("adım", "hedef", "kurulum"))
    assert "hayat, her gün" not in result.text.lower()


def test_local_sentence_engine_keeps_question_verbs_out_of_the_topic():
    engine = LocalSentenceEngine(cpu_cores=2)

    result = engine.generate(
        "Aven Link nasıl güncellenir?",
        context=("Telefon bağlı",),
    )

    assert "güncellenir konusunda" not in result.text.lower()
    assert "telefon bağlı" not in result.text.lower()


def test_local_sentence_engine_classifies_definition_questions():
    engine = LocalSentenceEngine(cpu_cores=2)

    result = engine.generate("Aven Link nedir?")

    assert "aven link nedir konusunda" not in result.text.lower()
    assert any(word in result.text.lower() for word in ("tanım", "açıklama", "kavram"))

