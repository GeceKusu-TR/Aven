"""Thread-safe in-memory activity events for the local web console."""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
import threading
import time


@dataclass(frozen=True)
class ActivityEvent:
    id: int
    created_at: float
    method: str
    path: str
    status: int
    duration_ms: float
    detail: str

    def as_dict(self) -> dict[str, int | float | str]:
        return asdict(self)


class ActivityLog:
    def __init__(self, max_events: int = 200) -> None:
        self.max_events = max(1, int(max_events))
        self._events: deque[ActivityEvent] = deque(maxlen=self.max_events)
        self._next_id = 1
        self._lock = threading.Lock()

    def record(
        self,
        *,
        method: str,
        path: str,
        status: int,
        duration_ms: float,
        detail: str = "",
    ) -> ActivityEvent:
        with self._lock:
            event = ActivityEvent(
                id=self._next_id,
                created_at=time.time(),
                method=method.upper(),
                path=path,
                status=int(status),
                duration_ms=round(max(0.0, duration_ms), 1),
                detail=detail[:160],
            )
            self._next_id += 1
            self._events.append(event)
            return event

    def recent(self, limit: int = 40) -> list[ActivityEvent]:
        bounded = max(1, min(int(limit), self.max_events))
        with self._lock:
            return list(self._events)[-bounded:]
