import json

import pytest

from scripts.prepare_avenius_data import convert


def test_convert_builds_triplets_from_local_qa_and_preserves_existing_file(tmp_path):
    source = tmp_path / "corpus.json"
    output = tmp_path / "data.json"
    source.write_text(json.dumps([
        {"text": "Başkent?", "response": "Ankara.", "intent": "facts"},
        {"text": "Nasılsın?", "response": "İyiyim.", "intent": "greeting"},
        {"text": "Saat?", "response": "Cihaz saatini kontrol et.", "intent": "device"},
    ], ensure_ascii=False), encoding="utf-8")
    assert convert(source, output) == 3
    rows = json.loads(output.read_text(encoding="utf-8"))
    assert all(row["query"] and row["positive"] and row["negative"] for row in rows)
    original = output.read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        convert(source, output)
    assert output.read_text(encoding="utf-8") == original
