import json

from scripts.train_avenius import load_training_rows


def test_training_rows_get_single_e5_prefixes(tmp_path):
    path = tmp_path / "data.json"
    path.write_text(json.dumps([
        {"query": "query: Ankara nerede?", "positive": "Türkiye'de.",
         "negative": "passage: İstanbul."},
        {"query": "Türkiye'nin başkenti", "positive": "passage: Ankara."},
    ], ensure_ascii=False), encoding="utf-8")
    assert load_training_rows(path) == [
        {"query": "query: Ankara nerede?", "positive": "passage: Türkiye'de.",
         "negative": "passage: İstanbul."},
        {"query": "query: Türkiye'nin başkenti", "positive": "passage: Ankara.",
         "negative": ""},
    ]
