"""Persistent local memory for Aven research answers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import re
import sqlite3
import time

from .sources import SourceDocument, normalize_text


class _ClosingConnection(sqlite3.Connection):
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


@dataclass(frozen=True)
class CachedAnswer:
    id: int
    question: str
    answer: str
    source_title: str
    source_url: str
    created_at: float


@dataclass(frozen=True)
class Note:
    id: int
    text: str
    created_at: float


@dataclass(frozen=True)
class ConversationTurn:
    id: int
    role: str
    text: str
    created_at: float


@dataclass(frozen=True)
class MemoryHit:
    kind: str
    record_id: int
    text: str
    created_at: float


@dataclass(frozen=True)
class Reminder:
    id: int
    text: str
    due_at: float
    created_at: float
    completed_at: float | None = None


def question_key(question: str) -> str:
    normalized = normalize_text(question)
    return re.sub(r"[^\wçğıöşü\s]", "", normalized).strip()


class MemoryStore:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fts_available = False
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, factory=_ClosingConnection)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS research_answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_key TEXT NOT NULL UNIQUE,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    source_title TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS conversation_turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    text TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS session_snapshot (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    topic TEXT,
                    sources_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    due_at REAL NOT NULL,
                    created_at REAL NOT NULL,
                    completed_at REAL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_index (
                    kind TEXT NOT NULL,
                    record_id INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    PRIMARY KEY (kind, record_id)
                )
                """
            )
            try:
                connection.execute(
                    """
                    CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
                        kind UNINDEXED,
                        record_id UNINDEXED,
                        text,
                        created_at UNINDEXED
                    )
                    """
                )
                self._fts_available = True
                connection.execute("DELETE FROM memory_fts")
                rows = connection.execute(
                    """
                    SELECT 'research' AS kind, id AS record_id, answer AS text, created_at
                    FROM research_answers
                    UNION ALL
                    SELECT 'note', id, text, created_at FROM notes
                    UNION ALL
                    SELECT 'conversation', id, text, created_at FROM conversation_turns
                    """
                ).fetchall()
                connection.executemany(
                    "INSERT INTO memory_fts(kind, record_id, text, created_at) VALUES (?, ?, ?, ?)",
                    [tuple(row) for row in rows],
                )
            except sqlite3.OperationalError:
                self._fts_available = False

    def _index(
        self,
        connection: sqlite3.Connection,
        kind: str,
        record_id: int,
        text: str,
        created_at: float,
    ) -> None:
        connection.execute(
            """
            INSERT INTO memory_index(kind, record_id, text, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(kind, record_id) DO UPDATE SET
                text = excluded.text,
                created_at = excluded.created_at
            """,
            (kind, record_id, text, created_at),
        )
        if self._fts_available:
            connection.execute(
                "DELETE FROM memory_fts WHERE kind = ? AND record_id = ?",
                (kind, record_id),
            )
            connection.execute(
                "INSERT INTO memory_fts(kind, record_id, text, created_at) VALUES (?, ?, ?, ?)",
                (kind, record_id, text, created_at),
            )

    def _remove_index(
        self,
        connection: sqlite3.Connection,
        kind: str,
        record_id: int,
    ) -> None:
        connection.execute(
            "DELETE FROM memory_index WHERE kind = ? AND record_id = ?",
            (kind, record_id),
        )
        if self._fts_available:
            connection.execute(
                "DELETE FROM memory_fts WHERE kind = ? AND record_id = ?",
                (kind, record_id),
            )

    def save_research(
        self, question: str, answer: str, source: SourceDocument
    ) -> int:
        key = question_key(question)
        now = time.time()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO research_answers (
                    question_key, question, answer, source_title, source_url,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(question_key) DO UPDATE SET
                    question = excluded.question,
                    answer = excluded.answer,
                    source_title = excluded.source_title,
                    source_url = excluded.source_url,
                    created_at = excluded.created_at,
                    updated_at = excluded.updated_at
                """,
                (
                    key,
                    question.strip(),
                    answer.strip(),
                    source.title,
                    source.url,
                    now,
                    now,
                ),
            )
            row = connection.execute(
                "SELECT id FROM research_answers WHERE question_key = ?",
                (key,),
            ).fetchone()
            self._index(connection, "research", int(row["id"]), answer.strip(), now)
        return int(row["id"])

    def find_cached(
        self, question: str, max_age_seconds: int
    ) -> CachedAnswer | None:
        if max_age_seconds < 0:
            return None

        key = question_key(question)
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT id, question, answer, source_title, source_url, created_at
                FROM research_answers
                WHERE question_key = ?
                """,
                (key,),
            ).fetchone()

        if row is None or time.time() - float(row["created_at"]) > max_age_seconds:
            return None
        return CachedAnswer(
            id=int(row["id"]),
            question=str(row["question"]),
            answer=str(row["answer"]),
            source_title=str(row["source_title"]),
            source_url=str(row["source_url"]),
            created_at=float(row["created_at"]),
        )

    def count(self) -> int:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM research_answers"
            ).fetchone()
        return int(row["total"])

    def search_memory(self, query: str, limit: int = 20) -> list[MemoryHit]:
        terms = re.findall(r"[0-9a-zçğıöşü]+", normalize_text(query))
        if not terms or limit <= 0:
            return []
        bounded_limit = min(limit, 100)
        with self._connect() as connection:
            if self._fts_available:
                match = " OR ".join(f'"{term}"' for term in terms)
                rows = connection.execute(
                    """
                    SELECT kind, record_id, text, created_at
                    FROM memory_fts
                    WHERE memory_fts MATCH ?
                    ORDER BY bm25(memory_fts), rowid DESC
                    LIMIT ?
                    """,
                    (match, bounded_limit),
                ).fetchall()
            else:
                pattern = f"%{terms[0]}%"
                rows = connection.execute(
                    """
                    SELECT kind, record_id, text, created_at
                    FROM memory_index
                    WHERE text LIKE ?
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (pattern, bounded_limit),
                ).fetchall()
        return [
            MemoryHit(
                kind=str(row["kind"]),
                record_id=int(row["record_id"]),
                text=str(row["text"]),
                created_at=float(row["created_at"]),
            )
            for row in rows
        ]

    def save_conversation_turn(self, role: str, text: str) -> int:
        """Persist one user or assistant message for future context."""

        clean_role = role.strip().casefold()
        clean_text = text.strip()
        if clean_role not in {"user", "assistant"}:
            raise ValueError("Konuşma rolü user veya assistant olmalı.")
        if not clean_text:
            return 0
        now = time.time()
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO conversation_turns (role, text, created_at)
                VALUES (?, ?, ?)
                """,
                (clean_role, clean_text[:8000], now),
            )
            self._index(connection, "conversation", int(cursor.lastrowid), clean_text[:8000], now)
        return int(cursor.lastrowid)

    def recent_conversation(self, limit: int = 12) -> list[ConversationTurn]:
        """Load recent conversation turns from oldest to newest."""

        if limit <= 0:
            return []
        bounded_limit = min(limit, 100)
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, role, text, created_at
                FROM conversation_turns
                ORDER BY id DESC
                LIMIT ?
                """,
                (bounded_limit,),
            ).fetchall()
        return [
            ConversationTurn(
                id=int(row["id"]),
                role=str(row["role"]),
                text=str(row["text"]),
                created_at=float(row["created_at"]),
            )
            for row in reversed(rows)
        ]

    def save_session_snapshot(
        self, topic: str | None, sources: list[SourceDocument]
    ) -> None:
        """Persist the small shared context used by terminal and localhost."""

        payload = [
            {
                "title": source.title[:500],
                "url": source.url[:2000],
                "text": source.text[:8000],
                "source": source.source[:120],
                "fetched_at": float(source.fetched_at),
            }
            for source in sources[:20]
        ]
        clean_topic = topic.strip()[:500] if topic and topic.strip() else None
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO session_snapshot (id, topic, sources_json, updated_at)
                VALUES (1, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    topic = excluded.topic,
                    sources_json = excluded.sources_json,
                    updated_at = excluded.updated_at
                """,
                (clean_topic, json.dumps(payload, ensure_ascii=False), time.time()),
            )

    def load_session_snapshot(self) -> tuple[str | None, list[SourceDocument]]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT topic, sources_json FROM session_snapshot WHERE id = 1"
            ).fetchone()
        if row is None:
            return None, []
        try:
            raw_sources = json.loads(str(row["sources_json"]))
        except json.JSONDecodeError:
            return str(row["topic"]) if row["topic"] is not None else None, []
        if not isinstance(raw_sources, list):
            return str(row["topic"]) if row["topic"] is not None else None, []
        sources: list[SourceDocument] = []
        for item in raw_sources:
            if not isinstance(item, dict):
                continue
            try:
                sources.append(
                    SourceDocument(
                        title=str(item["title"]),
                        url=str(item["url"]),
                        text=str(item["text"]),
                        source=str(item.get("source", "Wikipedia")),
                        fetched_at=float(item.get("fetched_at", time.time())),
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue
        topic = str(row["topic"]) if row["topic"] is not None else None
        return topic, sources

    def clear_session_snapshot(self) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM session_snapshot WHERE id = 1")

    def conversation_count(self) -> int:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM conversation_turns"
            ).fetchone()
        return int(row["total"])

    def clear_conversation(self) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM conversation_turns")
            connection.execute("DELETE FROM memory_index WHERE kind = 'conversation'")
            if self._fts_available:
                connection.execute("DELETE FROM memory_fts WHERE kind = 'conversation'")

    def forget(self, question: str) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id FROM research_answers WHERE question_key = ?",
                (question_key(question),),
            ).fetchone()
            cursor = connection.execute(
                "DELETE FROM research_answers WHERE question_key = ?",
                (question_key(question),),
            )
            if row is not None:
                self._remove_index(connection, "research", int(row["id"]))
        return cursor.rowcount > 0

    def save_note(self, text: str) -> int:
        clean_text = text.strip()
        if not clean_text:
            raise ValueError("Not boş olamaz.")
        now = time.time()
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO notes (text, created_at) VALUES (?, ?)",
                (clean_text[:2000], now),
            )
            self._index(connection, "note", int(cursor.lastrowid), clean_text[:2000], now)
        return int(cursor.lastrowid)

    def list_notes(self, limit: int = 20) -> list[Note]:
        if limit <= 0:
            return []
        bounded_limit = min(limit, 100)
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, text, created_at
                FROM notes
                ORDER BY id DESC
                LIMIT ?
                """,
                (bounded_limit,),
            ).fetchall()
        return [
            Note(
                id=int(row["id"]),
                text=str(row["text"]),
                created_at=float(row["created_at"]),
            )
            for row in rows
        ]

    def delete_note(self, note_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM notes WHERE id = ?",
                (note_id,),
            )
            if cursor.rowcount > 0:
                self._remove_index(connection, "note", note_id)
        return cursor.rowcount > 0

    def save_reminder(self, text: str, due_at: float | datetime) -> int:
        clean_text = text.strip()
        if not clean_text:
            raise ValueError("Hatırlatıcı boş olamaz.")
        timestamp = due_at.timestamp() if isinstance(due_at, datetime) else float(due_at)
        now = time.time()
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO reminders(text, due_at, created_at)
                VALUES (?, ?, ?)
                """,
                (clean_text[:500], timestamp, now),
            )
        return int(cursor.lastrowid)

    def list_reminders(self, include_completed: bool = False, limit: int = 50) -> list[Reminder]:
        if limit <= 0:
            return []
        where = "" if include_completed else "WHERE completed_at IS NULL"
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT id, text, due_at, created_at, completed_at
                FROM reminders {where}
                ORDER BY due_at ASC, id ASC
                LIMIT ?
                """,
                (min(limit, 100),),
            ).fetchall()
        return [
            Reminder(
                id=int(row["id"]),
                text=str(row["text"]),
                due_at=float(row["due_at"]),
                created_at=float(row["created_at"]),
                completed_at=(
                    float(row["completed_at"])
                    if row["completed_at"] is not None
                    else None
                ),
            )
            for row in rows
        ]

    def due_reminders(self, now: float | None = None) -> list[Reminder]:
        current = time.time() if now is None else float(now)
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, text, due_at, created_at, completed_at
                FROM reminders
                WHERE completed_at IS NULL AND due_at <= ?
                ORDER BY due_at ASC, id ASC
                """,
                (current,),
            ).fetchall()
        return [
            Reminder(
                id=int(row["id"]),
                text=str(row["text"]),
                due_at=float(row["due_at"]),
                created_at=float(row["created_at"]),
                completed_at=None,
            )
            for row in rows
        ]

    def complete_reminder(self, reminder_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE reminders SET completed_at = ?
                WHERE id = ? AND completed_at IS NULL
                """,
                (time.time(), reminder_id),
            )
        return cursor.rowcount > 0
