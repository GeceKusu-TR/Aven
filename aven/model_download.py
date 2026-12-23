"""Download and verify the optional Aven Flash GGUF from GitHub Releases."""

from __future__ import annotations

import hashlib
import os
import tempfile
import urllib.request
from pathlib import Path

MODEL_URL = (
    "https://github.com/GeceKusu-TR/Aven/releases/download/"
    "aven-flash-model-v1/qwen3-0.6b-q4_k_m.gguf"
)
MODEL_SHA256 = "cd47557a67d7e8f2891d98b5e1dbf2988544569fdf4f1bdb30e92b71aa61b548"
MODEL_SIZE = 484_219_808
MODEL_PATH = Path.home() / ".aven" / "models" / "qwen3-0.6b-q4_k_m.gguf"
MAX_MODEL_BYTES = 650 * 1024 * 1024


class ModelDownloadError(RuntimeError):
    """Raised when a model download is incomplete or fails verification."""


def download_model(
    destination: str | Path = MODEL_PATH,
    *,
    url: str = MODEL_URL,
    expected_sha256: str = MODEL_SHA256,
    expected_size: int = MODEL_SIZE,
) -> Path:
    """Download to a temporary file, validate it, then atomically install it."""
    target = Path(destination).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    if (
        target.is_file()
        and target.stat().st_size == expected_size
        and _sha256(target) == expected_sha256
    ):
        return target

    fd, temporary_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    temporary = Path(temporary_name)
    digest = hashlib.sha256()
    downloaded = 0
    try:
        with os.fdopen(fd, "wb") as output, urllib.request.urlopen(url, timeout=60) as response:
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > MAX_MODEL_BYTES:
                raise ModelDownloadError("Model dosyası izin verilen boyut sınırını aşıyor.")
            while chunk := response.read(1024 * 1024):
                downloaded += len(chunk)
                if downloaded > MAX_MODEL_BYTES:
                    raise ModelDownloadError("Model indirmesi boyut sınırını aştı.")
                output.write(chunk)
                digest.update(chunk)
        if downloaded != expected_size or digest.hexdigest() != expected_sha256:
            raise ModelDownloadError("Model boyutu veya SHA-256 doğrulaması başarısız.")
        temporary.replace(target)
        return target
    except Exception as exc:
        temporary.unlink(missing_ok=True)
        if isinstance(exc, ModelDownloadError):
            raise
        raise ModelDownloadError(f"Model indirilemedi: {exc}") from exc


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as model_file:
        for chunk in iter(lambda: model_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    try:
        path = download_model()
    except ModelDownloadError as exc:
        print(f"Aven Flash model hatası: {exc}")
        return 1
    print(f"Aven Flash modeli doğrulandı: {path}")
    print("Not: Model çalışma zamanı ayrıca kurulmadıysa sohbet motoru hafif yanıta döner.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
