import json
from pathlib import Path
import zipfile
from urllib.request import Request

import pytest

from aven.recovery import (
    RecoveryError,
    _AllowlistedRedirectHandler,
    _allowed_remote_url,
    _obtain_bundle,
    _read_bundle,
    create_bundle,
    install_bundle,
)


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


def test_recovery_rejects_noncanonical_github_download_url():
    with pytest.raises(RecoveryError, match="resmi Aven recovery URL"):
        _obtain_bundle(
            "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/other.avn"
        )



def test_recovery_rejects_unsafe_redirect_before_following_it():
    handler = _AllowlistedRedirectHandler()
    request = Request("https://github.com/GeceKusu-TR/Aven/releases/latest")

    with pytest.raises(RecoveryError, match="izinli GitHub adresi dışına"):
        handler.redirect_request(
            request,
            None,
            302,
            "Found",
            {},
            "http://127.0.0.1:8080/private",
        )


def test_recovery_allows_redirect_between_allowlisted_hosts():
    handler = _AllowlistedRedirectHandler()
    request = Request("https://github.com/GeceKusu-TR/Aven/releases/latest")

    redirected = handler.redirect_request(
        request,
        None,
        302,
        "Found",
        {},
        "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/recovery.avn",
    )

    assert redirected is not None
    assert redirected.full_url == (
        "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/recovery.avn"
    )


@pytest.mark.parametrize(
    "url",
    [
        "https://attacker@github.com/GeceKusu-TR/Aven/archive.avn",
        "https://github.com:444/GeceKusu-TR/Aven/archive.avn",
        "https://github.com.evil.example/GeceKusu-TR/Aven/archive.avn",
        "http://127.0.0.1/private",
    ],
)
def test_recovery_rejects_ambiguous_or_untrusted_remote_urls(url):
    assert not _allowed_remote_url(url)
