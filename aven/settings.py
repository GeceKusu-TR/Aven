"""Interactive terminal settings for Aven."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
from typing import Callable

from .device_profile import DeviceProfileStore


InputFunction = Callable[[str], str]
OutputFunction = Callable[[str], object]
UpdateFunction = Callable[[], str]


@dataclass(frozen=True)
class SettingsResult:
    message: str
    exit_app: bool = False


def _default_app_dir() -> Path:
    configured = os.getenv("AVEN_INSTALL_DIR")
    if configured:
        return Path(configured).expanduser()
    return Path(__file__).resolve().parent.parent


def _web_dependencies_available() -> bool:
    return all(
        importlib.util.find_spec(module) is not None
        for module in ("requests", "bs4")
    )


def _package_mode() -> bool:
    return os.getenv("AVEN_PACKAGE_MODE") == "1"


def installation_status(app_dir: Path | None = None) -> str:
    """Return a compact, terminal-safe summary of optional components."""

    root = app_dir or _default_app_dir()
    update_ready = bool(shutil.which("git")) and (root / ".git").exists()
    launcher = os.getenv("AVEN_LAUNCHER") or "PATH üzerinden"
    update_text = (
        "pkg upgrade aven"
        if _package_mode()
        else ("açık" if update_ready else "kurulum seçimine bağlı")
    )
    return (
        "Kurulum durumu:\n"
        f"- Web araştırması: {'açık' if _web_dependencies_available() else 'kapalı'}\n"
        f"- Güncelleme desteği: {update_text}\n"
        f"- Uygulama yolu: {root}\n"
        f"- Başlatıcı: {launcher}"
    )


def update_application(app_dir: Path | None = None) -> str:
    """Run the safe installer update action without accepting shell input."""

    if _package_mode():
        if shutil.which("pkg") is None:
            return "Paket güncellemesi için Termux pkg komutu bulunamadı."
        for command in (
            ["pkg", "update", "-y"],
            ["pkg", "install", "-y", "termux-api"],
            ["pkg", "upgrade", "-y", "aven"],
        ):
            try:
                result = subprocess.run(
                    command,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                return f"Paket güncellemesi çalıştırılamadı: {exc}"
            if result.returncode != 0:
                output = "\n".join(
                    part.strip()
                    for part in (result.stdout, result.stderr)
                    if part.strip()
                )
                detail = output[-900:] if output else "ayrıntı yok"
                return f"Paket güncellemesi başarısız oldu.\n{detail}"
        return "Paket güncellemesi tamamlandı. Aven'i yeniden başlat."

    root = app_dir or _default_app_dir()
    installer = root / "install.sh"
    if os.name != "posix" or not installer.exists():
        return "Güncelleme yalnızca Termux kurulumundan kullanılabilir."
    if shutil.which("bash") is None:
        return "Güncelleme için bash bulunamadı."

    try:
        result = subprocess.run(
            ["bash", str(installer), "--update"],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"Güncelleme çalıştırılamadı: {exc}"

    output = "\n".join(
        part.strip() for part in (result.stdout, result.stderr) if part.strip()
    )
    if result.returncode != 0:
        detail = output[-900:] if output else "ayrıntı yok"
        return f"Güncelleme başarısız oldu.\n{detail}"
    return (
        "Güncelleme tamamlandı. Değişiklikleri almak için Aven'i kapatıp "
        "`aven` komutunu yeniden çalıştır."
    )


class SettingsMenu:
    """Small injectable menu so it works in Termux and in automated tests."""

    def __init__(
        self,
        *,
        input_fn: InputFunction = input,
        output_fn: OutputFunction = print,
        update_runner: UpdateFunction | None = None,
        app_dir: Path | None = None,
        device_profile_store: DeviceProfileStore | None = None,
    ) -> None:
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.update_runner = update_runner or (
            lambda: update_application(app_dir)
        )
        self.app_dir = app_dir
        self.device_profile_store = device_profile_store

    def _show_menu(self) -> None:
        self.output_fn(
            "\nAven Ayarları\n"
            "─────────────\n"
            "1. Güncelle (Enter/OK ile onayla)\n"
            "2. Kurulum durumunu göster\n"
            "3. Aven'den Çıkış\n"
            "4. Localhost erişimini aç/kapat\n"
            "0. Ayarlardan çık"
        )

    def _confirm_update(self) -> bool:
        """Use an affirmative default so Termux needs only an OK/Enter press."""

        try:
            answer = self.input_fn(
                "Güncelleme başlatılsın mı? [E/h] (Enter = Evet) > "
            )
        except (EOFError, KeyboardInterrupt):
            return False
        return answer.strip().casefold() in {
            "",
            "e",
            "evet",
            "y",
            "yes",
            "ok",
        }

    def open(self) -> SettingsResult:
        self._show_menu()
        while True:
            try:
                choice = self.input_fn("Aven ayarları > ").strip().casefold()
            except (EOFError, KeyboardInterrupt):
                return SettingsResult("Ayarlar kapatıldı.")

            if choice in {"0", "geri", "kapat", "back"}:
                return SettingsResult("Ayarlar kapatıldı.")
            if choice in {"1", "güncelle", "guncelle", "update"}:
                if self._confirm_update():
                    self.output_fn("Aven güncellemesi başlatılıyor...")
                    self.output_fn(self.update_runner())
                else:
                    self.output_fn("Güncelleme iptal edildi.")
                self._show_menu()
                continue
            if choice in {"2", "durum", "status"}:
                self.output_fn(installation_status(self.app_dir))
                self._show_menu()
                continue
            if choice in {"3", "çık", "cik", "exit", "quit"}:
                return SettingsResult("Görüşürüz.", exit_app=True)
            if choice in {"4", "localhost", "web", "yerel ağ"}:
                if self.device_profile_store is None:
                    self.output_fn("Cihaz profili bu oturumda kullanılamıyor.")
                else:
                    profile = self.device_profile_store.toggle_localhost()
                    state = "açık" if profile.localhost_enabled else "kapalı"
                    self.output_fn(f"Localhost erişimi {state}.")
                self._show_menu()
                continue

            self.output_fn("Geçersiz seçim. 1, 2, 3, 4 veya 0 yazmalısın.")

