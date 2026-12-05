from datetime import datetime

from aven.reminders import parse_reminder


def test_relative_turkish_reminder_is_parsed():
    spec = parse_reminder(
        "10 dakika sonra telefonu kontrol et",
        now=datetime(2026, 12, 5, 10, 0),
    )

    assert spec is not None
    assert spec.text == "telefonu kontrol et"
    assert spec.due_at == datetime(2026, 12, 5, 10, 10)


def test_tomorrow_time_reminder_is_parsed():
    spec = parse_reminder(
        "yarın 09:30 toplantı",
        now=datetime(2026, 12, 5, 10, 0),
    )

    assert spec is not None
    assert spec.text == "toplantı"
    assert spec.due_at == datetime(2026, 12, 6, 9, 30)


def test_invalid_reminder_is_rejected():
    assert parse_reminder("toplantı", now=datetime(2026, 12, 5, 10, 0)) is None
