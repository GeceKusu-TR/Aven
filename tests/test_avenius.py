import json

import numpy as np
import pytest

from aven.avenius import (
    AveniusEngine,
    EMBEDDING_DIMENSION,
    FALLBACK_ANSWER,
    mean_pool_and_normalize,
    with_e5_prefix,
)


def test_e5_prefix_is_added_once_and_validated():
    assert with_e5_prefix("Ankara", "query") == "query: Ankara"
    assert with_e5_prefix("query: Ankara", "query") == "query: Ankara"
    assert with_e5_prefix("passage: Ankara", "passage") == "passage: Ankara"
    with pytest.raises(ValueError):
        with_e5_prefix("", "query")


def test_mean_pooling_uses_attention_mask_and_normalizes():
    hidden = np.zeros((1, 3, EMBEDDING_DIMENSION), dtype=np.float32)
    hidden[0, 0, 0] = 3
    hidden[0, 1, 1] = 4
    hidden[0, 2, :] = 100
    mask = np.array([[1, 1, 0]], dtype=np.int64)
    result = mean_pool_and_normalize(hidden, mask)
    expected = np.zeros((1, EMBEDDING_DIMENSION), dtype=np.float32)
    expected[0, 0:2] = np.array([3, 4], dtype=np.float32) / 5
    np.testing.assert_allclose(result, expected, atol=1e-6)


def test_sync_is_incremental_and_search_abstains(tmp_path):
    source = tmp_path / "knowledge_base.json"
    source.write_text(json.dumps([
        {"id": "capital", "text": "Türkiye'nin başkenti Ankara'dır.",
         "answer": "Ankara."},
        {"id": "color", "text": "Gökyüzü açık havada mavidir.",
         "answer": "Mavi."},
    ], ensure_ascii=False), encoding="utf-8")
    calls = []

    def encoder(text):
        calls.append(text)
        vector = np.zeros(EMBEDDING_DIMENSION, dtype=np.float32)
        if "başkent" in text or text.startswith("query:") and "capital" in text:
            vector[0] = 1
        elif "Gökyüzü" in text:
            vector[1] = 1
        else:
            vector[2] = 1
        return vector

    engine = AveniusEngine(tmp_path, source, tmp_path / "vectors.db", encoder=encoder)
    assert len(calls) == 2
    assert engine.sync() == {"inserted": 0, "changed": 0,
                             "answer_updated": 0, "removed": 0}
    assert len(calls) == 2
    result = engine.search("capital")
    assert result.answer == "Ankara."
    assert result.score == pytest.approx(1.0)
    assert result.record_id == "capital"
    assert engine.search("unrelated query").answer == FALLBACK_ANSWER


def test_sync_reembeds_text_updates_answer_and_deletes_missing_ids(tmp_path):
    source = tmp_path / "knowledge_base.json"
    source.write_text(json.dumps([
        {"id": "one", "text": "ilk metin", "answer": "ilk yanıt"},
        {"id": "two", "text": "silinecek", "answer": "eski"},
    ], ensure_ascii=False), encoding="utf-8")
    calls = []

    def encoder(text):
        calls.append(text)
        return np.ones(EMBEDDING_DIMENSION, dtype=np.float32)

    db_path = tmp_path / "vectors.db"
    engine = AveniusEngine(tmp_path, source, db_path, encoder=encoder)
    source.write_text(json.dumps([
        {"id": "one", "text": "değişen metin", "answer": "yeni yanıt"},
        {"id": "two", "text": "silinecek", "answer": "yanıt güncellendi"},
    ], ensure_ascii=False), encoding="utf-8")
    stats = engine.sync()
    assert stats == {"inserted": 0, "changed": 1,
                     "answer_updated": 1, "removed": 0}
    assert len(calls) == 3

    source.write_text(json.dumps([
        {"id": "one", "text": "değişen metin", "answer": "yeni yanıt"}
    ], ensure_ascii=False), encoding="utf-8")
    assert engine.sync()["removed"] == 1
    with engine._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM avenius_vectors").fetchone()[0] == 1


def test_invalid_dimension_rolls_back_sync(tmp_path):
    source = tmp_path / "knowledge_base.json"
    source.write_text("[]", encoding="utf-8")
    engine = AveniusEngine(tmp_path, source, tmp_path / "vectors.db",
                           encoder=lambda _text: np.ones(8, dtype=np.float32))
    source.write_text(json.dumps([
        {"id": "bad", "text": "metin", "answer": "yanıt"}
    ]), encoding="utf-8")
    with pytest.raises(ValueError, match="384"):
        engine.sync()
    with engine._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM avenius_vectors").fetchone()[0] == 0
