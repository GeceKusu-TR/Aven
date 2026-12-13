import sqlite3

import pytest

from aven.memory import MemoryStore
from aven.sources import SourceDocument


def make_source() -> SourceDocument:
    return SourceDocument(
        title="Türkiye",
        url="https://tr.wikipedia.org/wiki/T%C3%BCrkiye",
        text="Türkiye hakkında kısa bilgi.",
    )


def test_memory_creates_schema_and_round_trips_unicode(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    row_id = store.save_research(
        "Türkiye'nin başkenti nedir?",
        "Türkiye'nin başkenti Ankara'dır.",
        make_source(),
    )
    cached = store.find_cached(" TÜRKİYE'NİN BAŞKENTİ NEDİR? ", 3600)

    assert row_id > 0
    assert cached is not None
    assert cached.answer == "Türkiye'nin başkenti Ankara'dır."
    assert cached.source_title == "Türkiye"


def test_expired_cache_is_not_returned(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    store.save_research("Konu nedir?", "Eski cevap.", make_source())

    assert store.find_cached("Konu nedir?", -1) is None


def test_repeated_question_updates_existing_record(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    first = store.save_research("Aynı soru?", "İlk cevap.", make_source())
    second = store.save_research("aynı soru", "Güncel cevap.", make_source())

    cached = store.find_cached("Aynı soru?", 3600)

    assert first == second
    assert cached is not None
    assert cached.answer == "Güncel cevap."


def test_memory_can_count_and_forget_a_question(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    store.save_research("Silinecek konu?", "Cevap.", make_source())

    assert store.count() == 1
    assert store.forget("silinecek konu?") is True
    assert store.count() == 0
    assert store.forget("silinecek konu?") is False


def test_memory_store_closes_sqlite_connections(tmp_path, monkeypatch):
    store = MemoryStore(tmp_path / "memory.db")
    opened = []
    original_connect = sqlite3.connect

    def track_connect(*args, **kwargs):
        connection = original_connect(*args, **kwargs)
        opened.append(connection)
        return connection

    monkeypatch.setattr(sqlite3, "connect", track_connect)

    assert store.count() == 0
    assert len(opened) == 1
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        opened[0].execute("SELECT 1")


def test_different_questions_keep_distinct_memory_keys(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    store.save_research("Ankara nedir?", "Ankara cevabı.", make_source())
    store.save_research("Konya nedir?", "Konya cevabı.", make_source())

    assert store.count() == 2
    assert store.find_cached("Ankara nedir?", 3600).answer == "Ankara cevabı."
    assert store.find_cached("Konya nedir?", 3600).answer == "Konya cevabı."


def test_notes_persist_and_list_newest_first(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    first_id = store.save_note("İlk not")
    second_id = store.save_note("İkinci not")
    notes = store.list_notes()

    assert first_id > 0
    assert second_id > first_id
    assert [note.text for note in notes[:2]] == ["İkinci not", "İlk not"]


def test_note_delete_is_limited_to_requested_id(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    note_id = store.save_note("Silinecek not")

    assert store.delete_note(note_id) is True
    assert store.list_notes() == []
    assert store.delete_note(note_id) is False


def test_conversation_turns_persist_in_order_and_can_be_reloaded(tmp_path):
    path = tmp_path / "memory.db"
    store = MemoryStore(path)
    store.save_conversation_turn("user", "Ben Ankara'da yaşıyorum.")
    store.save_conversation_turn("assistant", "Anladım, Ankara'yı hatırlayacağım.")

    reopened = MemoryStore(path)
    turns = reopened.recent_conversation(limit=10)

    assert [(turn.role, turn.text) for turn in turns] == [
        ("user", "Ben Ankara'da yaşıyorum."),
        ("assistant", "Anladım, Ankara'yı hatırlayacağım."),
    ]


def test_conversation_memory_ignores_empty_turns(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")

    store.save_conversation_turn("user", "   ")

    assert store.recent_conversation() == []


def test_shared_session_snapshot_persists_topic_and_sources(tmp_path):
    path = tmp_path / "memory.db"
    store = MemoryStore(path)
    source = make_source()

    store.save_session_snapshot("Türkiye", [source])

    reopened = MemoryStore(path)
    topic, sources = reopened.load_session_snapshot()

    assert topic == "Türkiye"
    assert sources == [source]
    reopened.clear_session_snapshot()
    assert reopened.load_session_snapshot() == (None, [])


def test_memory_search_finds_research_and_notes(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    store.save_research("DNS nedir?", "DNS alan adını çözer.", make_source())
    store.save_note("NetOps için DNS ve port kontrolü yapılacak.")

    hits = store.search_memory("DNS", limit=10)

    assert len(hits) >= 2
    assert any("DNS" in hit.text for hit in hits)


def test_reminders_persist_due_and_complete(tmp_path):
    store = MemoryStore(tmp_path / "memory.db")
    reminder_id = store.save_reminder("Telefonu kontrol et", due_at=100.0)

    due = store.due_reminders(now=101.0)
    assert due[0].id == reminder_id
    assert due[0].text == "Telefonu kontrol et"

    assert store.complete_reminder(reminder_id) is True
    assert store.due_reminders(now=101.0) == []
