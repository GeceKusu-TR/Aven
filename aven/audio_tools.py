"""Rootless audio controls backed by the Termux:API companion commands."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
from typing import Callable, Sequence

from .sources import normalize_text


CommandRunner = Callable[..., subprocess.CompletedProcess[str]]
CommandFinder = Callable[[str], str | None]

AUDIO_EXTENSIONS = frozenset(
    {".aac", ".flac", ".m4a", ".mp3", ".ogg", ".opus", ".wav"}
)
MAX_TRACKS = 50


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
        music_roots: Sequence[Path | str] | None = None,
    ) -> None:
        self._runner = runner or _run_command
        self._which = which or shutil.which
        roots = music_roots or (
            Path.home() / "storage" / "shared" / "Music",
            Path.home() / "storage" / "music",
            Path.home() / "Music",
            Path.cwd() / "music",
        )
        self._music_roots = self._unique_paths(roots)

    @staticmethod
    def _unique_paths(paths: Sequence[Path | str]) -> tuple[Path, ...]:
        unique: list[Path] = []
        seen: set[str] = set()
        for value in paths:
            path = Path(value).expanduser()
            key = str(path).casefold()
            if key not in seen:
                seen.add(key)
                unique.append(path)
        return tuple(unique)

    def _tracks(self) -> list[Path]:
        """Return a bounded, deterministic list of tracks in known music folders."""

        tracks: list[Path] = []
        seen: set[str] = set()
        for root in self._music_roots:
            if not root.is_dir():
                continue
            try:
                candidates = root.rglob("*")
                for path in candidates:
                    if len(tracks) >= MAX_TRACKS:
                        break
                    try:
                        is_track = (
                            path.is_file()
                            and path.suffix.casefold() in AUDIO_EXTENSIONS
                        )
                    except OSError:
                        continue
                    if not is_track:
                        continue
                    key = str(path.resolve(strict=False)).casefold()
                    if key in seen:
                        continue
                    seen.add(key)
                    tracks.append(path)
            except OSError:
                continue
        return sorted(
            tracks,
            key=lambda path: (path.name.casefold(), str(path).casefold()),
        )[:MAX_TRACKS]

    def list_tracks(self) -> str:
        tracks = self._tracks()
        if not tracks:
            return (
                "Müzik listesi boş. Müzik dosyalarını `~/storage/shared/Music` "
                "klasörüne koyup `termux-setup-storage` komutunu çalıştır."
            )

        lines = ["Müzik listesi:"]
        lines.extend(
            f"{index}. {track.name}" for index, track in enumerate(tracks, 1)
        )
        lines.append("Çalmak için: /müzik çal <numara>")
        return "\n".join(lines)

    def _resolve_track(self, value: str) -> Path | str | None:
        """Resolve a number, filename, or explicit path without shell parsing."""

        if value.isdecimal():
            tracks = self._tracks()
            index = int(value)
            if not 1 <= index <= len(tracks):
                return "Müzik numarası geçersiz. `şarkı çal` yazarak listeyi aç."
            return tracks[index - 1]

        tracks = self._tracks()
        lowered = value.casefold()
        for track in tracks:
            if track.name.casefold() == lowered:
                return track
        return Path(value).expanduser()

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
            return "varsayılan oynatıcı" if self._has("termux-open") else "eksik"
        result = self._run(["termux-media-player", "info"])
        if result is None or result.returncode != 0:
            return (
                "varsayılan oynatıcı"
                if self._has("termux-open")
                else "yardımcı uygulama/izin eksik"
            )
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
            return self.list_tracks()
        resolved = self._resolve_track(value)
        if isinstance(resolved, str):
            return resolved
        if resolved is None or not resolved.is_file():
            return f"Müzik dosyası bulunamadı: {resolved or value}"
        if not self._has("termux-media-player"):
            return self._open_with_builtin_player(resolved) or self._api_missing(
                "Müzik oynatma"
            )
        result = self._run(["termux-media-player", "play", str(resolved)])
        if result is not None and result.returncode == 0:
            return f"Müzik başladı: {resolved.name}"
        fallback = self._open_with_builtin_player(resolved)
        if fallback:
            return fallback
        return (
            "Müzik başlatılamadı. Termux:API yardımcı uygulamasını, izinleri "
            "ve dosya yolunu kontrol et."
        )

    def _open_with_builtin_player(self, path: Path) -> str | None:
        """Open a track with Android's default player without Termux:API."""

        if self._has("termux-open"):
            result = self._run(["termux-open", str(path)])
            if result is not None and result.returncode == 0:
                return f"Varsayılan Android müzik oynatıcısı açıldı: {path.name}"

        if self._has("am"):
            uri = path.resolve(strict=False).as_uri()
            result = self._run(
                [
                    "am",
                    "start",
                    "-a",
                    "android.intent.action.VIEW",
                    "-d",
                    uri,
                    "-t",
                    "audio/*",
                ]
            )
            if result is not None and result.returncode == 0:
                return f"Varsayılan Android müzik oynatıcısı açıldı: {path.name}"
        return None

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
        if action in {
            "liste",
            "list",
            "şarkı",
            "sarki",
            "müzik",
            "muzik",
            "çalan",
        }:
            return self.list_tracks()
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

        original = text.strip()
        normalized = normalize_text(original).rstrip("?!.,:;")
        if any(
            phrase in normalized
            for phrase in (
                "çalan şarkı",
                "çalan müzik",
                "hangi şarkı",
                "şarkı listesi",
                "müzik listesi",
            )
        ):
            return self.list_tracks()

        parts = original.split(maxsplit=2)
        if not parts:
            return self.status()
        first = normalize_text(parts[0])
        if len(parts) >= 2 and first in {
            "şarkı",
            "sarki",
            "müzik",
            "muzik",
            "müziği",
            "muzigi",
            "şarkıyı",
            "sarkiyi",
        }:
            action = normalize_text(parts[1])
            if action in {"çal", "cal", "oynat", "play", "aç", "ac"}:
                track = parts[2] if len(parts) == 3 else ""
                return self.action(f"çal {track}".strip())
            return self.action(" ".join(parts[1:]))

        remainder = " ".join(parts[1:]) if len(parts) > 1 else ""
        return self.action(remainder or "durum")
