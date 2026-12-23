from types import SimpleNamespace

from aven.local_model import LocalModelEngine


class FakeSession:
    def recent_turns(self, limit=None):
        turns = [
            SimpleNamespace(role="user", text="Önceki soru"),
            SimpleNamespace(role="assistant", text="Önceki yanıt"),
        ]
        return turns[-limit:] if limit else turns


class FakeModel:
    def __init__(self):
        self.calls = []
        self.closed = False

    def create_chat_completion(self, **kwargs):
        self.calls.append(kwargs)
        return {"choices": [{"message": {"content": "Kısa Türkçe yanıt."}}]}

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
