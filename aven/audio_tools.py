"""Rootless audio controls backed by the Termux:API companion commands."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
from typing import Callable, Sequence

from .sources import normalize_text


CommandRunner = Callable[..., subprocess.CompletedProcess[str]]
CommandFinder = Callable[[str], str | None]


def _run_command(args: Sequence[str], **kwargs) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(args),
        text=True,
        capture_output=True,
        timeout=kwargs.pop("timeout", 8),
        check=False,
        **kwargs,
    )


class AudioTools:
    """Play local tracks and speak text without shell interpolation."""

    def __init__(
        self,
        *,
        runner: CommandRunner | None = None,
        which: CommandFinder | None = None,
    ) -> None:
        self._runner = runner or _run_command
        self._which = which or shutil.which

    def _run(
        self, args: Sequence[str], *, timeout: int = 8
    ) -> subprocess.CompletedProcess[str] | None:
        try:
            return self._runner(args, timeout=timeout)
        except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
            return None

    def _has(self, command: str) -> bool:
        try:
            return bool(self._which(command))
        except OSError:
            return False

    @staticmethod
    def _api_missing(feature: str) -> str:
        return (
            f"{feature} kullanılamıyor. `termux-api` paketi ve Termux:API "
            "yardımcı uygulaması aynı kaynaktan kurulmalı; uygulamaya izin verilmelidir."
        )

    def _media_player_state(self) -> str:
        if not self._has("termux-media-player"):
            return "eksik"
        result = self._run(["termux-media-player", "info"])
        if result is None or result.returncode != 0:
            return "yardımcı uygulama/izin eksik"
        return "hazır"

    def status(self) -> str:
        checks = (
            ("Müzik oynatıcı", "termux-media-player"),
            ("Ses seviyesi", "termux-volume"),
            ("Metin seslendirme", "termux-tts-speak"),
            ("Mikrofon", "termux-speech-to-text"),
        )
        lines = ["Aven ses durumu (Termux:API):"]
        for label, command in checks:
            if command == "termux-media-player":
                state = self._media_player_state()
            else:
                state = "hazır" if self._has(command) else "eksik"
            lines.append(f"{label}: {state}")
        return "\n".join(lines)

    def play(self, track: str) -> str:
        value = track.strip()
        if not value:
            return "Çalınacak yerel müzik dosyasını yazmalısın."
        if not self._has("termux-media-player"):
            return self._api_missing("Müzik oynatma")
        path = Path(value).expanduser()
        if not path.is_file():
            return f"Müzik dosyası bulunamadı: {path}"
        result = self._run(["termux-media-player", "play", str(path)])
        if result is not None and result.returncode == 0:
            return f"Müzik başladı: {path.name}"
        return (
            "Müzik başlatılamadı. Termux:API yardımcı uygulamasını, izinleri "
            "ve dosya yolunu kontrol et."
        )

    def _player_action(self, action: str, message: str) -> str:
        if not self._has("termux-media-player"):
            return self._api_missing("Müzik kontrolü")
        result = self._run(["termux-media-player", action])
        if result is None or result.returncode != 0:
            return f"Müzik işlemi yapılamadı: {message}."
        return f"Müzik {message}."

    def volume(self, value: str) -> str:
        try:
            level = int(value.strip())
        except ValueError:
            return "Ses seviyesi 0 ile 100 arasında bir sayı olmalı."
        if not 0 <= level <= 100:
            return "Ses seviyesi 0 ile 100 arasında olmalı."
        if not self._has("termux-volume"):
            return self._api_missing("Ses seviyesi")
        result = self._run(["termux-volume", "music", str(level)])
        if result is None or result.returncode != 0:
            return "Ses seviyesi değiştirilemedi."
        return f"Müzik sesi %{level} olarak ayarlandı."

    def speak(self, text: str) -> str:
        value = text.strip()
        if not value:
            return "Seslendirilecek metni yazmalısın."
        if not self._has("termux-tts-speak"):
            return self._api_missing("Metin seslendirme")
        result = self._run(
            [
                "termux-tts-speak",
                "-l",
                "tr-TR",
                "-s",
                "MUSIC",
                value[:2000],
            ],
            timeout=20,
        )
        if result is not None and result.returncode == 0:
            return "Metin seslendirildi."
        return "Metin seslendirilemedi. Android konuşma motorunu kontrol et."

    def listen(self) -> str:
        if not self._has("termux-speech-to-text"):
            return self._api_missing("Konuşma tanıma")
        result = self._run(["termux-speech-to-text"], timeout=30)
        if result is None or result.returncode != 0:
            return "Mikrofon dinlemesi başlatılamadı."
        text = (result.stdout or "").strip()
        return f"Duyduğum: {text}" if text else "Ses algılanmadı."

    def action(self, args: str) -> str:
        parts = args.strip().split(maxsplit=1)
        action = normalize_text(parts[0]) if parts else ""
        value = parts[1].strip() if len(parts) == 2 else ""

        if action in {"", "durum", "status"}:
            return self.status()
        if action in {"çal", "cal", "oynat", "play", "aç", "ac"}:
            return self.play(value)
        if action in {"dur", "duraklat", "pause"}:
            return self._player_action("pause", "duraklatıldı")
        if action in {"devam", "sürdür", "surdur", "resume"}:
            return self._player_action("play", "devam etti")
        if action in {"durdur", "stop"}:
            return self._player_action("stop", "durduruldu")
        if action in {"bilgi", "info"}:
            if not self._has("termux-media-player"):
                return self._api_missing("Müzik bilgisi")
            result = self._run(["termux-media-player", "info"])
            text = (result.stdout or "").strip() if result else ""
            return text or "Müzik bilgisi alınamadı."
        if action in {"ses", "volume", "seviye"}:
            return self.volume(value)
        if action in {"söyle", "soyle", "konuş", "konus", "tts"}:
            return self.speak(value)
        if action in {"dinle", "listen", "mikrofon"}:
            return self.listen()
        return (
            "Ses komutları: durum, çal/aç <dosya>, dur/duraklat, devam, durdur, "
            "bilgi, ses <0-100>, söyle <metin>, dinle"
        )

    def natural_action(self, text: str) -> str:
        """Handle simple natural music phrases without sending them to the web."""

        parts = text.strip().split(maxsplit=1)
        if not parts:
            return self.status()
        remainder = parts[1] if len(parts) == 2 else ""
        return self.action(remainder or "durum")
