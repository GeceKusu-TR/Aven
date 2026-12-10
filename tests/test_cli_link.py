import json

from aven.cli import AvenApp


def test_link_command_shows_identity_without_secret(tmp_path):
    app = AvenApp(
        memory_path=tmp_path / "memory.db",
        link_identity_path=tmp_path / "link.json",
    )

    response = app.handle("/link")

    assert "Aven" in response
    assert "Token" in response
    assert "gizli" in response.lower()
    token = json.loads((tmp_path / "link.json").read_text(encoding="utf-8"))["token"]
    assert token not in response
