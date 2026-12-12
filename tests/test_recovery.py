import json
from pathlib import Path
import zipfile

import pytest

from aven.recovery import RecoveryError, _read_bundle, create_bundle, install_bundle


def make_core(root: Path, version: str = "old") -> None:
    (root / "aven").mkdir(parents=True)
    (root / "data").mkdir()
    (root / "web").mkdir()
    (root / "aven" / "__init__.py").write_text(
        f'__version__ = "{version}"\n', encoding="utf-8"
    )
    (root / "aven" / "old.py").write_text("old = True\n", encoding="utf-8")
    (root / "data" / "profile.json").write_text("{}\n", encoding="utf-8")
    (root / "pyproject.toml").write_text("[project]\nname = 'aven'\n", encoding="utf-8")


def test_recovery_bundle_validates_hashes_and_installs_with_backup(tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    make_core(source, "7.0.0")
    make_core(target, "6.0.0")
    bundle = tmp_path / "aven.avn"

    create_bundle(source, bundle, version="7.0.0")
    manifest, payload = _read_bundle(bundle)
    message = install_bundle(
        bundle,
        target_root=target,
        backup_dir=tmp_path / "backups",
    )

    assert manifest["version"] == "7.0.0"
    assert "aven/__init__.py" in payload
    assert (target / "aven" / "old.py").read_text(encoding="utf-8") == "old = True\n"
    assert '__version__ = "7.0.0"' in (target / "aven" / "__init__.py").read_text(
        encoding="utf-8"
    )
    assert "Önceki Core yedeği" in message


def test_recovery_rejects_manifest_path_traversal(tmp_path):
    bundle = tmp_path / "bad.avn"
    manifest = {
        "schema": 1,
        "kind": "aven-core-recovery",
        "product": "Aven",
        "version": "7.0.0",
        "files": [{"path": "../escape.py", "size": 0, "sha256": "0" * 64}],
    }
    with zipfile.ZipFile(bundle, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("payload/../escape.py", b"")

    with pytest.raises(RecoveryError):
        _read_bundle(bundle)


def test_recovery_source_does_not_allow_arbitrary_remote_urls(tmp_path):
    with pytest.raises(RecoveryError):
        install_bundle("https://example.com/aven.avn", target_root=tmp_path)
