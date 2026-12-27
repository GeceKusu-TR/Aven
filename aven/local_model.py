"""Optional, lazily loaded local chat model with conservative memory limits."""

from __future__ import annotations

import gc
import os
import threading
from collections.abc import Callable
from pathlib import Path

DEFAULT_MODEL_PATH = Path.home() / ".aven" / "models" / "qwen3-0.6b-q4_k_m.gguf"
MAX_MODEL_BYTES = 650 * 1024 * 1024
MIN_AVAILABLE_MEMORY_MB = 1_024
MAX_CONTEXT_TURNS = 4
MAX_TURN_CHARS = 320
MAX_REPLY_CHARS = 1_200


def _load_llama(
    *,
    model_path: str,
    n_ctx: int,
    n_batch: int,
    n_threads: int,
    n_gpu_layers: int,
    use_mmap: bool,
    use_mlock: bool,
):
    from llama_cpp import Llama

    return Llama(
        model_path=model_path,
        n_ctx=n_ctx,
        n_batch=n_batch,
        n_threads=n_threads,
        n_gpu_layers=n_gpu_layers,
        use_mmap=use_mmap,
        use_mlock=use_mlock,
        verbose=False,
    )


def _available_memory_mb() -> int | None:
    """Read Android/Linux MemAvailable without adding a monitoring dependency."""

    try:
        with Path("/proc/meminfo").open(encoding="ascii") as meminfo:
            for line in meminfo:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


class LocalModelEngine:
    """Keep model weights out of the default install and load only on demand."""

    def __init__(
        self,
        *,
        model_path: str | Path | None = None,
        enabled: bool | None = None,
        model_factory: Callable[..., object] | None = None,
        available_memory_mb: Callable[[], int | None] = _available_memory_mb,
        idle_unload_seconds: float | None = None,
        minimum_available_memory_mb: int = MIN_AVAILABLE_MEMORY_MB,
    ) -> None:
        configured_path = model_path or os.getenv("AVEN_FLASH_MODEL_PATH")
        self.model_path = (
            Path(configured_path).expanduser()
            if configured_path
            else DEFAULT_MODEL_PATH
        )
        if enabled is None:
            enabled = os.getenv("AVEN_FLASH_ENABLED", "1").strip().casefold() not in {
                "0",
                "false",
                "no",
                "off",
            }
        self.enabled = enabled
        self._model_factory = model_factory or _load_llama
        self._available_memory_mb = available_memory_mb
        if idle_unload_seconds is None:
            try:
                idle_unload_seconds = float(os.getenv("AVEN_FLASH_IDLE_SECONDS", "30"))
            except ValueError:
                idle_unload_seconds = 30
        self.idle_unload_seconds = min(300, max(0, idle_unload_seconds))
        self.minimum_available_memory_mb = max(0, minimum_available_memory_mb)
        self._model = None
        self._timer: threading.Timer | None = None
        self._lock = threading.RLock()

    @staticmethod
    def _history_messages(session, current_message: str) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        for turn in session.recent_turns(limit=MAX_CONTEXT_TURNS):
            if turn.role not in {"user", "assistant"}:
                continue
            text = " ".join(turn.text.split())[:MAX_TURN_CHARS]
            if text:
                messages.append({"role": turn.role, "content": text})
        message = " ".join(current_message.split())[:MAX_TURN_CHARS]
        messages.append({"role": "user", "content": f"{message} /no_think"})
        return messages

    def _load(self):
        if not self.model_path.is_file():
            return None
        try:
            if self.model_path.stat().st_size > MAX_MODEL_BYTES:
                return None
        except OSError:
            return None

        available = self._available_memory_mb()
        if available is not None and available < self.minimum_available_memory_mb:
            return None

        try:
            return self._model_factory(
                model_path=str(self.model_path),
                n_ctx=1_024,
                n_batch=128,
                n_threads=2,
                n_gpu_layers=0,
                use_mmap=True,
                use_mlock=False,
            )
        except (ImportError, MemoryError, OSError, RuntimeError, TypeError, ValueError):
            return None

    @staticmethod
    def _close_model(model) -> None:
        close = getattr(model, "close", None)
        if callable(close):
            try:
                close()
            except (OSError, RuntimeError):
                close = None
        del model
        gc.collect()

    def _unload_if_idle(self, timer: threading.Timer) -> None:
        with self._lock:
            if self._timer is not timer:
                return
            model, self._model = self._model, None
            self._timer = None
        if model is not None:
            self._close_model(model)

    def _schedule_unload(self) -> None:
        if self.idle_unload_seconds <= 0:
            return
        if self._timer is not None:
            self._timer.cancel()
        timer = threading.Timer(
            self.idle_unload_seconds, lambda: self._unload_if_idle(timer)
        )
        timer.daemon = True
        self._timer = timer
        timer.start()

    def reply(self, message: str, session) -> str | None:
        if not self.enabled:
            return None
        with self._lock:
            if self._model is None:
                self._model = self._load()
            model = self._model
            if model is None:
                return None

            try:
                result = model.create_chat_completion(
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Sen Aven'in yerel sohbet motorusun. Kullanıcının diliyle, "
                                "doğal ve kısa yanıt ver; çoğunlukla Türkçe konuş. "
                                "Bilmediğin güncel bilgiyi uydurma; arama gerektiğinde "
                                "Aven'ın arama akışına bırak. Cihazda işlem yaptığını "
                                "iddia etme ve komut çalıştırma."
                            ),
                        },
                        *self._history_messages(session, message),
                    ],
                    max_tokens=96,
                    temperature=0.65,
                    top_p=0.85,
                    repeat_penalty=1.1,
                )
                content = result["choices"][0]["message"]["content"]
                self._schedule_unload()
                reply = " ".join(content.split()).strip() if isinstance(content, str) else ""
                if not reply:
                    return None
                return reply[:MAX_REPLY_CHARS]
            except (
                KeyError,
                MemoryError,
                OSError,
                RuntimeError,
                TypeError,
                ValueError,
            ):
                model, self._model = self._model, None
                self._close_model(model)
                return None

    def close(self) -> None:
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            model, self._model = self._model, None
        if model is not None:
            self._close_model(model)
