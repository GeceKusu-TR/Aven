"""Small, persistent, CPU-friendly learning profile for local replies."""

from __future__ import annotations

from collections import Counter, deque
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import threading
from time import monotonic, time

from .sources import normalize_text


@dataclass(frozen=True)
class LearningSnapshot:
    examples: int
    learned_tokens: int
    learned_bigrams: int
    pending: int
    reply_examples: int = 0


class IncrementalLearner:
    """Learn one bounded response example at a time without a model download."""

    def __init__(
        self,
        path: Path,
        *,
        step_budget_ms: float = 4.0,
        max_queue: int = 256,
        max_examples: int | None = None,
    ) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.step_budget_ms = max(1.0, float(step_budget_ms))
        self.max_queue = max(1, int(max_queue))
        self._max_examples = (
            None if max_examples is None else max(1, int(max_examples))
        )
        self._pending: deque[tuple[str, str, str]] = deque()
        self._token_counts: Counter[str] = Counter()
        self._bigram_counts: Counter[tuple[str, str]] = Counter()
        self._examples_by_message: list[tuple[str, str]] = []
        self._manual_responses: list[tuple[str, str]] = []
        self._examples = 0
        self._lock = threading.RLock()
        self._initialize()

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return re.findall(r"[0-9a-zçğıöşü]+", normalize_text(text))

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=2.0)

    @contextmanager
    def _connection(self):
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS aven_learning_examples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message TEXT NOT NULL,
                    response TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    source TEXT NOT NULL DEFAULT 'conversation'
                )
                """
            )
            columns = {
                str(row[1])
                for row in connection.execute(
                    "PRAGMA table_info(aven_learning_examples)"
                )
            }
            if "source" not in columns:
                connection.execute(
                    """
                    ALTER TABLE aven_learning_examples
                    ADD COLUMN source TEXT NOT NULL DEFAULT 'conversation'
                    """
                )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS aven_learning_tokens (
                    token TEXT PRIMARY KEY,
                    count INTEGER NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS aven_learning_bigrams (
                    first_token TEXT NOT NULL,
                    second_token TEXT NOT NULL,
                    count INTEGER NOT NULL,
                    PRIMARY KEY (first_token, second_token)
                )
                """
            )
            for token, count in connection.execute(
                "SELECT token, count FROM aven_learning_tokens"
            ):
                self._token_counts[str(token)] = int(count)
            for first, second, count in connection.execute(
                "SELECT first_token, second_token, count FROM aven_learning_bigrams"
            ):
                self._bigram_counts[(str(first), str(second))] = int(count)
            row = connection.execute(
                "SELECT COUNT(*) FROM aven_learning_examples"
            ).fetchone()
            self._examples = int(row[0]) if row else 0
            self._examples_by_message = [
                (str(message), str(response))
                for message, response in connection.execute(
                    """
                    SELECT message, response
                    FROM aven_learning_examples
                    WHERE source IN ('training', 'manual')
                    ORDER BY id
                    """
                )
                if normalize_text(str(message)) != normalize_text(str(response))
            ]
            self._manual_responses = [
                (str(message), str(response))
                for message, response in connection.execute(
                    """
                    SELECT message, response
                    FROM aven_learning_examples
                    WHERE source = 'manual'
                    ORDER BY id
                    """
                )
                if normalize_text(str(message)) != normalize_text(str(response))
            ]

    def enqueue(
        self,
        message: str,
        response: str,
        *,
        source: str = "conversation",
    ) -> None:
        clean_message = str(message).strip()
        clean_response = str(response).strip()
        clean_source = str(source).strip().casefold()
        if clean_source not in {"conversation", "training", "manual"}:
            clean_source = "conversation"
        if not clean_message or not clean_response:
            return
        with self._lock:
            if len(self._pending) >= self.max_queue:
                self._pending.popleft()
            self._pending.append(
                (clean_message[:4000], clean_response[:8000], clean_source)
            )

    def step(self) -> bool:
        """Process at most one example, bounded by a small local time budget."""
        with self._lock:
            if not self._pending:
                return False
            message, response, source = self._pending.popleft()
            if self._max_examples is not None and self._examples >= self._max_examples:
                return False

            deadline = monotonic() + self.step_budget_ms / 1000
            response_tokens = self._tokens(response)
            if len(response_tokens) > 96:
                response_tokens = response_tokens[:96]
            if monotonic() >= deadline and len(response_tokens) > 8:
                response_tokens = response_tokens[:8]

            token_counts = Counter(response_tokens)
            bigram_counts = Counter(zip(response_tokens, response_tokens[1:]))
            with self._connection() as connection:
                connection.execute(
                    """
                    INSERT INTO aven_learning_examples(
                        message, response, created_at, source
                    ) VALUES (?, ?, ?, ?)
                    """,
                    (message, response, time(), source),
                )
                connection.executemany(
                    """
                    INSERT INTO aven_learning_tokens(token, count) VALUES (?, ?)
                    ON CONFLICT(token) DO UPDATE SET count = count + excluded.count
                    """,
                    token_counts.items(),
                )
                connection.executemany(
                    """
                    INSERT INTO aven_learning_bigrams(first_token, second_token, count)
                    VALUES (?, ?, ?)
                    ON CONFLICT(first_token, second_token)
                    DO UPDATE SET count = count + excluded.count
                    """,
                    ((first, second, count) for (first, second), count in bigram_counts.items()),
                )

            self._examples += 1
            self._token_counts.update(token_counts)
            self._bigram_counts.update(bigram_counts)
            if source in {"training", "manual"} and normalize_text(message) != normalize_text(response):
                self._examples_by_message.append((message, response))
            if source == "manual" and normalize_text(message) != normalize_text(response):
                self._manual_responses.append((message, response))
            return True

    def set_max_examples(self, value: int | None) -> None:
        """Set the local learned-example cap without deleting existing data."""

        with self._lock:
            self._max_examples = None if value is None else max(1, int(value))

    def max_examples(self) -> int | None:
        with self._lock:
            return self._max_examples

    def observe(self, message: str, response: str) -> None:
        self.enqueue(message, response)
        self.step()

    def teach(self, message: str, response: str) -> None:
        """Store an explicit corpus pair that may be used as a reply."""
        self.enqueue(message, response, source="manual")
        self.step()

    def pending_count(self) -> int:
        with self._lock:
            return len(self._pending)

    def score(self, text: str) -> float:
        """Return a small learned-style bonus for candidate ranking."""
        with self._lock:
            tokens = set(self._tokens(text))
            if not tokens:
                return 0.0
            token_bonus = sum(min(self._token_counts.get(token, 0), 4) for token in tokens)
            bigram_bonus = sum(
                min(self._bigram_counts.get(pair, 0), 2)
                for pair in zip(self._tokens(text), self._tokens(text)[1:])
            )
            return min(12.0, token_bonus * 0.15 + bigram_bonus * 0.05)

    def response_for(self, message: str, *, threshold: float = 0.78) -> str | None:
        """Return a learned response when the input words match closely enough."""
        query = normalize_text(message).rstrip("?!.,:;")
        query_tokens = set(self._tokens(query))
        if not query_tokens:
            return None

        best: tuple[float, int, str] | None = None
        with self._lock:
            for index, (learned_message, response) in enumerate(self._examples_by_message):
                learned = normalize_text(learned_message).rstrip("?!.,:;")
                if learned == query:
                    return response
                learned_tokens = set(self._tokens(learned))
                overlap = query_tokens & learned_tokens
                if not overlap:
                    continue
                coverage = len(overlap) / len(query_tokens)
                precision = len(overlap) / len(learned_tokens)
                score = (
                    2 * coverage * precision / (coverage + precision)
                    if coverage and precision
                    else 0.0
                )
                if coverage < 0.75 or score < threshold:
                    continue
                candidate = (score, index, response)
                if best is None or candidate[:2] > best[:2]:
                    best = candidate
        return best[2] if best else None

    def manual_response_for(self, message: str) -> str | None:
        """Return only an exact reply explicitly taught by this user."""
        query = normalize_text(message).rstrip("?!.,:;")
        if not query:
            return None
        with self._lock:
            for learned_message, response in reversed(self._manual_responses):
                learned = normalize_text(learned_message).rstrip("?!.,:;")
                if learned == query:
                    return response
        return None

    def snapshot(self) -> LearningSnapshot:
        with self._lock:
            return LearningSnapshot(
                examples=self._examples,
                learned_tokens=len(self._token_counts),
                learned_bigrams=len(self._bigram_counts),
                pending=len(self._pending),
                reply_examples=len(self._examples_by_message),
            )

