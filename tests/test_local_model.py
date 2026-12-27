from types import SimpleNamespace

import pytest

from aven.local_model import LocalModelEngine


class FakeSession:
    def recent_turns(self, limit=None):
        turns = [
            SimpleNamespace(role="user", text="Önceki soru"),
            SimpleNamespace(role="assistant", text="Önceki yanıt"),
        ]
        return turns[-limit:] if limit else turns


class FakeModel:
    def __init__(self, content="Kısa Türkçe yanıt."):
        self.content = content
        self.calls = []
        self.closed = False

    def create_chat_completion(self, **kwargs):
        self.calls.append(kwargs)
        return {"choices": [{"message": {"content": self.content}}]}

    def close(self):
        self.closed = True


def test_local_model_is_off_by_default_and_does_not_load(tmp_path):
    loaded = []
    engine = LocalModelEngine(
        model_path=tmp_path / "model.gguf",
        enabled=False,
        model_factory=lambda **kwargs: loaded.append(kwargs),
    )

    assert engine.reply("Merhaba", FakeSession()) is None
    assert loaded == []


def test_local_model_loads_lazily_with_bounded_memory_settings(tmp_path):
    model_path = tmp_path / "model.gguf"
    model_path.write_bytes(b"fixture")
    model = FakeModel()
    loaded = []

    def factory(**kwargs):
        loaded.append(kwargs)
        return model

    engine = LocalModelEngine(
        model_path=model_path,
        enabled=True,
        model_factory=factory,
        available_memory_mb=lambda: 2_000,
        idle_unload_seconds=0,
    )

    assert engine.reply("Bunu biraz açar mısın?", FakeSession()) == "Kısa Türkçe yanıt."
    assert len(loaded) == 1
    assert loaded[0]["n_ctx"] == 1_024
    assert loaded[0]["n_batch"] == 128
    assert loaded[0]["n_gpu_layers"] == 0
    assert model.calls[0]["max_tokens"] == 96
    assert "Önceki soru" in str(model.calls[0]["messages"])
    engine.close()
    assert model.closed


def test_local_model_refuses_to_load_when_memory_is_low(tmp_path):
    model_path = tmp_path / "model.gguf"
    model_path.write_bytes(b"fixture")
    loaded = []
    engine = LocalModelEngine(
        model_path=model_path,
        enabled=True,
        model_factory=lambda **kwargs: loaded.append(kwargs),
        available_memory_mb=lambda: 700,
    )

    assert engine.reply("Merhaba", FakeSession()) is None
    assert loaded == []


def test_local_model_falls_back_if_runtime_is_missing(tmp_path):
    model_path = tmp_path / "model.gguf"
    model_path.write_bytes(b"fixture")

    def missing_runtime(**kwargs):
        raise ImportError("llama_cpp is unavailable")

    engine = LocalModelEngine(
        model_path=model_path,
        enabled=True,
        model_factory=missing_runtime,
        available_memory_mb=lambda: 2_000,
    )

    assert engine.reply("Merhaba", FakeSession()) is None


class FakeTimer:
    def __init__(self, interval, function):
        self.interval = interval
        self.function = function
        self.daemon = False
        self.started = False
        self.cancelled = False

    def start(self):
        self.started = True

    def cancel(self):
        self.cancelled = True

    def fire(self):
        self.function()


@pytest.mark.parametrize("content", [" \t\n ", None])
def test_local_model_unloads_after_first_empty_completion(tmp_path, monkeypatch, content):
    model_path = tmp_path / "model.gguf"
    model_path.write_bytes(b"fixture")
    models = []
    timers = []

    def factory(**kwargs):
        model = FakeModel(content)
        models.append(model)
        return model

    def timer_factory(interval, function):
        timer = FakeTimer(interval, function)
        timers.append(timer)
        return timer

    monkeypatch.setattr("aven.local_model.threading.Timer", timer_factory)
    engine = LocalModelEngine(
        model_path=model_path,
        enabled=True,
        model_factory=factory,
        available_memory_mb=lambda: 2_000,
        idle_unload_seconds=7,
    )
    try:
        assert engine.reply("İlk soru", FakeSession()) is None
        assert len(models) == 1
        assert len(timers) == 1
        assert timers[0].started and timers[0].daemon
        assert timers[0].interval == 7
        assert not models[0].closed
        timers[0].fire()
        assert models[0].closed
        assert engine.reply("İkinci soru", FakeSession()) is None
        assert len(models) == 2
        assert len(timers) == 2
    finally:
        engine.close()
    assert models[-1].closed
    assert timers[-1].cancelled


def test_local_model_empty_reply_refreshes_existing_idle_timer(tmp_path, monkeypatch):
    model_path = tmp_path / "model.gguf"
    model_path.write_bytes(b"fixture")
    model = FakeModel()
    timers = []

    def timer_factory(interval, function):
        timer = FakeTimer(interval, function)
        timers.append(timer)
        return timer

    monkeypatch.setattr("aven.local_model.threading.Timer", timer_factory)
    engine = LocalModelEngine(
        model_path=model_path,
        enabled=True,
        model_factory=lambda **kwargs: model,
        available_memory_mb=lambda: 2_000,
        idle_unload_seconds=7,
    )
    try:
        assert engine.reply("İlk soru", FakeSession()) == "Kısa Türkçe yanıt."
        model.content = " "
        assert engine.reply("İkinci soru", FakeSession()) is None
        assert len(timers) == 2
        assert timers[0].cancelled
        timers[0].fire()  # A cancelled callback racing with rescheduling is harmless.
        assert not model.closed
        timers[1].fire()
        assert model.closed
    finally:
        engine.close()


def test_local_model_empty_reply_respects_disabled_idle_unload(tmp_path, monkeypatch):
    model_path = tmp_path / "model.gguf"
    model_path.write_bytes(b"fixture")
    model = FakeModel(" ")
    timers = []
    monkeypatch.setattr("aven.local_model.threading.Timer", lambda *args: timers.append(args))
    engine = LocalModelEngine(
        model_path=model_path,
        enabled=True,
        model_factory=lambda **kwargs: model,
        available_memory_mb=lambda: 2_000,
        idle_unload_seconds=0,
    )
    try:
        assert engine.reply("İlk soru", FakeSession()) is None
        assert timers == []
        assert not model.closed
    finally:
        engine.close()
    assert model.closed
