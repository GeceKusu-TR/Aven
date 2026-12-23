"""Safe Aven Core recovery bundles.

An ``.avn`` file is a hash-verified, data-only zip archive.  It never runs a
script from the archive and it can only replace a small allowlist of Aven Core
files.  Recovery is local: no GitHub write operation is performed.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import zipfile
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

SCHEMA_VERSION = 1
MAX_BUNDLE_BYTES = 1_600 * 1024 * 1024
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_MODEL_BYTES = 900 * 1024 * 1024
MAX_FILE_COUNT = 256
MODEL_BUNDLE_PATHS = (
    "models/qwen3-1.7b-q4_k_m-00001-of-00002.gguf",
    "models/qwen3-1.7b-q4_k_m-00002-of-00002.gguf",
)
MODEL_BUNDLE_PATH = "models/qwen3-0.6b-q4_k_m.gguf"
MODEL_LICENSE_BUNDLE_PATH = "models/QWEN3-LICENSE.txt"
MODEL_FILENAME = "qwen3-0.6b-q4_k_m.gguf"
MODEL_FILENAMES = tuple(PurePosixPath(path).name for path in MODEL_BUNDLE_PATHS)
MODEL_PATHS = frozenset(
    (MODEL_BUNDLE_PATH, "models/gemma-3-1b-it-Q4_K_M.gguf", *MODEL_BUNDLE_PATHS)
)
OBSOLETE_CORE_FILES = frozenset(
    {"aven/rivescript_engine.py", "data/aven9_fast.rive"}
)
ALLOWED_HOSTS = frozenset(
    {"github.com", "raw.githubusercontent.com", "release-assets.githubusercontent.com"}
)
DEFAULT_RECOVERY_URL = (
    "https://github.com/GeceKusu-TR/Aven/releases/download/"
    "v10.0.0/aven-10.0-fast.avn"
)
TOP_LEVEL_FILES = frozenset(
    {
        "aven_launcher.sh",
        "main.py",
        "pyproject.toml",
        "requirements.txt",
        "requirements-dev.txt",
    }
)
ALLOWED_ROOTS = ("aven", "data", "web")
VERSION_RE = re.compile(r'__version__\s*=\s*["\']([^"\']+)["\']')


class RecoveryError(ValueError):
    """Raised when an Aven recovery bundle cannot be trusted or installed."""


class _BundlePayload(dict[str, bytes | Path]):
    def __init__(self) -> None:
        super().__init__()
        self.stage_dir: Path | None = None


def _safe_path(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RecoveryError("Arşiv yolu boş olamaz.")
    raw = value.replace("\\", "/")
    path = PurePosixPath(raw)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise RecoveryError(f"Güvenli olmayan arşiv yolu: {value}")
    clean = path.as_posix()
    if clean not in {*MODEL_PATHS, MODEL_LICENSE_BUNDLE_PATH} and clean not in TOP_LEVEL_FILES and not any(
        clean.startswith(f"{root}/") for root in ALLOWED_ROOTS
    ):
        raise RecoveryError(f"Core dışında dosya reddedildi: {clean}")
    if clean.endswith((".pyc", ".pyo")) or "/__pycache__/" in f"/{clean}/":
        raise RecoveryError(f"Derlenmiş dosya reddedildi: {clean}")
    return clean


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_digest(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return size, digest.hexdigest()


def _version_from_root(root: Path) -> str:
    init_path = root / "aven" / "__init__.py"
    try:
        text = init_path.read_text(encoding="utf-8")
    except OSError:
        return "unknown"
    match = VERSION_RE.search(text)
    return match.group(1) if match else "unknown"


def _iter_bundle_files(root: Path) -> Iterable[tuple[str, Path]]:
    root = root.resolve()
    for relative in TOP_LEVEL_FILES:
        candidate = root / relative
        if candidate.is_file() and not candidate.is_symlink():
            yield relative, candidate
    for directory in ALLOWED_ROOTS:
        base = root / directory
        if not base.is_dir() or base.is_symlink():
            continue
        for candidate in sorted(base.rglob("*")):
            if not candidate.is_file() or candidate.is_symlink():
                continue
            relative = candidate.relative_to(root).as_posix()
            try:
                _safe_path(relative)
            except RecoveryError:
                continue
            if candidate.suffix in {".pyc", ".pyo"} or "__pycache__" in candidate.parts:
                continue
            yield relative, candidate


def create_bundle(
    root: Path,
    output: Path,
    *,
    version: str | None = None,
    model_file: Path | None = None,
    model_files: Iterable[Path] | None = None,
    model_license_file: Path | None = None,
) -> Path:
    """Create a Core bundle and optionally include the large local model."""

    root = Path(root).expanduser().resolve()
    output = Path(output).expanduser().resolve()
    if not root.is_dir():
        raise RecoveryError(f"Core kökü bulunamadı: {root}")
    files: list[tuple[str, Path, int, str]] = []
    for relative, candidate in sorted(_iter_bundle_files(root)):
        size, digest = _file_digest(candidate)
        if size > MAX_FILE_BYTES:
            raise RecoveryError(f"Dosya çok büyük: {relative}")
        files.append((relative, candidate, size, digest))
    if model_files is not None:
        model_sources = [Path(item).expanduser() for item in model_files]
        if len(model_sources) != len(MODEL_BUNDLE_PATHS):
            raise RecoveryError("Qwen3-1.7B için tam olarak iki GGUF shard gerekir.")
        for relative, model_source in zip(MODEL_BUNDLE_PATHS, model_sources, strict=True):
            if model_source.is_symlink() or not model_source.is_file():
                raise RecoveryError("Aven modeli için GGUF shard bulunamadı veya güvenli değil.")
            model_path = model_source.resolve()
            model_size, model_digest = _file_digest(model_path)
            if not model_size or model_size > MAX_MODEL_BYTES:
                raise RecoveryError("Model shard boş veya izin verilen boyutu aşıyor.")
            files.append((relative, model_path, model_size, model_digest))
    if model_file is not None:
        model_source = Path(model_file).expanduser()
        if model_source.is_symlink() or not model_source.is_file():
            raise RecoveryError("Aven 10.0 model dosyası bulunamadı veya güvenli değil.")
        model_path = model_source.resolve()
        model_size, model_digest = _file_digest(model_path)
        if not model_size or model_size > MAX_MODEL_BYTES:
            raise RecoveryError("Model dosyası boş veya izin verilen boyutu aşıyor.")
        files.append((MODEL_BUNDLE_PATH, model_path, model_size, model_digest))
    if model_license_file is not None:
        if model_file is None and model_files is None:
            raise RecoveryError("Model lisansı tek başına Core paketine eklenemez.")
        license_source = Path(model_license_file).expanduser()
        if license_source.is_symlink() or not license_source.is_file():
            raise RecoveryError("Model lisans dosyası bulunamadı veya güvenli değil.")
        license_path = license_source.resolve()
        license_size, license_digest = _file_digest(license_path)
        if not license_size or license_size > MAX_FILE_BYTES:
            raise RecoveryError("Model lisans dosyası boş veya izin verilen boyutu aşıyor.")
        files.append(
            (MODEL_LICENSE_BUNDLE_PATH, license_path, license_size, license_digest)
        )
    if not files:
        raise RecoveryError("Recovery için Core dosyası bulunamadı.")
    if len(files) > MAX_FILE_COUNT:
        raise RecoveryError("Recovery dosya sayısı sınırını aşıyor.")
    if sum(size for _relative, _path, size, _digest in files) > MAX_BUNDLE_BYTES:
        raise RecoveryError("Recovery toplam boyut sınırını aşıyor.")

    manifest: dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "kind": "aven-core-recovery",
        "product": "Aven",
        "version": version or _version_from_root(root),
        "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "files": [
            {"path": relative, "size": size, "sha256": digest}
            for relative, _path, size, digest in files
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    try:
        with zipfile.ZipFile(
            temporary,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
        ) as archive:
            archive.writestr(
                "manifest.json",
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            )
            for relative, source, _size, _digest in files:
                info = zipfile.ZipInfo(f"payload/{relative}")
                info.compress_type = (
                    zipfile.ZIP_STORED
                    if relative in MODEL_PATHS
                    else zipfile.ZIP_DEFLATED
                )
                with source.open("rb") as source_stream, archive.open(info, "w") as output_stream:
                    shutil.copyfileobj(source_stream, output_stream, length=1024 * 1024)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    temporary.replace(output)
    return output


def _validate_manifest(raw: object) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not isinstance(raw, dict):
        raise RecoveryError("Recovery manifesti nesne olmalı.")
    if raw.get("schema") != SCHEMA_VERSION or raw.get("kind") != "aven-core-recovery":
        raise RecoveryError("Desteklenmeyen veya yanlış Aven recovery manifesti.")
    files = raw.get("files")
    if not isinstance(files, list) or not files or len(files) > MAX_FILE_COUNT:
        raise RecoveryError("Recovery manifestinde geçerli dosya listesi yok.")
    checked: list[dict[str, Any]] = []
    seen: set[str] = set()
    total = 0
    for entry in files:
        if not isinstance(entry, dict):
            raise RecoveryError("Recovery dosya kaydı geçersiz.")
        relative = _safe_path(entry.get("path"))
        if relative in seen:
            raise RecoveryError(f"Tekrarlanan recovery yolu: {relative}")
        seen.add(relative)
        size = entry.get("size")
        digest = entry.get("sha256")
        max_size = MAX_MODEL_BYTES if relative in MODEL_PATHS else MAX_FILE_BYTES
        if not isinstance(size, int) or size < 0 or size > max_size:
            raise RecoveryError(f"Recovery dosya boyutu geçersiz: {relative}")
        if not isinstance(digest, str) or len(digest) != 64 or any(
            char not in "0123456789abcdef" for char in digest.lower()
        ):
            raise RecoveryError(f"Recovery özeti geçersiz: {relative}")
        total += size
        if total > MAX_BUNDLE_BYTES:
            raise RecoveryError("Recovery toplam boyut sınırını aşıyor.")
        checked.append({"path": relative, "size": size, "sha256": digest.lower()})
    shard_paths = seen.intersection(MODEL_BUNDLE_PATHS)
    if shard_paths and shard_paths != set(MODEL_BUNDLE_PATHS):
        raise RecoveryError("Qwen3-1.7B için iki GGUF shard birlikte gerekir.")
    if not isinstance(raw.get("version"), str) or not raw["version"].strip():
        raise RecoveryError("Recovery sürümü eksik.")
    return raw, checked


def _read_bundle(bundle: Path) -> tuple[dict[str, Any], dict[str, bytes | Path]]:
    if not bundle.is_file():
        raise RecoveryError(f"Recovery dosyası bulunamadı: {bundle}")
    if bundle.stat().st_size > MAX_BUNDLE_BYTES:
        raise RecoveryError("Recovery arşivi çok büyük.")
    try:
        archive = zipfile.ZipFile(bundle)
    except (OSError, zipfile.BadZipFile) as exc:
        raise RecoveryError("Geçerli bir .avn arşivi değil.") from exc
    with archive:
        names = archive.namelist()
        if names.count("manifest.json") != 1:
            raise RecoveryError("Recovery manifesti eksik veya tekrarlı.")
        if len(set(names)) != len(names):
            raise RecoveryError("Recovery arşivinde tekrarlı giriş var.")
        for name in names:
            if name == "manifest.json":
                continue
            if not name.startswith("payload/"):
                raise RecoveryError(f"Arşivde izin verilmeyen giriş: {name}")
            _safe_path(name[len("payload/"):])
            info = archive.getinfo(name)
            file_type = (info.external_attr >> 16) & 0o170000
            if file_type == 0o120000:
                raise RecoveryError("Recovery arşivinde sembolik bağ reddedildi.")
        try:
            manifest_raw = json.loads(archive.read("manifest.json").decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError) as exc:
            raise RecoveryError("Recovery manifesti okunamadı.") from exc
        manifest, entries = _validate_manifest(manifest_raw)
        payload = _BundlePayload()
        expected = {entry["path"]: entry for entry in entries}
        stage_dir: Path | None = None
        try:
            for relative, entry in expected.items():
                name = f"payload/{relative}"
                try:
                    member = archive.getinfo(name)
                    stream = archive.open(member, "r")
                except KeyError as exc:
                    raise RecoveryError(f"Recovery dosyası eksik: {relative}") from exc
                if member.file_size != entry["size"]:
                    raise RecoveryError(f"Recovery dosya boyutu eşleşmiyor: {relative}")
                digest = hashlib.sha256()
                total = 0
                if relative in MODEL_PATHS:
                    if stage_dir is None:
                        stage_root = Path.home() / ".aven" / "recovery" / "staging"
                        stage_root.mkdir(parents=True, exist_ok=True)
                        required_space = sum(
                            item["size"] for item in expected.values()
                            if item["path"] in MODEL_PATHS
                        ) + 32 * 1024 * 1024
                        if shutil.disk_usage(stage_root).free < required_space:
                            raise RecoveryError(
                                "Modeli açmak için boş alan yetersiz; .avn paketi değiştirilmedi."
                            )
                        stage_dir = Path(tempfile.mkdtemp(prefix="bundle-", dir=stage_root))
                        payload.stage_dir = stage_dir
                    staged_file = stage_dir / PurePosixPath(relative).name
                    with stream, staged_file.open("wb") as output:
                        while chunk := stream.read(1024 * 1024):
                            total += len(chunk)
                            if total > MAX_MODEL_BYTES:
                                raise RecoveryError("Recovery model dosyası çok büyük.")
                            digest.update(chunk)
                            output.write(chunk)
                    data: bytes | Path = staged_file
                else:
                    chunks: list[bytes] = []
                    with stream:
                        while chunk := stream.read(64 * 1024):
                            total += len(chunk)
                            if total > MAX_FILE_BYTES:
                                raise RecoveryError(f"Recovery dosyası çok büyük: {relative}")
                            digest.update(chunk)
                            chunks.append(chunk)
                    data = b"".join(chunks)
                if total != entry["size"] or digest.hexdigest() != entry["sha256"]:
                    raise RecoveryError(f"Recovery özeti eşleşmiyor: {relative}")
                payload[relative] = data
            listed_payload = {
                name[len("payload/"):]
                for name in names
                if name.startswith("payload/")
            }
            if listed_payload != set(expected):
                raise RecoveryError("Recovery arşivinde manifest dışı payload bulundu.")
            return manifest, payload
        except Exception:
            if stage_dir is not None:
                shutil.rmtree(stage_dir, ignore_errors=True)
            raise


def _allowed_remote_url(source: str) -> bool:
    parsed = urlparse(source)
    try:
        port = parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme.casefold() == "https"
        and parsed.hostname in ALLOWED_HOSTS
        and parsed.username is None
        and parsed.password is None
        and port in {None, 443}
        and not parsed.fragment
        and bool(parsed.path)
    )


class _AllowlistedRedirectHandler(HTTPRedirectHandler):
    """Reject unsafe redirect targets before urllib sends the redirected request."""

    def redirect_request(
        self,
        req: Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> Request | None:
        if not _allowed_remote_url(newurl):
            raise RecoveryError("İndirme izinli GitHub adresi dışına yönlendirildi.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _obtain_bundle(source: str | Path) -> tuple[Path, bool]:
    value = str(source)
    parsed = urlparse(value)
    if (
        parsed.scheme
        and parsed.scheme.casefold() in {"http", "https"}
        and (value != DEFAULT_RECOVERY_URL or not _allowed_remote_url(value))
    ):
        raise RecoveryError("Yalnızca resmi Aven recovery URL'si indirilebilir.")
    if value == DEFAULT_RECOVERY_URL:
        destination_dir = Path.home() / ".aven" / "recovery" / "downloads"
        destination_dir.mkdir(parents=True, exist_ok=True)
        destination = destination_dir / "incoming.avn"
        request = Request(
            DEFAULT_RECOVERY_URL,
            headers={"User-Agent": "Aven-Recovery/7.0"},
        )
        try:
            temporary_download = destination.with_suffix(".avn.tmp")
            with build_opener(_AllowlistedRedirectHandler()).open(
                request, timeout=20
            ) as response:
                final_url = response.geturl()
                if not _allowed_remote_url(final_url):
                    raise RecoveryError("İndirme izinli GitHub adresi dışına yönlendirildi.")
                length = int(response.headers.get("Content-Length", "0") or 0)
                if length > MAX_BUNDLE_BYTES:
                    raise RecoveryError("Uzak recovery arşivi çok büyük.")
                with temporary_download.open("wb") as stream:
                    total = 0
                    while True:
                        chunk = response.read(64 * 1024)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > MAX_BUNDLE_BYTES:
                            raise RecoveryError("Uzak recovery arşivi çok büyük.")
                        stream.write(chunk)
            os.replace(temporary_download, destination)
        except RecoveryError:
            temporary_download.unlink(missing_ok=True)
            raise
        except Exception as exc:
            temporary_download.unlink(missing_ok=True)
            raise RecoveryError(f"Recovery GitHub'dan indirilemedi: {exc}") from exc
        return destination, True
    return Path(value).expanduser().resolve(), False


def _default_install_root() -> Path:
    configured = os.getenv("AVEN_INSTALL_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


def _backup_root() -> Path:
    path = Path.home() / ".aven" / "recovery" / "backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def install_bundle(
    source: str | Path,
    *,
    target_root: Path | None = None,
    backup_dir: Path | None = None,
) -> str:
    """Validate, back up, and install a local or GitHub-hosted recovery bundle."""

    bundle, downloaded = _obtain_bundle(source)
    manifest, payload = _read_bundle(bundle)
    stage_dir = payload.stage_dir
    transaction_dir: Path | None = None
    try:
        root = Path(target_root or _default_install_root()).expanduser().resolve()
        if not root.is_dir():
            raise RecoveryError(f"Aven Core kökü bulunamadı: {root}")
        if not (root / "aven").is_dir():
            raise RecoveryError(f"Bu klasör Aven Core kökü değil: {root}")

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_root = Path(backup_dir).expanduser() if backup_dir else _backup_root()
        backup_root.mkdir(parents=True, exist_ok=True)
        models_dir = Path.home() / ".aven" / "models"
        installed_model = models_dir / MODEL_FILENAME
        incoming_models = [payload[path] for path in MODEL_PATHS if isinstance(payload.get(path), Path)]
        if incoming_models:
            required = sum(model.stat().st_size for model in incoming_models) + 32 * 1024 * 1024
            existing_models = [installed_model, *(models_dir / name for name in MODEL_FILENAMES)]
            required += sum(path.stat().st_size for path in set(existing_models) if path.is_file())
            available = shutil.disk_usage(Path.home() / ".aven").free
            if available < required:
                raise RecoveryError(
                    "Boş disk alanı yetersiz; .avn kurulumu başlamadı. "
                    f"Gerekli yaklaşık {required // (1024 * 1024)} MB."
                )
        backup = backup_root / f"aven-local-{timestamp}.avn"
        create_bundle(
            root,
            backup,
            version=f"backup-{timestamp}",
            model_file=installed_model if installed_model.is_file() else None,
            model_files=(
                [models_dir / name for name in MODEL_FILENAMES]
                if all((models_dir / name).is_file() for name in MODEL_FILENAMES)
                else None
            ),
        )

        transaction_dir = Path(tempfile.mkdtemp(prefix="install-", dir=backup_root))
        old_files: dict[str, Path | None] = {}
        destinations: dict[str, Path] = {}
        for relative in payload:
            destination = _bundle_destination(root, relative)
            _reject_symlink_parents(destination)
            if destination.exists() and destination.is_symlink():
                raise RecoveryError(f"Hedef sembolik bağ olduğu için reddedildi: {relative}")
            destinations[relative] = destination
            if destination.is_file():
                previous = transaction_dir / f"{len(old_files)}.old"
                shutil.copyfile(destination, previous)
                old_files[relative] = previous
            else:
                old_files[relative] = None

        for relative in OBSOLETE_CORE_FILES:
            destination = root / relative
            if not destination.is_file():
                continue
            _reject_symlink_parents(destination)
            if destination.is_symlink():
                raise RecoveryError(f"Eski Core dosyası sembolik bağ olduğu için reddedildi: {relative}")
            previous = transaction_dir / f"{len(old_files)}.old"
            shutil.copyfile(destination, previous)
            destinations[relative] = destination
            old_files[relative] = previous

        obsolete_model_paths = (
            [MODEL_BUNDLE_PATH]
            if set(MODEL_BUNDLE_PATHS).issubset(payload)
            and MODEL_BUNDLE_PATH not in payload
            else []
        )
        for relative in obsolete_model_paths:
            destination = _bundle_destination(root, relative)
            _reject_symlink_parents(destination)
            if destination.is_symlink():
                raise RecoveryError("Eski model sembolik bağ olduğu için reddedildi.")
            if destination.is_file():
                previous = transaction_dir / f"{len(old_files)}.old"
                shutil.copyfile(destination, previous)
                old_files[relative] = previous
                destinations[relative] = destination

        try:
            for index, (relative, data) in enumerate(payload.items()):
                destination = destinations[relative]
                destination.parent.mkdir(parents=True, exist_ok=True)
                temporary = destination.with_name(f".{destination.name}.{index}.avn.tmp")
                if isinstance(data, Path):
                    os.replace(data, destination)
                else:
                    temporary.write_bytes(data)
                    os.replace(temporary, destination)
            for relative in OBSOLETE_CORE_FILES:
                destination = destinations.get(relative)
                if destination is not None:
                    destination.unlink(missing_ok=True)
            for relative in obsolete_model_paths:
                destination = destinations.get(relative)
                if destination is not None:
                    destination.unlink(missing_ok=True)
        except (OSError, ValueError) as exc:
            for relative, previous in old_files.items():
                destination = destinations[relative]
                try:
                    if previous is None:
                        if destination.is_file():
                            destination.unlink()
                    else:
                        shutil.copyfile(previous, destination)
                except OSError:
                    pass
            raise RecoveryError(f"Recovery kurulumu geri alındı: {exc}") from exc

        source_note = "GitHub'dan indirildi" if downloaded else "yerel dosyadan alındı"
        return (
            f"Aven Core {manifest['version']} kuruldu ({source_note}).\n"
            f"Önceki Core yedeği: {backup}\n"
            "Aven'i yeniden başlatman gerekiyor. GitHub'a push yapılmadı."
        )
    finally:
        if stage_dir is not None:
            shutil.rmtree(stage_dir, ignore_errors=True)
        if transaction_dir is not None:
            shutil.rmtree(transaction_dir, ignore_errors=True)


def _bundle_destination(root: Path, relative: str) -> Path:
    if relative in {*MODEL_PATHS, MODEL_LICENSE_BUNDLE_PATH}:
        return Path.home() / ".aven" / "models" / Path(relative).name
    return root / relative


def _reject_symlink_parents(destination: Path) -> None:
    for parent in destination.parents:
        if parent.exists() and parent.is_symlink():
            raise RecoveryError("Recovery hedef dizininde sembolik bağ reddedildi.")


def list_backups() -> list[Path]:
    return sorted(_backup_root().glob("*.avn"), reverse=True)


def recovery_help() -> str:
    backups = list_backups()
    lines = [
        "Aven Recovery",
        "Acil durum geri dönüşü için .avn Core arşivi kullanılır.",
        "",
        f"Güncel GitHub recovery: aven core install {DEFAULT_RECOVERY_URL}",
        "Güncel paketi otomatik kur: aven .recovery --latest",
        "Yerel paket: aven core install ./aven-10.0-fast.avn",
        "Yedekleri listele: aven core backups",
        "",
        f"Yerel yedek sayısı: {len(backups)}",
    ]
    lines.extend(f"- {path}" for path in backups[:5])
    return "\n".join(lines)


def recovery_command(argv: list[str] | None = None) -> None:
    """Open the standalone recovery help without importing the full app."""

    import argparse

    parser = argparse.ArgumentParser(prog="aven .recovery")
    parser.add_argument("--latest", action="store_true")
    options = parser.parse_args(argv)
    if options.latest:
        try:
            print(install_bundle(DEFAULT_RECOVERY_URL))
        except RecoveryError as exc:
            parser.error(str(exc))
        return
    print(recovery_help())


def core_command(argv: list[str] | None = None) -> None:
    import argparse

    parser = argparse.ArgumentParser(prog="aven core")
    subparsers = parser.add_subparsers(dest="action", required=True)
    install_parser = subparsers.add_parser("install", help=".avn recovery kur")
    install_parser.add_argument("source")
    install_parser.add_argument("--root", type=Path, default=None)
    subparsers.add_parser("backups", help="yerel recovery yedeklerini listele")
    options = parser.parse_args(argv)
    if options.action == "backups":
        print(recovery_help())
        return
    try:
        print(install_bundle(options.source, target_root=options.root))
    except RecoveryError as exc:
        parser.error(str(exc))
