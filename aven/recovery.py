"""Safe Aven Core recovery bundles.

An ``.avn`` file is a hash-verified, data-only zip archive.  It never runs a
script from the archive and it can only replace a small allowlist of Aven Core
files.  Recovery is local: no GitHub write operation is performed.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
from typing import Any, Iterable
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zipfile


SCHEMA_VERSION = 1
MAX_BUNDLE_BYTES = 64 * 1024 * 1024
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_FILE_COUNT = 256
ALLOWED_HOSTS = frozenset({"github.com", "raw.githubusercontent.com"})
DEFAULT_RECOVERY_URL = (
    "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/"
    "downloads/aven-7.0.0-recovery.avn"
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


def _safe_path(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RecoveryError("Arşiv yolu boş olamaz.")
    raw = value.replace("\\", "/")
    path = PurePosixPath(raw)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise RecoveryError(f"Güvenli olmayan arşiv yolu: {value}")
    clean = path.as_posix()
    if clean not in TOP_LEVEL_FILES and not any(
        clean.startswith(f"{root}/") for root in ALLOWED_ROOTS
    ):
        raise RecoveryError(f"Core dışında dosya reddedildi: {clean}")
    if clean.endswith((".pyc", ".pyo")) or "/__pycache__/" in f"/{clean}/":
        raise RecoveryError(f"Derlenmiş dosya reddedildi: {clean}")
    return clean


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
) -> Path:
    """Create a deterministic data-only ``.avn`` recovery bundle."""

    root = Path(root).expanduser().resolve()
    output = Path(output).expanduser().resolve()
    if not root.is_dir():
        raise RecoveryError(f"Core kökü bulunamadı: {root}")
    files: list[tuple[str, bytes]] = []
    for relative, candidate in sorted(_iter_bundle_files(root)):
        data = candidate.read_bytes()
        if len(data) > MAX_FILE_BYTES:
            raise RecoveryError(f"Dosya çok büyük: {relative}")
        files.append((relative, data))
    if not files:
        raise RecoveryError("Recovery için Core dosyası bulunamadı.")
    if len(files) > MAX_FILE_COUNT:
        raise RecoveryError("Recovery dosya sayısı sınırını aşıyor.")

    manifest: dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "kind": "aven-core-recovery",
        "product": "Aven",
        "version": version or _version_from_root(root),
        "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "files": [
            {"path": relative, "size": len(data), "sha256": _sha256(data)}
            for relative, data in files
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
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
        for relative, data in files:
            archive.writestr(f"payload/{relative}", data)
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
        if not isinstance(size, int) or size < 0 or size > MAX_FILE_BYTES:
            raise RecoveryError(f"Recovery dosya boyutu geçersiz: {relative}")
        if not isinstance(digest, str) or len(digest) != 64 or any(
            char not in "0123456789abcdef" for char in digest.lower()
        ):
            raise RecoveryError(f"Recovery özeti geçersiz: {relative}")
        total += size
        if total > MAX_BUNDLE_BYTES:
            raise RecoveryError("Recovery toplam boyut sınırını aşıyor.")
        checked.append({"path": relative, "size": size, "sha256": digest.lower()})
    if not isinstance(raw.get("version"), str) or not raw["version"].strip():
        raise RecoveryError("Recovery sürümü eksik.")
    return raw, checked


def _read_bundle(bundle: Path) -> tuple[dict[str, Any], dict[str, bytes]]:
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
        payload: dict[str, bytes] = {}
        expected = {entry["path"]: entry for entry in entries}
        for relative, entry in expected.items():
            name = f"payload/{relative}"
            try:
                data = archive.read(name)
            except KeyError as exc:
                raise RecoveryError(f"Recovery dosyası eksik: {relative}") from exc
            if len(data) != entry["size"] or _sha256(data) != entry["sha256"]:
                raise RecoveryError(f"Recovery özeti eşleşmiyor: {relative}")
            payload[relative] = data
        if set(name[len("payload/"):] for name in names if name.startswith("payload/")) != set(expected):
            raise RecoveryError("Recovery arşivinde manifest dışı payload bulundu.")
        return manifest, payload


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
    if parsed.scheme and parsed.scheme.casefold() in {"http", "https"}:
        if value != DEFAULT_RECOVERY_URL or not _allowed_remote_url(value):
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
            with build_opener(_AllowlistedRedirectHandler()).open(
                request, timeout=20
            ) as response:
                final_url = response.geturl()
                if not _allowed_remote_url(final_url):
                    raise RecoveryError("İndirme izinli GitHub adresi dışına yönlendirildi.")
                length = int(response.headers.get("Content-Length", "0") or 0)
                if length > MAX_BUNDLE_BYTES:
                    raise RecoveryError("Uzak recovery arşivi çok büyük.")
                with destination.open("wb") as stream:
                    total = 0
                    while True:
                        chunk = response.read(64 * 1024)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > MAX_BUNDLE_BYTES:
                            raise RecoveryError("Uzak recovery arşivi çok büyük.")
                        stream.write(chunk)
        except RecoveryError:
            raise
        except Exception as exc:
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
    root = Path(target_root or _default_install_root()).expanduser().resolve()
    if not root.is_dir():
        raise RecoveryError(f"Aven Core kökü bulunamadı: {root}")
    if not (root / "aven").is_dir():
        raise RecoveryError(f"Bu klasör Aven Core kökü değil: {root}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_root = Path(backup_dir).expanduser() if backup_dir else _backup_root()
    backup_root.mkdir(parents=True, exist_ok=True)
    backup = backup_root / f"aven-local-{timestamp}.avn"
    create_bundle(root, backup, version=f"backup-{timestamp}")

    old_files: dict[str, bytes | None] = {}
    for relative in payload:
        destination = root / relative
        if destination.exists() and destination.is_symlink():
            raise RecoveryError(f"Hedef sembolik bağ olduğu için reddedildi: {relative}")
        old_files[relative] = destination.read_bytes() if destination.is_file() else None

    try:
        for relative, data in payload.items():
            destination = root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            temporary = destination.with_suffix(destination.suffix + ".avn.tmp")
            temporary.write_bytes(data)
            os.replace(temporary, destination)
    except (OSError, ValueError) as exc:
        for relative, previous in old_files.items():
            destination = root / relative
            try:
                if previous is None:
                    if destination.is_file():
                        destination.unlink()
                else:
                    destination.write_bytes(previous)
            except OSError:
                pass
        raise RecoveryError(f"Recovery kurulumu geri alındı: {exc}") from exc

    source_note = "GitHub'dan indirildi" if downloaded else "yerel dosyadan alındı"
    return (
        f"Aven Core {manifest['version']} kuruldu ({source_note}).\n"
        f"Önceki Core yedeği: {backup}\n"
        "Aven'i yeniden başlatman gerekiyor. GitHub'a push yapılmadı."
    )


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
        "Yerel paket: aven core install ./aven-7.0.0-recovery.avn",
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
