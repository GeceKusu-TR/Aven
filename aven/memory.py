"""Persistent local memory for Aven research answers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import time

from .sources import SourceDocument, normalize_text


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


def question_key(question: str) -> str:
    normalized = normalize_text(question)
    return re.sub(r"[^\wçğıöşü\s]", "", normalized).strip()


class MemoryStore:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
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

    def conversation_count(self) -> int:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM conversation_turns"
            ).fetchone()
        return int(row["total"])

    def clear_conversation(self) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM conversation_turns")

    def forget(self, question: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM research_answers WHERE question_key = ?",
                (question_key(question),),
            )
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
        return cursor.rowcount > 0
