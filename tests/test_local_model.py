import sys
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
        user_name="Deniz",
        model_factory=factory,
        available_memory_mb=lambda: 2_500,
        idle_unload_seconds=0,
    )

    assert engine.reply("Bunu biraz açar mısın?", FakeSession()) == "Kısa Türkçe yanıt."
    assert len(loaded) == 1
    assert loaded[0]["n_ctx"] == 1_024
    assert loaded[0]["n_batch"] == 128
    assert loaded[0]["n_gpu_layers"] == 0
    assert model.calls[0]["max_tokens"] == 256
    assert "Deniz" in model.calls[0]["messages"][0]["content"]
    assert "Önceki soru" in str(model.calls[0]["messages"])
    assert "/no_think" not in model.calls[0]["messages"][-1]["content"]
    engine.close()
    assert model.closed


def test_default_local_model_uses_qwen_1_7b_shards(tmp_path, monkeypatch):
    from aven import local_model

    model_dir = tmp_path / ".aven" / "models"
    model_dir.mkdir(parents=True)
    qwen = model_dir / "qwen3-1.7b-q4_k_m-00001-of-00002.gguf"
    qwen.write_bytes(b"qwen shard one")
    (model_dir / "qwen3-1.7b-q4_k_m-00002-of-00002.gguf").write_bytes(
        b"qwen shard two"
    )
    monkeypatch.setattr(local_model.Path, "home", lambda: tmp_path)
    loaded = []
    engine = LocalModelEngine(
        enabled=True,
        model_factory=lambda **kwargs: loaded.append(kwargs) or FakeModel(),
        available_memory_mb=lambda: 2_500,
        idle_unload_seconds=0,
    )

    assert engine.reply("Merhaba", FakeSession()) == "Kısa Türkçe yanıt."
    assert loaded[0]["model_path"] == str(qwen)


def test_llama_loader_uses_gguf_embedded_chat_template(monkeypatch):
    from aven import local_model

    calls = []

    class FakeLlama:
        def __init__(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.setitem(sys.modules, "llama_cpp", SimpleNamespace(Llama=FakeLlama))
    local_model._load_llama(
        model_path="gemma.gguf",
        n_ctx=1_024,
        n_batch=128,
        n_threads=2,
        n_gpu_layers=0,
        use_mmap=True,
        use_mlock=False,
    )

    assert "chat_format" not in calls[0]


def test_local_model_hides_qwen_thinking_content(tmp_path):
    model_path = tmp_path / "model.gguf"
    model_path.write_bytes(b"fixture")
    model = FakeModel()
    model.create_chat_completion = lambda **kwargs: {
        "choices": [
            {
                "message": {
                    "content": "<think>iç taslak</think> Merhaba Deniz."
                }
            }
        ]
    }
    engine = LocalModelEngine(
        model_path=model_path,
        enabled=True,
        model_factory=lambda **kwargs: model,
        available_memory_mb=lambda: 2_500,
        idle_unload_seconds=0,
    )

    assert engine.reply("Merhaba", FakeSession()) == "Merhaba Deniz."
    engine.close()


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


def test_local_model_refuses_incomplete_qwen_shards(tmp_path):
    shard_one = tmp_path / "qwen3-1.7b-q4_k_m-00001-of-00002.gguf"
    shard_one.write_bytes(b"first shard")
    loaded = []
    engine = LocalModelEngine(
        model_path=shard_one,
        enabled=True,
        model_factory=lambda **kwargs: loaded.append(kwargs),
        available_memory_mb=lambda: 3_000,
    )

    assert engine.reply("Merhaba", FakeSession()) is None
    assert loaded == []


def test_local_model_pc_test_allows_the_unsplit_qwen_download():
    from aven import local_model

    assert local_model.MAX_MODEL_BYTES >= 1_300 * 1024 * 1024


def test_new_model_does_not_silently_load_legacy_qwen_weights(tmp_path, monkeypatch):
    from aven import local_model

    model_dir = tmp_path / ".aven" / "models"
    model_dir.mkdir(parents=True)
    legacy = model_dir / "qwen3-0.6b-q4_k_m.gguf"
    legacy.write_bytes(b"legacy model")
    monkeypatch.setattr(local_model.Path, "home", lambda: tmp_path)
    loaded = []
    engine = LocalModelEngine(
        enabled=True,
        model_factory=lambda **kwargs: loaded.append(kwargs) or FakeModel(),
        available_memory_mb=lambda: 2_500,
        idle_unload_seconds=0,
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
        available_memory_mb=lambda: 2_500,
    )

    assert engine.reply("Merhaba", FakeSession()) is None


def test_termux_llama_server_is_used_when_python_extension_is_missing(monkeypatch):
    from aven import local_model

    sentinel = object()
    calls = []
    monkeypatch.setitem(sys.modules, "llama_cpp", None)
    monkeypatch.setattr(local_model.shutil, "which", lambda name: "/usr/bin/llama-server")

    def load_server(binary, **options):
        calls.append((binary, options))
        return sentinel

    monkeypatch.setattr(local_model, "_load_llama_server", load_server)

    result = local_model._load_llama(
        model_path="/data/model.gguf",
        n_ctx=1_024,
        n_batch=128,
        n_threads=2,
        n_gpu_layers=0,
        use_mmap=True,
        use_mlock=False,
    )

    assert result is sentinel
    assert calls == [
        (
            "/usr/bin/llama-server",
            {
                "model_path": "/data/model.gguf",
                "n_ctx": 1_024,
                "n_batch": 128,
                "n_threads": 2,
                "n_gpu_layers": 0,
            },
        )
    ]
