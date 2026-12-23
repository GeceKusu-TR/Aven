import hashlib
import io
from unittest.mock import patch

import pytest

from aven.model_download import ModelDownloadError, download_model


class FakeResponse:
    def __init__(self, body: bytes):
        self.body = io.BytesIO(body)
        self.headers = {"Content-Length": str(len(body))}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self, size=-1):
        return self.body.read(size)


def test_download_model_verifies_and_atomically_installs_file(tmp_path):
    content = b"tiny fixture model"
    expected = hashlib.sha256(content).hexdigest()
    target = tmp_path / "models" / "model.gguf"

    with patch("aven.model_download.urllib.request.urlopen", return_value=FakeResponse(content)):
        result = download_model(
            target,
            url="https://example.invalid/model",
            expected_sha256=expected,
            expected_size=len(content),
        )

    assert result == target
    assert target.read_bytes() == content
    assert list(target.parent.iterdir()) == [target]


def test_download_model_rejects_hash_mismatch_without_replacing_target(tmp_path):
    target = tmp_path / "model.gguf"
    target.write_bytes(b"existing good file")

    with (
        patch(
            "aven.model_download.urllib.request.urlopen",
            return_value=FakeResponse(b"bad model"),
        ),
        pytest.raises(ModelDownloadError, match="SHA-256"),
    ):
        download_model(
            target,
            url="https://example.invalid/model",
            expected_sha256="0" * 64,
            expected_size=9,
        )

    assert target.read_bytes() == b"existing good file"
    assert list(tmp_path.iterdir()) == [target]


def test_download_model_reuses_a_verified_existing_file(tmp_path):
    content = b"already downloaded"
    target = tmp_path / "model.gguf"
    target.write_bytes(content)

    with patch("aven.model_download.urllib.request.urlopen") as open_url:
        result = download_model(
            target,
            expected_sha256=hashlib.sha256(content).hexdigest(),
            expected_size=len(content),
        )

    assert result == target
    open_url.assert_not_called()
