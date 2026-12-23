"""Rootless Android helpers for the Termux edition of Aven."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import platform
import shutil
import subprocess
from typing import Callable, Mapping, Sequence

from .sources import normalize_text


CommandRunner = Callable[..., subprocess.CompletedProcess[str]]
CommandFinder = Callable[[str], str | None]


def _run_command(args: Sequence[str], **kwargs) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(args),
        text=True,
        capture_output=True,
        timeout=3,
        check=False,
        **kwargs,
    )


@dataclass(frozen=True)
class AndroidSetting:
    label: str
    intent: str


SETTINGS: Mapping[str, AndroidSetting] = {
    "wifi": AndroidSetting("Wi-Fi", "android.settings.WIFI_SETTINGS"),
    "bluetooth": AndroidSetting(
        "Bluetooth", "android.settings.BLUETOOTH_SETTINGS"
    ),
    "ses": AndroidSetting("Ses", "android.settings.SOUND_SETTINGS"),
    "ekran": AndroidSetting("Ekran", "android.settings.DISPLAY_SETTINGS"),
    "uygulamalar": AndroidSetting(
        "Uygulamalar", "android.settings.MANAGE_APPLICATIONS_SETTINGS"
    ),
    "pil": AndroidSetting(
        "Pil", "android.settings.BATTERY_SAVER_SETTINGS"
    ),
}


class AndroidTools:
    """Use only user-space commands; never assume root access."""

    TERMUX_API_COMMANDS = (
        "termux-battery-status",
        "termux-notification",
        "termux-vibrate",
        "termux-torch",
        "termux-clipboard-get",
        "termux-clipboard-set",
    )

    def __init__(
        self,
        *,
        runner: CommandRunner | None = None,
        which: CommandFinder | None = None,
        home: Path | None = None,
        power_supply_root: Path | None = None,
    ) -> None:
        self._runner = runner or _run_command
        self._which = which or shutil.which
        self._home = Path(home or Path.home())
        self._power_supply_root = Path(
            power_supply_root or "/sys/class/power_supply"
        )
        self._api_probe_ok: bool | None = None

    def _run(self, args: Sequence[str]) -> subprocess.CompletedProcess[str] | None:
        try:
            return self._runner(args)
        except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
            return None

    def _text(self, args: Sequence[str]) -> str:
        result = self._run(args)
        if result is None or result.returncode != 0:
            return ""
        return (result.stdout or "").strip()

    def _has(self, command: str) -> bool:
        try:
            return bool(self._which(command))
        except OSError:
            return False

    @staticmethod
    def _read_file(path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeError):
            return ""

    def _native_battery(self) -> str | None:
        """Read Android's exposed battery files without a helper APK."""

        try:
            supplies = sorted(path for path in self._power_supply_root.iterdir())
        except OSError:
            return None

        battery_supplies: list[Path] = []
        for supply in supplies:
            if not supply.is_dir():
                continue
            supply_type = self._read_file(supply / "type").casefold()
            name = supply.name.casefold()
            if supply_type == "battery" or "battery" in name or name.startswith("bat"):
                battery_supplies.append(supply)

        for battery in battery_supplies:
            raw_capacity = self._read_file(battery / "capacity")
            try:
                capacity = int(raw_capacity)
            except ValueError:
                continue
            if not 0 <= capacity <= 100:
                continue

            state = normalize_text(self._read_file(battery / "status"))
            state_labels = {
                "charging": "şarj oluyor",
                "discharging": "kullanılıyor",
                "full": "dolu",
                "not charging": "şarj edilmiyor",
            }
            label = state_labels.get(state, state or "durum bilinmiyor")
            return f"%{capacity} ({label})"

        return None

    def _battery(self) -> str:
        if self._has("termux-battery-status"):
            result = self._run(["termux-battery-status"])
            raw = ""
            if result is not None and result.returncode == 0:
                raw = (result.stdout or "").strip()
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                payload = {}
            if isinstance(payload, dict):
                percentage = payload.get("percentage")
                state = str(payload.get("status", "")).strip().lower()
                if isinstance(percentage, int | float):
                    label = {
                        "charging": "şarj oluyor",
                        "discharging": "kullanılıyor",
                        "full": "dolu",
                    }.get(state, state or "durum bilinmiyor")
                    self._api_probe_ok = True
                    return f"%{percentage} ({label})"
            self._api_probe_ok = False
        else:
            self._api_probe_ok = False

        native = self._native_battery()
        return native or "erişim için Termux:API uygulaması gerekli"

    def battery(self) -> str:
        return f"Pil: {self._battery()}"

    def device_name(self) -> str:
        """Return a display-only device name without requiring root or Termux:API."""

        model = " ".join(self._text(["getprop", "ro.product.model"]).split())
        return (model[:80] if model else (platform.node() or "yerel cihaz"))

    def capabilities(self) -> str:
        checks = (
            ("Bildirim", "termux-notification"),
            ("Titreşim", "termux-vibrate"),
            ("Fener", "termux-torch"),
            ("Pano", "termux-clipboard-get"),
            ("Pil", "termux-battery-status"),
        )
        native_battery_ready = self._native_battery() is not None
        lines = ["Android yetenekleri (root gerekmez):"]
        for label, command in checks:
            ready = self._has(command)
            if command == "termux-battery-status" and not ready:
                state = "yerleşik" if native_battery_ready else "eksik"
            else:
                state = "hazır" if ready else "eksik"
            lines.append(f"{label}: {state}")
        return "\n".join(lines)

    def _api_status(self) -> str:
        available = sum(1 for command in self.TERMUX_API_COMMANDS if self._has(command))
        total = len(self.TERMUX_API_COMMANDS)
        if available == 0:
            return "kurulu değil"
        if self._api_probe_ok is False:
            return "yanıt vermiyor"
        if available == total:
            return "hazır"
        return f"kısmi ({available}/{total})"

    def status(self) -> str:
        model = self._text(["getprop", "ro.product.model"]) or platform.node()
        android = self._text(["getprop", "ro.build.version.release"]) or "bilinmiyor"
        try:
            usage = shutil.disk_usage(self._home)
            used = usage.total - usage.free
            storage = f"{used / (1024**3):.1f} / {usage.total / (1024**3):.1f} GB"
        except OSError:
            storage = "bilinmiyor"

        return "\n".join(
            (
                "Aven cihaz durumu (Root gerekmez)",
                f"Model: {model}",
                f"Android: {android}",
                self.battery(),
                f"Depolama: {storage}",
                f"Termux:API: {self._api_status()}",
            )
        )

    def open_setting(self, target: str) -> str:
        key = normalize_text(target).split(maxsplit=1)[0] if target.strip() else ""
        setting = SETTINGS.get(key)
        if setting is None:
            return "Açılabilir ayarlar: wifi, bluetooth, ses, ekran, uygulamalar, pil"
        result = self._run(["am", "start", "-a", setting.intent])
        if result is None or result.returncode != 0:
            return f"{setting.label} ayarları açılamadı; bu Termux ortamında am erişimi yok."
        return f"{setting.label} ayarları açılıyor."

    @staticmethod
    def help_text() -> str:
        return (
            "Root gerektirmeyen telefon işlemleri:\n"
            "/cihaz                 cihaz, pil ve Termux:API durumu\n"
            "/pil                   pil durumunu göster\n"
            "/cihaz wifi            Wi-Fi ayarlarını aç\n"
            "/cihaz ekran           ekran ayarlarını aç\n"
            "/android bildirim <metin>  bildirim gönder\n"
            "/android titre         telefonu kısa titreştir\n"
            "/android fener aç|kapat feneri değiştir\n"
            "/android pano          panodaki metni oku\n"
            "/android panoya <metin> panoya metin yaz\n"
            "/android api           Termux:API kurulum bilgisini göster\n"
            "Bildirim, titreşim, fener ve pano için Termux:API uygulaması gerekir."
        )

    def action(self, args: str) -> str:
        parts = args.strip().split(maxsplit=1)
        action = normalize_text(parts[0]) if parts else ""
        value = parts[1].strip() if len(parts) == 2 else ""

        if action in {"yardım", "help", "durum", "status", "yetkinlik", "capabilities", ""}:
            if action in {"yetkinlik", "capabilities"}:
                return self.capabilities()
            return self.help_text() if action in {"yardım", "help", ""} else self.status()

        if action in SETTINGS:
            return self.open_setting(action)

        if action in {"api", "termux-api"}:
            return (
                "Aven 9.0 Flash kurulumu `termux-api` komut paketini otomatik kurar. "
                "Komutlar hâlâ eksikse `pkg install termux-api` çalıştır. "
                "Android Termux:API yardımcı uygulaması ayrıca, Termux ile aynı "
                "kaynaktan kurulmalı ve izinleri verilmelidir."
            )

        if action in {"bildirim", "notification"}:
            if not value:
                return "Bildirim metni eksik. Örnek: /android bildirim Günaydın"
            if not self._has("termux-notification"):
                return "Bildirim için Termux:API kurulu değil."
            result = self._run(
                ["termux-notification", "--title", "Aven", "--content", value]
            )
            return "Bildirim gönderildi." if result and result.returncode == 0 else "Bildirim gönderilemedi."

        if action in {"titre", "titresim", "titreşim", "vibrate"}:
            if not self._has("termux-vibrate"):
                return "Titreşim için Termux:API kurulu değil."
            result = self._run(["termux-vibrate", "-d", "150"])
            return "Telefon titreştirildi." if result and result.returncode == 0 else "Titreşim çalıştırılamadı."

        if action in {"fener", "torch"}:
            state = normalize_text(value)
            if state not in {"aç", "ac", "kapat", "on", "off"}:
                return "Fener için aç veya kapat yazmalısın."
            if not self._has("termux-torch"):
                return "Fener için Termux:API kurulu değil."
            target = "on" if state in {"aç", "ac", "on"} else "off"
            result = self._run(["termux-torch", target])
            return "Fener açıldı." if target == "on" and result and result.returncode == 0 else (
                "Fener kapatıldı." if target == "off" and result and result.returncode == 0 else "Fener değiştirilemedi."
            )

        if action in {"pano", "clipboard"}:
            if not self._has("termux-clipboard-get"):
                return "Pano için Termux:API kurulu değil."
            return f"Pano: {self._text(['termux-clipboard-get']) or '(boş)'}"

        if action in {"panoya", "clipboard-set"}:
            if not value:
                return "Panoya yazılacak metin eksik."
            if not self._has("termux-clipboard-set"):
                return "Pano için Termux:API kurulu değil."
            result = self._run(["termux-clipboard-set", value])
            return "Metin panoya kopyalandı." if result and result.returncode == 0 else "Metin panoya yazılamadı."

        return self.help_text()
