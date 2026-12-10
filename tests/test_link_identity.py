import json

from aven.link_identity import load_or_create


def test_link_identity_is_persistent_and_uses_aven_name(tmp_path):
    path = tmp_path / "link.json"

    first = load_or_create(path, name="Telefon")
    second = load_or_create(path, name="Başka isim")

    assert first.device_id == second.device_id
    assert first.token == second.token
    assert first.name == "Aven Telefon"
    stored = json.loads(path.read_text(encoding="utf-8"))
    assert stored["name"] == "Aven Telefon"


def test_link_identity_never_prints_a_secret_by_default(tmp_path):
    identity = load_or_create(tmp_path / "link.json", name="Aven PC")

    assert identity.token
    assert identity.token not in identity.safe_summary()
    assert "Token" in identity.safe_summary()
