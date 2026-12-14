"""Safe, declarative profile sync for Aven devices.

The GitHub profile can change presentation and feature labels, but it is never
treated as executable configuration. Installation, authentication, paths,
network binding, and safety policy remain local-only decisions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import time
from typing import Any, Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


DEFAULT_REMOTE_PROFILE_URL = (
    "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/"
    "data/remote_profile.json"
)
SCHEMA_VERSION = 1
SYNC_INTERVAL_SECONDS = 15 * 60
ALLOWED_SOURCE_HOSTS = frozenset({"raw.githubusercontent.com", "github.com"})
ALLOWED_FEATURES = frozenset(
    {"web_search", "netops", "voice", "music", "training", "localhost_ui"}
)
SAFE_FIELDS = frozenset(
    {"engine_name", "assistant_label", "language", "tone", "features"}
)
PROTECTED_FIELDS = frozenset(
    {
        "repository_url",
        "update_url",
        "update_command",
        "install_command",
        "shell",
        "allow_shell",
        "token",
        "auth",
        "data_path",
        "memory_path",
        "server_host",
        "server_port",
        "package_dependencies",
        "guardrails",
        "plugins_path",
    }
)
_DISPLAY_RE = re.compile(r"^[\w .+\-çğıöşüÇĞİÖŞÜ]{1,48}$", re.UNICODE)


class RemoteProfileError(ValueError):
    """Raised when a remote profile is malformed or unsafe."""


def _clean_display(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise RemoteProfileError(f"{field_name} metin olmalı.")
    clean = " ".join(value.split()).strip()
    if not clean or not _DISPLAY_RE.fullmatch(clean):
        raise RemoteProfileError(f"{field_name} geçersiz karakter içeriyor.")
    return clean


def _clean_language(value: object) -> str:
    if not isinstance(value, str) or value not in {"tr", "en"}:
        raise RemoteProfileError("Dil yalnızca 'tr' veya 'en' olabilir.")
    return value


def _clean_tone(value: object) -> str:
    if not isinstance(value, str):
        raise RemoteProfileError("Ton metin olmalı.")
    clean = " ".join(value.split()).strip()
    if not clean or len(clean) > 32 or not _DISPLAY_RE.fullmatch(clean):
        raise RemoteProfileError("Ton geçersiz.")
    return clean


def _clean_features(value: object) -> dict[str, bool]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise RemoteProfileError("Özellikler nesne olmalı.")
    features: dict[str, bool] = {}
    for key, enabled in value.items():
        if key not in ALLOWED_FEATURES:
            raise RemoteProfileError(f"Uzaktan özellik desteklenmiyor: {key}")
        if not isinstance(enabled, bool):
            raise RemoteProfileError(f"Özellik değeri doğru/yanlış olmalı: {key}")
        features[str(key)] = enabled
    return features


@dataclass(frozen=True)
class RemoteProfile:
    """The only settings that GitHub may publish for a running device."""

    schema: int = SCHEMA_VERSION
    profile_version: str = "1"
    engine_name: str = "Aven"
    assistant_label: str = "Aven"
    language: str = "tr"
    tone: str = "samimi"
    features: dict[str, bool] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "profile_version": self.profile_version,
            "engine_name": self.engine_name,
            "assistant_label": self.assistant_label,
            "language": self.language,
            "tone": self.tone,
            "features": dict(self.features),
        }


@dataclass(frozen=True)
class RemoteProfileState:
    enabled: bool = False
    source_url: str = DEFAULT_REMOTE_PROFILE_URL
    active: RemoteProfile = field(default_factory=RemoteProfile)
    synced_at: float = 0.0
    blocked_fields: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "source_url": self.source_url,
            "active": self.active.as_dict(),
            "synced_at": self.synced_at,
            "blocked_fields": list(self.blocked_fields),
        }


@dataclass(frozen=True)
class RemoteProfileResult:
    ok: bool
    changed: bool
    message: str
    state: RemoteProfileState


def _profile_payload(payload: Mapping[str, Any]) -> tuple[Mapping[str, Any], list[str]]:
    """Accept a flat manifest or a manifest with a ``profile`` object."""

    blocked: list[str] = []
    raw_profile = payload.get("profile", payload)
    if not isinstance(raw_profile, Mapping):
        raise RemoteProfileError("Profil nesnesi gerekli.")

    metadata = {"schema", "profile_version", "generated_at", "profile"}
    for key in payload:
        if key not in metadata and key not in SAFE_FIELDS:
            blocked.append(str(key))
    for key in raw_profile:
        if key not in SAFE_FIELDS and key not in {
            "schema",
            "profile_version",
            "generated_at",
        }:
            blocked.append(str(key))

    critical = payload.get("critical")
    if isinstance(critical, Mapping):
        blocked.extend(f"critical.{key}" for key in critical)
    return raw_profile, sorted(set(blocked))


def parse_remote_profile(payload: object) -> tuple[RemoteProfile, tuple[str, ...]]:
    if not isinstance(payload, Mapping):
        raise RemoteProfileError("GitHub profili JSON nesnesi olmalı.")

    schema = payload.get("schema", SCHEMA_VERSION)
    if schema != SCHEMA_VERSION:
        raise RemoteProfileError("Desteklenmeyen profil şeması.")
    profile_values, blocked = _profile_payload(payload)
    profile_version = payload.get("profile_version", "1")
    if not isinstance(profile_version, str) or not profile_version.strip():
        raise RemoteProfileError("Profil sürümü geçersiz.")

    profile = RemoteProfile(
        schema=SCHEMA_VERSION,
        profile_version=profile_version.strip()[:32],
        engine_name=_clean_display(profile_values.get("engine_name", "Aven"), "Motor adı"),
        assistant_label=_clean_display(
            profile_values.get("assistant_label", "Aven"), "Asistan adı"
        ),
        language=_clean_language(profile_values.get("language", "tr")),
        tone=_clean_tone(profile_values.get("tone", "samimi")),
        features=_clean_features(profile_values.get("features", {})),
    )
    return profile, tuple(blocked)


def _allowed_source(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname in ALLOWED_SOURCE_HOSTS


def _fetch_json(url: str) -> object:
    request = Request(url, headers={"User-Agent": "Aven-Profile-Sync/1"})
    with urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


class RemoteProfileStore:
    """Persist local approval while keeping remote values declarative."""

    def __init__(
        self,
        path: Path | None = None,
        *,
        default_url: str | None = None,
        fetcher: Callable[[str], object] | None = None,
    ) -> None:
        self.path = Path(path or Path.home() / ".aven" / "remote_profile_state.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.default_url = default_url or os.getenv(
            "AVEN_REMOTE_PROFILE_URL", DEFAULT_REMOTE_PROFILE_URL
        )
        self.fetcher = fetcher or _fetch_json

    def load(self) -> RemoteProfileState:
        if not self.path.exists():
            return RemoteProfileState(source_url=self.default_url)
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(payload, Mapping):
                return RemoteProfileState(source_url=self.default_url)
            active, blocked = parse_remote_profile(payload.get("active", {}))
            return RemoteProfileState(
                enabled=bool(payload.get("enabled", False)),
                source_url=str(payload.get("source_url", self.default_url)),
                active=active,
                synced_at=float(payload.get("synced_at", 0.0)),
                blocked_fields=tuple(payload.get("blocked_fields", blocked)),
            )
        except (OSError, TypeError, ValueError, json.JSONDecodeError):
            return RemoteProfileState(source_url=self.default_url)

    def save(self, state: RemoteProfileState) -> RemoteProfileState:
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(state.as_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        temporary.replace(self.path)
        return state

    def set_enabled(self, enabled: bool) -> RemoteProfileState:
        state = self.load()
        return self.save(
            RemoteProfileState(
                enabled=enabled,
                source_url=state.source_url,
                active=state.active,
                synced_at=state.synced_at,
                blocked_fields=state.blocked_fields,
            )
        )

    def status(self) -> str:
        state = self.load()
        enabled = "açık" if state.enabled else "kapalı"
        blocked = ", ".join(state.blocked_fields) if state.blocked_fields else "yok"
        return (
            "GitHub profil senkronizasyonu: "
            f"{enabled}\n"
            f"Kaynak: {state.source_url}\n"
            f"Motor adı: {state.active.engine_name}\n"
            f"Profil sürümü: {state.active.profile_version}\n"
            f"Engellenen kritik alanlar: {blocked}"
        )

    def sync(self, *, force: bool = False) -> RemoteProfileResult:
        state = self.load()
        if not state.enabled:
            return RemoteProfileResult(
                ok=False,
                changed=False,
                message="GitHub profil senkronizasyonu kapalı. `/githubprofil aç` yaz.",
                state=state,
            )
        if not _allowed_source(state.source_url):
            return RemoteProfileResult(
                ok=False,
                changed=False,
                message="Profil kaynağı yalnızca izinli HTTPS GitHub adresi olabilir.",
                state=state,
            )
        try:
            payload = self.fetcher(state.source_url)
            profile, blocked = parse_remote_profile(payload)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, TypeError) as exc:
            return RemoteProfileResult(
                ok=False,
                changed=False,
                message=f"GitHub profili alınamadı: {exc}",
                state=state,
            )

        if not force and state.synced_at and time.time() - state.synced_at < 2:
            return RemoteProfileResult(
                ok=True,
                changed=False,
                message="GitHub profili kısa süre önce denetlendi.",
                state=state,
            )
        changed = profile != state.active or blocked != state.blocked_fields
        updated = RemoteProfileState(
            enabled=True,
            source_url=state.source_url,
            active=profile,
            synced_at=time.time(),
            blocked_fields=blocked,
        )
        self.save(updated)
        message = (
            f"GitHub profili uygulandı: {profile.engine_name}."
            if changed
            else "GitHub profili güncel."
        )
        if blocked:
            message += " Kritik alanlar yerelde korundu: " + ", ".join(blocked) + "."
        return RemoteProfileResult(ok=True, changed=changed, message=message, state=updated)

    def sync_if_due(self) -> RemoteProfileResult | None:
        state = self.load()
        if not state.enabled or (
            state.synced_at and time.time() - state.synced_at < SYNC_INTERVAL_SECONDS
        ):
            return None
        return self.sync(force=True)
