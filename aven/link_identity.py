"""Persistent, user-controlled identity and token for Aven Link."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import platform
import secrets
import uuid


@dataclass(frozen=True)
class LinkIdentity:
    path: Path
    device_id: str
    name: str
    token: str

    def safe_summary(self) -> str:
        return (
            "Aven Link\n"
            f"Ad: {self.name}\n"
            f"Cihaz kimliği: {self.device_id}\n"
            "Token: gizli (göstermek için `aven link-token --show`)"
        )


def _default_path() -> Path:
    configured = os.getenv("AVEN_LINK_IDENTITY")
    return Path(configured).expanduser() if configured else Path.home() / ".aven" / "link.json"


def _aven_name(value: str | None) -> str:
    candidate = (value or "").strip()
    if not candidate:
        candidate = "Aven PC" if platform.system().casefold() == "windows" else "Aven Telefon"
    if not candidate.casefold().startswith("aven"):
        candidate = f"Aven {candidate}"
    return candidate[:80]


def _read(path: Path) -> LinkIdentity | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    device_id = payload.get("device_id")
    token = payload.get("token")
    name = payload.get("name")
    if not all(isinstance(value, str) and value.strip() for value in (device_id, token, name)):
        return None
    return LinkIdentity(path, device_id.strip(), _aven_name(name), token.strip())


def _write(identity: LinkIdentity) -> None:
    identity.path.parent.mkdir(parents=True, exist_ok=True)
    identity.path.write_text(
        json.dumps(
            {
                "device_id": identity.device_id,
                "name": identity.name,
                "token": identity.token,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    try:
        identity.path.chmod(0o600)
    except OSError:
        pass


def load_or_create(
    path: Path | None = None,
    *,
    name: str | None = None,
) -> LinkIdentity:
    target = (path or _default_path()).expanduser()
    existing = _read(target)
    if existing is not None:
        return existing
    identity = LinkIdentity(
        path=target,
        device_id=uuid.uuid4().hex,
        name=_aven_name(name),
        token=secrets.token_urlsafe(32),
    )
    _write(identity)
    return identity
