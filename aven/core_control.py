"""Local control plane shared by the Aven Core and Aven Link."""

from __future__ import annotations

from pathlib import Path
import json
from threading import Event, RLock, Thread
import time
from typing import Any

from .trainer import LocalCorpusTrainer


DEFAULT_SETTINGS: dict[str, int | float] = {
    "memory_limit": 100000,
    "training_limit": 4200,
    "training_delay_ms": 250,
    "training_budget_ms": 2.0,
}


class CoreControl:
    """Persist and execute the small set of controls exposed to Aven Link."""

    def __init__(
        self,
        app: Any,
        *,
        settings_path: Path | None = None,
        source_path: Path | None = None,
        checkpoint_path: Path | None = None,
    ) -> None:
        self.app = app
        self.settings_path = Path(
            settings_path or Path.home() / ".aven" / "core_control.json"
        )
        self.source_path = Path(
            source_path
            or Path(__file__).resolve().parent.parent
            / "data"
            / "turkish_dialogue_corpus.json"
        )
        self.checkpoint_path = Path(
            checkpoint_path
            or self.settings_path.with_name("training_state.json")
        )
        self._lock = RLock()
        self._stop_event: Event | None = None
        self._training_thread: Thread | None = None
        self._settings = self._load_settings()
        self._training: dict[str, Any] = {
            "running": False,
            "processed": 0,
            "index": 0,
            "total": self._source_total(),
            "completed": False,
            "error": "",
        }
        self._apply_memory_limit()

    def _load_settings(self) -> dict[str, int | float]:
        settings = dict(DEFAULT_SETTINGS)
        try:
            payload = json.loads(self.settings_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, json.JSONDecodeError):
            return settings
        if not isinstance(payload, dict):
            return settings
        for key in DEFAULT_SETTINGS:
            if key not in payload:
                continue
            try:
                settings[key] = self._validated_value(key, payload[key])
            except ValueError:
                continue
        source_total = self._source_total()
        if source_total and int(settings["training_limit"]) > 0:
            settings["training_limit"] = min(
                int(settings["training_limit"]), source_total
            )
        return settings

    @staticmethod
    def _validated_value(key: str, value: Any) -> int | float:
        if isinstance(value, bool):
            raise ValueError(f"{key} sayısal olmalı.")
        if key == "memory_limit":
            result = int(value)
            if not 1 <= result <= 1_000_000:
                raise ValueError("Hafıza limiti 1-1000000 arasında olmalı.")
            return result
        if key == "training_limit":
            result = int(value)
            if not 0 <= result <= 1_000_000:
                raise ValueError("Eğitim limiti 0-1000000 arasında olmalı.")
            return result
        if key == "training_delay_ms":
            result = int(value)
            if not 0 <= result <= 60_000:
                raise ValueError("Eğitim gecikmesi 0-60000 ms arasında olmalı.")
            return result
        if key == "training_budget_ms":
            result = float(value)
            if not 1.0 <= result <= 1000.0:
                raise ValueError("CPU bütçesi 1-1000 ms arasında olmalı.")
            return result
        raise ValueError(f"Bilinmeyen Core ayarı: {key}")

    def _persist_settings(self) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.settings_path.with_suffix(self.settings_path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(self._settings, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary.replace(self.settings_path)

    def _learner(self) -> Any | None:
        generator = getattr(self.app, "local_generator", None)
        return getattr(generator, "learner", None)

    def _apply_memory_limit(self) -> None:
        learner = self._learner()
        if learner is not None and hasattr(learner, "set_max_examples"):
            learner.set_max_examples(int(self._settings["memory_limit"]))

    @property
    def settings(self) -> dict[str, int | float]:
        with self._lock:
            return dict(self._settings)

    def update(self, payload: dict[str, Any]) -> dict[str, int | float]:
        values = payload.get("settings", payload)
        if not isinstance(values, dict):
            raise ValueError("Core ayarları nesne olmalı.")
        with self._lock:
            updated = dict(self._settings)
            for key in DEFAULT_SETTINGS:
                if key in values:
                    updated[key] = self._validated_value(key, values[key])
            source_total = self._source_total()
            if source_total and int(updated["training_limit"]) > 0:
                updated["training_limit"] = min(
                    int(updated["training_limit"]), source_total
                )
            self._settings = updated
            self._persist_settings()
            self._apply_memory_limit()
            return dict(self._settings)

    def _training_payload(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._training)

    def _source_total(self) -> int:
        try:
            payload = json.loads(self.source_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, json.JSONDecodeError):
            return 0
        return len(payload) if isinstance(payload, list) else 0

    def snapshot(self) -> dict[str, Any]:
        learner = self._learner()
        learning = learner.snapshot() if learner is not None else None
        return {
            "settings": self.settings,
            "memory": {
                "research_records": self.app.memory.count(),
                "conversation_turns": self.app.memory.conversation_count(),
                "learning_examples": learning.examples if learning else 0,
                "learning_queue": learning.pending if learning else 0,
            },
            "training": self._training_payload(),
        }

    def start_training(self, *, reset: bool = False) -> str:
        with self._lock:
            if self._training_thread is not None and self._training_thread.is_alive():
                return "already_running"
            if not self.source_path.is_file():
                raise ValueError(f"Eğitim kaynağı bulunamadı: {self.source_path}")
            learner = self._learner()
            if learner is None:
                raise ValueError("Aven yerel öğrenme motoru hazır değil.")
            self._apply_memory_limit()
            trainer = LocalCorpusTrainer(
                learner,
                self.source_path,
                checkpoint_path=self.checkpoint_path,
                delay_ms=int(self._settings["training_delay_ms"]),
                reset=reset,
            )
            self._stop_event = Event()
            self._training = {
                "running": True,
                "processed": 0,
                "index": trainer.index,
                "total": len(trainer.records),
                "completed": trainer.index >= len(trainer.records),
                "error": "",
                "started_at": time.time(),
            }
            if trainer.index >= len(trainer.records):
                self._training["running"] = False
                self._training["completed"] = True
                return "completed"
            thread = Thread(
                target=self._run_training,
                args=(trainer, self._stop_event),
                name="aven-training",
                daemon=True,
            )
            self._training_thread = thread
            thread.start()
            return "started"

    def _run_training(self, trainer: LocalCorpusTrainer, stop_event: Event) -> None:
        try:
            limit = int(self._settings["training_limit"])

            def on_progress(stats: Any) -> None:
                with self._lock:
                    self._training.update(
                        {
                            "running": not stats.completed,
                            "processed": stats.processed,
                            "index": stats.index,
                            "total": stats.total,
                            "completed": stats.completed,
                            "updated_at": time.time(),
                        }
                    )

            stats = trainer.run(
                max_examples=limit if limit > 0 else None,
                stop_event=stop_event,
                progress_callback=on_progress,
            )
            with self._lock:
                self._training.update(
                    {
                        "running": False,
                        "processed": stats.processed,
                        "index": stats.index,
                        "total": stats.total,
                        "completed": stats.completed,
                        "error": "",
                        "updated_at": time.time(),
                    }
                )
        except Exception as exc:
            with self._lock:
                self._training.update(
                    {
                        "running": False,
                        "error": str(exc),
                        "updated_at": time.time(),
                    }
                )

    def stop_training(self) -> str:
        with self._lock:
            if self._training_thread is None or not self._training_thread.is_alive():
                return "idle"
            if self._stop_event is not None:
                self._stop_event.set()
            return "stopping"

    def shutdown(self) -> None:
        self.stop_training()
        thread = self._training_thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.0)
