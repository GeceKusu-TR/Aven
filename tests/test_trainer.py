import json
import pytest

from aven.incremental_learning import IncrementalLearner
from aven.trainer import LocalCorpusTrainer


def test_local_corpus_trainer_processes_one_small_example_at_a_time(tmp_path):
    source = tmp_path / "corpus.json"
    source.write_text(
        json.dumps(
            [
                {"text": "yerel motoru ölç ve sonucu kaydet", "intent": "tool"},
                {"text": "cevabı daha kısa ve açık yaz", "intent": "style"},
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)
    trainer = LocalCorpusTrainer(
        learner,
        source,
        checkpoint_path=tmp_path / "training.json",
        delay_ms=0,
    )

    stats = trainer.run()

    assert stats.processed == 2
    assert stats.total == 2
    assert stats.completed is True
    assert learner.snapshot().examples == 2
    assert json.loads((tmp_path / "training.json").read_text())['index'] == 2


def test_local_corpus_trainer_reports_checkpoint_progress(tmp_path):
    source = tmp_path / "corpus.json"
    source.write_text(
        json.dumps([{"text": "bir"}, {"text": "iki"}], ensure_ascii=False),
        encoding="utf-8",
    )
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)
    progress = []

    LocalCorpusTrainer(
        learner,
        source,
        checkpoint_path=tmp_path / "training.json",
        delay_ms=0,
    ).run(progress_callback=progress.append)

    assert [(item.index, item.processed) for item in progress] == [(1, 1), (2, 2)]
    assert progress[-1].completed is True


def test_local_corpus_trainer_resumes_after_a_limited_run(tmp_path):
    source = tmp_path / "corpus.json"
    source.write_text(
        json.dumps([{"text": "birinci"}, {"text": "ikinci"}], ensure_ascii=False),
        encoding="utf-8",
    )
    checkpoint = tmp_path / "training.json"

    first_learner = IncrementalLearner(tmp_path / "first.db", step_budget_ms=5)
    first = LocalCorpusTrainer(
        first_learner,
        source,
        checkpoint_path=checkpoint,
        delay_ms=0,
    ).run(max_examples=1)

    second_learner = IncrementalLearner(tmp_path / "second.db", step_budget_ms=5)
    second = LocalCorpusTrainer(
        second_learner,
        source,
        checkpoint_path=checkpoint,
        delay_ms=0,
    ).run()

    assert first.completed is False
    assert first.processed == 1
    assert second.processed == 1
    assert second.completed is True


def test_local_corpus_trainer_builds_a_reply_from_an_intent_record(tmp_path):
    source = tmp_path / "corpus.json"
    source.write_text(
        json.dumps(
            [{"text": "merhaba", "intent": "greeting"}],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)
    trainer = LocalCorpusTrainer(
        learner,
        source,
        checkpoint_path=tmp_path / "training.json",
        delay_ms=0,
    )

    trainer.run()

    response = learner.response_for("merhaba")
    assert response
    assert response.casefold() != "merhaba"


def test_local_corpus_trainer_builds_a_reply_for_new_conversation_intent(tmp_path):
    source = tmp_path / "corpus.json"
    source.write_text(
        json.dumps(
            [{"text": "bugün için bir plan çıkaralım", "intent": "planning"}],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)
    trainer = LocalCorpusTrainer(
        learner,
        source,
        checkpoint_path=tmp_path / "training.json",
        delay_ms=0,
    )

    trainer.run()

    response = learner.response_for("bugün için bir plan çıkaralım")
    assert response
    assert response.casefold() != "bugün için bir plan çıkaralım"


def test_local_corpus_trainer_restarts_an_old_checkpoint_format(tmp_path):
    source = tmp_path / "corpus.json"
    source.write_text(
        json.dumps([{"text": "merhaba", "intent": "greeting"}], ensure_ascii=False),
        encoding="utf-8",
    )
    checkpoint = tmp_path / "training.json"
    checkpoint.write_text(
        json.dumps(
            {
                "source": str(source.resolve()),
                "total": 1,
                "index": 1,
                "completed": True,
            }
        ),
        encoding="utf-8",
    )
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)

    stats = LocalCorpusTrainer(
        learner,
        source,
        checkpoint_path=checkpoint,
        delay_ms=0,
    ).run()

    assert stats.processed == 1
    assert learner.response_for("merhaba")


def test_local_corpus_trainer_continues_after_corpus_is_appended(tmp_path):
    source = tmp_path / "corpus.json"
    source.write_text(
        json.dumps([{"text": "birinci", "response": "İlk cevap."}], ensure_ascii=False),
        encoding="utf-8",
    )
    checkpoint = tmp_path / "training.json"
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)

    first = LocalCorpusTrainer(
        learner,
        source,
        checkpoint_path=checkpoint,
        delay_ms=0,
    ).run()

    source.write_text(
        json.dumps(
            [
                {"text": "birinci", "response": "İlk cevap."},
                {"text": "ikinci", "response": "İkinci cevap."},
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    second = LocalCorpusTrainer(
        learner,
        source,
        checkpoint_path=checkpoint,
        delay_ms=0,
    ).run()

    assert first.processed == 1
    assert second.processed == 1
    assert second.index == 2
    assert learner.snapshot().examples == 2


def test_local_corpus_trainer_rejects_checkpoint_outside_trusted_state_roots(tmp_path):
    source = tmp_path / "corpus" / "corpus.json"
    source.parent.mkdir()
    source.write_text(json.dumps([]), encoding="utf-8")
    outside = tmp_path / "outside" / "checkpoint.json"
    learner = IncrementalLearner(tmp_path / "memory.db", step_budget_ms=5)

    with pytest.raises(ValueError, match="checkpoint"):
        LocalCorpusTrainer(
            learner,
            source,
            checkpoint_path=outside,
            delay_ms=0,
        )

