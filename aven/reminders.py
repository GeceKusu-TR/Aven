"""Deterministic Turkish reminder parsing for the terminal assistant."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .sources import normalize_text


@dataclass(frozen=True)
class ReminderSpec:
    text: str
    due_at: datetime


def parse_reminder(text: str, *, now: datetime | None = None) -> ReminderSpec | None:
    clean = " ".join((text or "").split()).strip()
    if not clean or len(clean) > 2048:
        return None
    current = now or datetime.now()
    parts = clean.split()

    if len(parts) >= 4 and parts[0].isascii() and parts[0].isdigit():
        unit = normalize_text(parts[1])
        if unit in {"dakika", "saat", "gün", "gun"} and normalize_text(parts[2]) == "sonra":
            if len(parts[0]) > 7:
                return None
            amount = int(parts[0])
            message = " ".join(parts[3:])
            if amount <= 0 or amount > 1_000_000 or not message:
                return None
            delta = {
                "dakika": timedelta(minutes=amount),
                "saat": timedelta(hours=amount),
                "gün": timedelta(days=amount),
                "gun": timedelta(days=amount),
            }[unit]
            try:
                return ReminderSpec(message, current + delta)
            except OverflowError:
                return None

    if len(parts) >= 3:
        day_name = normalize_text(parts[0])
        time_text = parts[1]
        if (
            day_name in {"yarın", "yarin", "bugün", "bugun"}
            and len(time_text) == 5
            and time_text[2] == ":"
            and time_text[:2].isascii()
            and time_text[:2].isdigit()
            and time_text[3:].isascii()
            and time_text[3:].isdigit()
        ):
            hour = int(time_text[:2])
            minute = int(time_text[3:])
            message = " ".join(parts[2:])
            if hour > 23 or minute > 59 or not message:
                return None
            due = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if day_name in {"yarın", "yarin"} or due <= current:
                due += timedelta(days=1)
            return ReminderSpec(message, due)

    return None
