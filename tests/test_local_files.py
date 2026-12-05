from aven.local_files import LocalFileIndex


def test_local_file_index_reads_only_supported_files(tmp_path):
    (tmp_path / "notes.md").write_text("DNS kontrolü NetOps planında.", encoding="utf-8")
    (tmp_path / "image.bin").write_bytes("DNS kontrolü".encode("utf-8"))
    index = LocalFileIndex()

    count = index.index(tmp_path)
    hits = index.search("DNS")

    assert count == 1
    assert len(hits) == 1
    assert hits[0].path.name == "notes.md"
    assert "NetOps" in hits[0].excerpt


def test_local_file_index_rejects_path_outside_selected_root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("gizli", encoding="utf-8")
    index = LocalFileIndex()
    index.index(root)

    try:
        index.read(outside)
    except ValueError as exc:
        assert "kök" in str(exc).lower()
    else:
        raise AssertionError("kök dışındaki dosya okunmamalı")


def test_local_file_index_limits_large_files(tmp_path):
    large = tmp_path / "large.txt"
    large.write_text("x" * 101, encoding="utf-8")
    index = LocalFileIndex(max_bytes=100)

    assert index.index(tmp_path) == 0
