"""Deterministic Turkish reminder parsing for the terminal assistant."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import re


@dataclass(frozen=True)
class ReminderSpec:
    text: str
    due_at: datetime


def parse_reminder(text: str, *, now: datetime | None = None) -> ReminderSpec | None:
    clean = " ".join((text or "").split()).strip()
    current = now or datetime.now()

    relative = re.match(
        r"^(\d+)\s+(dakika|saat|gün|gun)\s+sonra\s+(.+)$",
        clean,
        flags=re.IGNORECASE,
    )
    if relative:
        amount = int(relative.group(1))
        unit = relative.group(2).casefold()
        message = relative.group(3).strip()
        if amount <= 0 or not message:
            return None
        delta = {
            "dakika": timedelta(minutes=amount),
            "saat": timedelta(hours=amount),
            "gün": timedelta(days=amount),
            "gun": timedelta(days=amount),
        }[unit]
        return ReminderSpec(message, current + delta)

    tomorrow = re.match(
        r"^(yarın|yarin|bugün|bugun)\s+(\d{1,2}):(\d{2})\s+(.+)$",
        clean,
        flags=re.IGNORECASE,
    )
    if tomorrow:
        day_name = tomorrow.group(1).casefold()
        hour = int(tomorrow.group(2))
        minute = int(tomorrow.group(3))
        message = tomorrow.group(4).strip()
        if hour > 23 or minute > 59 or not message:
            return None
        due = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if day_name in {"yarın", "yarin"} or due <= current:
            due += timedelta(days=1)
        return ReminderSpec(message, due)

    return None
