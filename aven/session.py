"""Bounded in-memory session state for the terminal assistant."""

from __future__ import annotations

from dataclasses import dataclass, field
from time import time

from .sources import SourceDocument


@dataclass(frozen=True)
class Turn:
    role: str
    text: str
    created_at: float = field(default_factory=time)


class SessionState:
    def __init__(self, max_turns: int = 12) -> None:
        self.max_turns = max(1, max_turns)
        self._turns: list[Turn] = []
        self.last_topic: str | None = None
        self.last_sources: list[SourceDocument] = []

    def add_turn(self, role: str, text: str) -> None:
        self._turns.append(Turn(role=role, text=text))
        self._turns = self._turns[-self.max_turns :]

    def recent_turns(self, limit: int | None = None) -> list[Turn]:
        if limit is None:
            return list(self._turns)
        return self._turns[-max(0, limit) :]

    def replace_turns(self, turns: list[Turn]) -> None:
        """Replace local turns with the latest snapshot from shared storage."""

        self._turns = list(turns)[-self.max_turns :]

    def last_user_message(self) -> str | None:
        for turn in reversed(self._turns):
            if turn.role == "user":
                return turn.text
        return None

    def set_research_context(
        self, topic: str, sources: list[SourceDocument]
    ) -> None:
        self.last_topic = topic
        self.last_sources = list(sources)

    def clear(self) -> None:
        self._turns.clear()
        self.last_topic = None
        self.last_sources = []

    def to_markdown(self) -> str:
        sections = ["# Aven Sohbeti"]
        for turn in self._turns:
            heading = "Kullanıcı" if turn.role == "user" else "Aven"
            sections.append(f"## {heading}\n\n{turn.text.strip()}")
        return "\n\n".join(sections) + "\n"
