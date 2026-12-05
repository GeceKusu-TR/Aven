"""Checkpointed, low-cost local corpus training for Aven."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from threading import Event
import time
from typing import Any

from .incremental_learning import IncrementalLearner


@dataclass(frozen=True)
class TrainingStats:
    processed: int
    total: int
    index: int
    completed: bool


class LocalCorpusTrainer:
    """Feed local text examples to the incremental learner with checkpoints."""

    def __init__(
        self,
        learner: IncrementalLearner,
        source_path: Path,
        *,
        checkpoint_path: Path,
        delay_ms: int = 100,
        reset: bool = False,
    ) -> None:
        self.learner = learner
        self.source_path = Path(source_path).resolve()
        self.checkpoint_path = Path(checkpoint_path)
        self.delay_seconds = max(0, int(delay_ms)) / 1000
        self.records = self._load_records()
        self.index = 0 if reset else self._load_index()

    def _load_records(self) -> list[Any]:
        with self.source_path.open("r", encoding="utf-8") as source:
            payload = json.load(source)
        if not isinstance(payload, list):
            raise ValueError("Eğitim kaynağı JSON listesi olmalı.")
        return payload

    def _load_index(self) -> int:
        try:
            payload = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, json.JSONDecodeError):
            return 0
        if payload.get("source") != str(self.source_path):
            return 0
        if int(payload.get("total", -1)) != len(self.records):
            return 0
        return max(0, min(int(payload.get("index", 0)), len(self.records)))

    def _save_checkpoint(self, index: int, completed: bool) -> None:
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "source": str(self.source_path),
            "total": len(self.records),
            "index": index,
            "completed": completed,
            "updated_at": time.time(),
        }
        temporary = self.checkpoint_path.with_suffix(self.checkpoint_path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary.replace(self.checkpoint_path)

    @staticmethod
    def _example_text(record: Any) -> tuple[str, str] | None:
        if isinstance(record, str):
            text = record.strip()
            return (text, text) if text else None
        if not isinstance(record, dict):
            return None
        message = str(record.get("text") or record.get("message") or "").strip()
        response = str(record.get("response") or message).strip()
        return (message, response) if message and response else None

    def run(
        self,
        *,
        max_examples: int | None = None,
        stop_event: Event | None = None,
    ) -> TrainingStats:
        processed = 0
        limit = max_examples if max_examples and max_examples > 0 else None
        while self.index < len(self.records):
            if limit is not None and processed >= limit:
                break
            if stop_event is not None and stop_event.is_set():
                break

            example = self._example_text(self.records[self.index])
            if example is not None:
                self.learner.observe(*example)
            self.index += 1
            processed += 1
            completed = self.index >= len(self.records)
            self._save_checkpoint(self.index, completed)
            if not completed and self.delay_seconds:
                time.sleep(self.delay_seconds)

        return TrainingStats(
            processed=processed,
            total=len(self.records),
            index=self.index,
            completed=self.index >= len(self.records),
        )

