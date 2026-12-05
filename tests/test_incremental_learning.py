from aven.incremental_learning import IncrementalLearner
from aven.local_generation import LocalSentenceEngine


def test_incremental_learner_persists_a_small_learning_step(tmp_path):
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)

    learner.enqueue(
        "Aven planı nasıl ilerlesin?",
        "Ölçülebilir adımlarla ilerleyelim ve her sonucu kaydedelim.",
    )

    assert learner.pending_count() == 1
    assert learner.step() is True
    snapshot = learner.snapshot()

    assert snapshot.examples == 1
    assert snapshot.learned_tokens > 0
    assert learner.score("ölçülebilir sonuç") > 0

    reloaded = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)
    assert reloaded.snapshot().examples == 1
    assert reloaded.score("ölçülebilir sonuç") > 0


def test_local_sentence_engine_observes_each_reply_without_external_model(tmp_path):
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)
    engine = LocalSentenceEngine(cpu_cores=2, learner=learner)

    engine.observe(
        "yerel motor nasıl gelişir",
        "Yerel motor küçük ölçülebilir adımlarla gelişir.",
    )

    runtime = engine.runtime_info()
    assert runtime["backend"] == "local-python"
    assert runtime["learned_examples"] == 1
    assert runtime["learning_queue"] == 0


def test_incremental_learner_retrieves_a_learned_reply_for_similar_words(tmp_path):
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)

    learner.teach(
        "merhaba nasılsın",
        "Merhaba, iyiyim; sen nasılsın?",
    )

    assert learner.response_for("Merhaba, nasılsın?") == (
        "Merhaba, iyiyim; sen nasılsın?"
    )


def test_incremental_learner_closes_sqlite_handles_after_observing(tmp_path):
    database = tmp_path / "memory.db"
    learner = IncrementalLearner(database, step_budget_ms=5)

    learner.observe("yerel sohbet", "Yerel cevap")

    database.unlink()
    assert not database.exists()


def test_runtime_observation_does_not_create_a_trained_reply_override(tmp_path):
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)

    learner.observe("teşekkürler", "Rica ederim, buradayım.")

    assert learner.response_for("teşekkürler") is None

