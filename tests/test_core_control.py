import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import aven.core_control as core_control
from aven.core_control import CoreControl


class Memory:
    def count(self):
        return 2

    def conversation_count(self):
        return 4


class Learner:
    def __init__(self):
        self.max_examples = None

    def set_max_examples(self, limit):
        self.max_examples = limit

    def snapshot(self):
        return SimpleNamespace(examples=9, pending=3)


class App:
    def __init__(self, learner=None):
        self.memory = Memory()
        self.local_generator = SimpleNamespace(learner=learner) if learner is not None else None


class FakeThread:
    def __init__(self, *, target, args, name, daemon):
        self.target = target
        self.args = args
        self.name = name
        self.daemon = daemon
        self.started = False
        self.alive = False
        self.join_timeout = None

    def start(self):
        self.started = True
        self.alive = True

    def is_alive(self):
        return self.alive

    def join(self, timeout=None):
        self.join_timeout = timeout


class FakeTrainer:
    def __init__(self, learner, source, *, checkpoint_path, delay_ms, reset, checkpoint_roots):
        self.learner = learner
        self.source = source
        self.checkpoint_path = checkpoint_path
        self.checkpoint_roots = checkpoint_roots
        self.delay_ms = delay_ms
        self.reset = reset
        self.index = 0
        self.records = [1, 2]

    def run(self, *, max_examples, stop_event, progress_callback):
        self.max_examples = max_examples
        self.stop_event = stop_event
        stats = SimpleNamespace(
            processed=1, index=1, total=2, completed=False
        )
        progress_callback(stats)
        return SimpleNamespace(
            processed=2, index=2, total=2, completed=True
        )


def _core(tmp_path, *, learner=None, source=b"[]", settings=None):
    source_path = tmp_path / "corpus.json"
    source_path.write_bytes(source)
    settings_path = tmp_path / "control.json"
    if settings is not None:
        settings_path.write_text(json.dumps(settings), encoding="utf-8")
    return CoreControl(
        App(learner),
        settings_path=settings_path,
        source_path=source_path,
        checkpoint_path=tmp_path / "training.json",
    )


def test_load_settings_uses_defaults_for_missing_corrupt_and_non_object_files(tmp_path):
    missing = CoreControl(App(), settings_path=tmp_path / "missing.json", source_path=tmp_path / "absent")
    assert missing.settings == core_control.DEFAULT_SETTINGS
    assert missing.snapshot()["memory"]["learning_examples"] == 0
    assert missing.snapshot()["memory"]["learning_queue"] == 0

    path = tmp_path / "bad.json"
    path.write_text("{", encoding="utf-8")
    assert CoreControl(App(), settings_path=path, source_path=tmp_path / "absent").settings == core_control.DEFAULT_SETTINGS

    path.write_text("[]", encoding="utf-8")
    assert CoreControl(App(), settings_path=path, source_path=tmp_path / "absent").settings == core_control.DEFAULT_SETTINGS


@pytest.mark.parametrize(
    "key,value",
    [
        ("memory_limit", True), ("memory_limit", 0), ("memory_limit", 1_000_001),
        ("training_limit", -1), ("training_limit", 1_000_001),
        ("training_delay_ms", -1), ("training_delay_ms", 60_001),
        ("training_budget_ms", 0.5), ("training_budget_ms", 1000.1),
        ("unknown", 1),
    ],
)
def test_core_settings_reject_invalid_values(key, value):
    with pytest.raises(ValueError):
        CoreControl._validated_value(key, value)


def test_load_settings_ignores_invalid_fields_and_applies_valid_values(tmp_path):
    control = _core(
        tmp_path,
        settings={
            "memory_limit": 0,
            "training_limit": "123",
            "training_delay_ms": True,
            "training_budget_ms": "3.5",
            "extra": 5,
        },
    )
    assert control.settings == {
        "memory_limit": 100000,
        "training_limit": 123,
        "training_delay_ms": 250,
        "training_budget_ms": 3.5,
    }


def test_update_accepts_nested_settings_persists_and_applies_memory_limit(tmp_path):
    learner = Learner()
    control = _core(tmp_path, learner=learner)
    updated = control.update({"settings": {"memory_limit": "5000", "training_limit": 0}})
    assert updated["memory_limit"] == 5000
    assert updated["training_limit"] == 0
    assert learner.max_examples == 5000
    saved = json.loads(control.settings_path.read_text(encoding="utf-8"))
    assert saved == updated


def test_update_rejects_non_object_and_does_not_apply_unknown_keys(tmp_path):
    control = _core(tmp_path)
    with pytest.raises(ValueError, match="nesne"):
        control.update({"settings": []})
    assert control.update({"irrelevant": 3}) == core_control.DEFAULT_SETTINGS


def test_source_total_handles_missing_invalid_and_non_list_sources(tmp_path):
    control = CoreControl(App(), settings_path=tmp_path / "settings", source_path=tmp_path / "missing")
    assert control._source_total() == 0
    control.source_path.write_text("{", encoding="utf-8")
    assert control._source_total() == 0
    control.source_path.write_text('{"records": []}', encoding="utf-8")
    assert control._source_total() == 0
    control.source_path.write_text("[1, 2, 3]", encoding="utf-8")
    assert control._source_total() == 3


def test_apply_memory_limit_skips_missing_learner_or_setter(tmp_path):
    class GeneratorWithoutLearner:
        pass
    app = App()
    app.local_generator = GeneratorWithoutLearner()
    control = CoreControl(app, settings_path=tmp_path / "settings", source_path=tmp_path / "missing")
    assert control.settings["memory_limit"] == 100000

    app.local_generator = None
    control._apply_memory_limit()


def test_start_training_reports_missing_source_and_missing_learner(tmp_path):
    learner = Learner()
    control = CoreControl(
        App(learner), settings_path=tmp_path / "settings",
        source_path=tmp_path / "missing",
    )
    with pytest.raises(ValueError, match="kaynağı bulunamadı"):
        control.start_training()

    source = tmp_path / "corpus.json"
    source.write_text("[]", encoding="utf-8")
    control = CoreControl(
        App(), settings_path=tmp_path / "settings2", source_path=source
    )
    with pytest.raises(ValueError, match="motoru hazır değil"):
        control.start_training()


def test_start_training_handles_already_running_and_completed_checkpoints(tmp_path, monkeypatch):
    source = tmp_path / "corpus.json"
    source.write_text("[1]", encoding="utf-8")
    learner = Learner()
    control = CoreControl(App(learner), settings_path=tmp_path / "settings", source_path=source)
    control._training_thread = FakeThread(target=lambda: None, args=(), name="active", daemon=True)
    control._training_thread.alive = True
    assert control.start_training() == "already_running"

    monkeypatch.setattr(
        core_control, "LocalCorpusTrainer",
        lambda *_args, **_kwargs: SimpleNamespace(index=1, records=[1]),
    )
    control._training_thread = None
    assert control.start_training() == "completed"
    assert control.snapshot()["training"]["completed"] is True
    assert control.snapshot()["training"]["running"] is False


def test_start_training_creates_worker_and_uses_configured_limit(tmp_path, monkeypatch):
    source = tmp_path / "corpus.json"
    source.write_text("[1, 2]", encoding="utf-8")
    learner = Learner()
    control = CoreControl(
        App(learner), settings_path=tmp_path / "settings",
        source_path=source, checkpoint_path=tmp_path / "state.json",
    )
    control.update({"training_limit": 7, "training_delay_ms": 9})
    trainers = []
    def make_trainer(*args, **kwargs):
        trainer = FakeTrainer(*args, **kwargs)
        trainers.append(trainer)
        return trainer
    monkeypatch.setattr(core_control, "LocalCorpusTrainer", make_trainer)
    monkeypatch.setattr(core_control, "Thread", FakeThread)
    assert control.start_training(reset=True) == "started"
    assert trainers[0].delay_ms == 9
    assert trainers[0].checkpoint_roots == (tmp_path,)
    assert trainers[0].reset is True
    assert control._training_thread.started is True
    assert control._training_thread.name == "aven-training"
    assert control.stop_training() == "stopping"
    assert control._stop_event.is_set()


def test_training_worker_reports_progress_and_completion(tmp_path):
    control = _core(tmp_path, learner=Learner())
    trainer = FakeTrainer(
        Learner(), control.source_path,
        checkpoint_path=control.checkpoint_path, delay_ms=0, reset=False,
        checkpoint_roots=(tmp_path,),
    )
    event = core_control.Event()
    control._run_training(trainer, event)
    state = control.snapshot()["training"]
    assert state["running"] is False
    assert state["completed"] is True
    assert state["processed"] == 2
    assert state["index"] == 2


def test_training_worker_captures_errors_and_shutdown_joins_worker(tmp_path):
    control = _core(tmp_path, learner=Learner())
    class FailingTrainer:
        def run(self, **_kwargs):
            raise RuntimeError("training failed")
    control._run_training(FailingTrainer(), core_control.Event())
    assert control.snapshot()["training"]["error"] == "training failed"
    assert control.stop_training() == "idle"

    worker = FakeThread(target=lambda: None, args=(), name="worker", daemon=True)
    worker.alive = True
    control._training_thread = worker
    control._stop_event = core_control.Event()
    control.shutdown()
    assert control._stop_event.is_set()
    assert worker.join_timeout == 1.0
