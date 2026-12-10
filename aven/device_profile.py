"""Deterministic device defaults persisted separately from user preferences."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import json
import os
from pathlib import Path
import platform
import time


SCHEMA_VERSION = 1


@dataclass(frozen=True)
class DeviceProfile:
    platform: str
    machine: str
    cpu_cores: int
    tier: str
    search_max_results: int
    cache_age_seconds: int
    localhost_enabled: bool = True
    localhost_host: str = "127.0.0.1"
    localhost_port: int = 8765
    updated_at: float = 0.0

    def as_dict(self) -> dict[str, object]:
        return {"schema_version": SCHEMA_VERSION, **asdict(self)}


def _tier_for(cpu_cores: int) -> str:
    if cpu_cores < 4:
        return "low"
    if cpu_cores < 8:
        return "balanced"
    return "high"


def _defaults_for(cpu_cores: int) -> tuple[str, int, int]:
    tier = _tier_for(cpu_cores)
    values = {
        "low": (3, 12 * 60 * 60),
        "balanced": (5, 24 * 60 * 60),
        "high": (8, 48 * 60 * 60),
    }
    search_max_results, cache_age_seconds = values[tier]
    return tier, search_max_results, cache_age_seconds


class DeviceProfileStore:
    """Load or create a small profile without changing device system state."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def detect() -> DeviceProfile:
        cpu_cores = max(1, int(os.cpu_count() or 1))
        tier, search_max_results, cache_age_seconds = _defaults_for(cpu_cores)
        return DeviceProfile(
            platform=platform.system() or "unknown",
            machine=platform.machine() or "unknown",
            cpu_cores=cpu_cores,
            tier=tier,
            search_max_results=search_max_results,
            cache_age_seconds=cache_age_seconds,
            updated_at=time.time(),
        )

    @staticmethod
    def _from_payload(payload: object, detected: DeviceProfile) -> DeviceProfile:
        if not isinstance(payload, dict):
            return detected
        try:
            return DeviceProfile(
                platform=str(payload.get("platform", detected.platform)),
                machine=str(payload.get("machine", detected.machine)),
                cpu_cores=max(1, int(payload.get("cpu_cores", detected.cpu_cores))),
                tier=str(payload.get("tier", detected.tier)),
                search_max_results=max(
                    1,
                    int(payload.get("search_max_results", detected.search_max_results)),
                ),
                cache_age_seconds=max(
                    0,
                    int(payload.get("cache_age_seconds", detected.cache_age_seconds)),
                ),
                localhost_enabled=bool(
                    payload.get("localhost_enabled", detected.localhost_enabled)
                ),
                localhost_host=str(
                    payload.get("localhost_host", detected.localhost_host)
                ),
                localhost_port=max(
                    0,
                    min(65535, int(payload.get("localhost_port", detected.localhost_port))),
                ),
                updated_at=float(payload.get("updated_at", detected.updated_at)),
            )
        except (TypeError, ValueError):
            return detected

    def load_or_create(self) -> DeviceProfile:
        detected = self.detect()
        if self.path.exists():
            try:
                return self._from_payload(
                    json.loads(self.path.read_text(encoding="utf-8")), detected
                )
            except (OSError, json.JSONDecodeError):
                return detected
        return self.save(detected)

    def save(self, profile: DeviceProfile) -> DeviceProfile:
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(profile.as_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        temporary.replace(self.path)
        return profile

    def toggle_localhost(self) -> DeviceProfile:
        profile = self.load_or_create()
        return self.save(replace(profile, localhost_enabled=not profile.localhost_enabled))
