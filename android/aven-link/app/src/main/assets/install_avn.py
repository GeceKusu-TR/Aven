"""Bootstrap installer embedded in Aven Link for Termux."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zipfile


MAX_BUNDLE_BYTES = 64 * 1024 * 1024
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_FILE_COUNT = 256
TOP_LEVEL_FILES = {
    "aven_launcher.sh", "main.py", "pyproject.toml",
    "requirements.txt", "requirements-dev.txt",
}
ALLOWED_ROOTS = ("aven", "data", "web")
ALLOWED_HOSTS = {"github.com", "raw.githubusercontent.com"}
DEFAULT_SOURCE_URL = (
    "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/"
    "downloads/install.avn"
)


def allowed_url(value: str) -> bool:
    try:
        parsed = urlparse(value)
        path = parsed.path or ""
        segments = path.split("/")[1:]
        if (parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS
                or parsed.username is not None or parsed.password is not None
                or parsed.port not in (None, 443) or parsed.query or parsed.fragment
                or "%" in path or not path.lower().endswith(".avn")
                or any(part in ("", ".", "..") for part in segments)):
            return False
        if parsed.hostname == "raw.githubusercontent.com":
            return len(segments) >= 4 and segments[:2] == ["GeceKusu-TR", "Aven"]
        return (len(segments) >= 5
                and segments[:3] == ["GeceKusu-TR", "Aven", "raw"])
    except ValueError:
        return False


class SafeRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, url):
        if not allowed_url(url):
            raise ValueError("GitHub dışına yönlendirme reddedildi.")
        return super().redirect_request(
            request, file_pointer, code, message, headers, url
        )


def safe_path(raw: object) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Paket yolu boş.")
    normalized = raw.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError("Güvenli olmayan paket yolu.")
    clean = path.as_posix()
    if clean not in TOP_LEVEL_FILES and not any(
            clean.startswith(root + "/") for root in ALLOWED_ROOTS):
        raise ValueError("Aven Core dışındaki dosya reddedildi: " + clean)
    if clean.endswith((".pyc", ".pyo")) or "__pycache__" in path.parts:
        raise ValueError("Derlenmiş Python dosyası reddedildi.")
    return clean


def read_package(archive_path: Path):
    archive_path = Path(archive_path)
    if archive_path.stat().st_size > MAX_BUNDLE_BYTES:
        raise ValueError(".avn paketi 64 MiB sınırını aşıyor.")
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if len(names) > MAX_FILE_COUNT + 1 or names.count("manifest.json") != 1:
            raise ValueError(".avn manifesti eksik veya dosya sayısı geçersiz.")
        manifest_info = archive.getinfo("manifest.json")
        if manifest_info.file_size > 1024 * 1024:
            raise ValueError(".avn manifesti çok büyük.")
        manifest = json.loads(archive.read(manifest_info).decode("utf-8"))
        if (not isinstance(manifest, dict) or manifest.get("schema") != 1
                or manifest.get("kind") != "aven-core-recovery"
                or not isinstance(manifest.get("version"), str)
                or not manifest["version"].strip()):
            raise ValueError("Desteklenmeyen Aven .avn paketi.")
        entries = manifest.get("files")
        if not isinstance(entries, list) or not entries or len(entries) > MAX_FILE_COUNT:
            raise ValueError("Paket dosya listesi geçersiz.")

        expected = {}
        total = 0
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError("Paket dosya kaydı geçersiz.")
            relative = safe_path(entry.get("path"))
            size = entry.get("size")
            digest = entry.get("sha256")
            if (relative in expected or type(size) is not int or size < 0
                    or size > MAX_FILE_BYTES or not isinstance(digest, str)
                    or not re.fullmatch(r"[0-9a-fA-F]{64}", digest)):
                raise ValueError("Paket boyutu veya SHA-256 kaydı geçersiz.")
            total += size
            if total > MAX_BUNDLE_BYTES:
                raise ValueError("Paket içerik boyutu sınırı aşıldı.")
            expected[relative] = (size, digest.lower())

        payload_names = set()
        for info in archive.infolist():
            if info.filename == "manifest.json":
                continue
            if not info.filename.startswith("payload/") or info.is_dir():
                raise ValueError("İzin verilmeyen arşiv girdisi.")
            relative = safe_path(info.filename[len("payload/"):])
            if relative in payload_names:
                raise ValueError("Tekrarlanan paket dosyası.")
            payload_names.add(relative)
            if info.file_size > MAX_FILE_BYTES:
                raise ValueError("Paket dosyası boyut sınırını aşıyor.")
            mode = (info.external_attr >> 16) & 0o170000
            if mode == stat.S_IFLNK:
                raise ValueError("Sembolik bağ içeren paket reddedildi.")
        if payload_names != set(expected):
            raise ValueError("Paket içeriği manifestle eşleşmiyor.")
        required = {
            "aven/__init__.py", "aven/__main__.py", "aven/web_server.py",
            "aven_launcher.sh", "pyproject.toml",
        }
        if not required.issubset(expected):
            raise ValueError("Paket temel Aven Core dosyalarını içermiyor.")

        files = {}
        for relative, (size, digest) in expected.items():
            data = archive.read("payload/" + relative)
            if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Paket SHA-256 doğrulaması başarısız: " + relative)
            files[relative] = data
        return manifest, files


def install_archive(archive_path: Path, target: Path, prefix: Path) -> str:
    home = Path.home().resolve()
    target = Path(target).resolve()
    if target != home / ".aven" / "app":
        raise ValueError("Kurulum hedefi Aven uygulama klasörü dışında.")
    prefix = Path(prefix).resolve()
    backup_root = home / ".aven" / "recovery" / "backups"
    manifest, files = read_package(archive_path)

    target.parent.mkdir(parents=True, exist_ok=True)
    backup_root.mkdir(parents=True, exist_ok=True)
    if target.is_symlink():
        raise ValueError("Kurulum klasörü sembolik bağ olduğu için reddedildi.")
    stage = Path(tempfile.mkdtemp(prefix=".aven-stage-", dir=target.parent))
    backup = None
    installed_new = False
    try:
        for relative, data in files.items():
            destination = stage.joinpath(*PurePosixPath(relative).parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)

        requirements = stage / "requirements.txt"
        if requirements.is_file():
            subprocess.run([
                sys.executable, "-m", "pip", "install", "--require-hashes",
                "--only-binary", ":all:", "-r", str(requirements),
            ], check=True)

        if target.exists():
            if not target.is_dir():
                raise ValueError("Mevcut Aven hedefi bir klasör değil.")
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup = backup_root / ("aven-link-" + stamp)
            if backup.exists():
                backup = backup_root / ("aven-link-" + stamp + "-" + str(os.getpid()))
            os.replace(target, backup)
        try:
            os.replace(stage, target)
            installed_new = True
        except Exception:
            if backup is not None and backup.exists() and not target.exists():
                os.replace(backup, target)
            raise

        launcher_source = target / "aven_launcher.sh"
        if not launcher_source.is_file():
            raise ValueError("Paket içinde Aven başlatıcısı bulunamadı.")
        launcher = prefix / "bin" / "aven"
        launcher.parent.mkdir(parents=True, exist_ok=True)
        temporary_launcher = launcher.with_name("aven.installing")
        shutil.copyfile(launcher_source, temporary_launcher)
        temporary_launcher.chmod(0o755)
        os.replace(temporary_launcher, launcher)
    except Exception:
        if installed_new and target.exists():
            if backup is not None and backup.exists():
                failed = target.with_name(".aven-failed-" + str(os.getpid()))
                os.replace(target, failed)
                os.replace(backup, target)
                shutil.rmtree(failed, ignore_errors=True)
            else:
                shutil.rmtree(target, ignore_errors=True)
        raise
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)

    message = "Aven Core " + manifest["version"] + " kuruldu."
    if backup is not None:
        message += "\nÖnceki Core yedeği: " + str(backup)
    return message + "\n.avn içeriği çalıştırılmadı; doğrulanmış Core dosyaları kuruldu."


def download_and_install(source_url: str, target: Path, prefix: Path) -> str:
    if not allowed_url(source_url):
        raise ValueError(
            "Yalnızca Aven GitHub deposundaki HTTPS .avn adresleri kabul edilir."
        )
    request = Request(source_url, headers={"User-Agent": "Aven-Link-Installer/1.0"})
    opener = build_opener(SafeRedirects())
    archive_path = None
    try:
        with opener.open(request, timeout=30) as response:
            if not allowed_url(response.geturl()):
                raise ValueError("Son indirme adresi Aven GitHub deposunda değil.")
            length = int(response.headers.get("Content-Length", "0") or 0)
            if length > MAX_BUNDLE_BYTES:
                raise ValueError(".avn paketi 64 MiB sınırını aşıyor.")
            with tempfile.NamedTemporaryFile(prefix="aven-install-", suffix=".avn",
                                             delete=False) as download:
                archive_path = Path(download.name)
                total = 0
                while True:
                    chunk = response.read(64 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_BUNDLE_BYTES:
                        raise ValueError(".avn paketi 64 MiB sınırını aşıyor.")
                    download.write(chunk)
        return install_archive(archive_path, target, prefix)
    finally:
        if archive_path is not None:
            archive_path.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 3:
        print("Kullanım: install_avn.py <GitHub .avn URL> <Aven dizini> <Termux PREFIX>",
              file=sys.stderr)
        return 2
    try:
        print(download_and_install(arguments[0], Path(arguments[1]), Path(arguments[2])))
    except Exception as error:
        print("Aven .avn kurulumu başarısız: " + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
