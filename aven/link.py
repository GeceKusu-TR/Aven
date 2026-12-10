"""Bounded in-memory registry for Aven Link companion devices."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping, Sequence
import threading
import time
import uuid


PROTOCOL_VERSION = 1
MAX_DEVICE_ID = 128
MAX_DEVICE_NAME = 80
MAX_CAPABILITIES = 24
MAX_COMMAND_ARG = 200
MAX_MEDIA_TEXT = 200
ALLOWED_MEDIA_ACTIONS = frozenset(
    {"play", "pause", "resume", "stop", "next", "previous"}
)


class LinkError(ValueError):
    """Raised when a companion sends an invalid link payload."""


def _required_text(value: object, label: str, limit: int) -> str:
    if not isinstance(value, str):
        raise LinkError(f"{label} metin olmalı.")
    clean = value.strip()
    if not clean:
        raise LinkError(f"{label} boş bırakılamaz.")
    if len(clean) > limit:
        raise LinkError(f"{label} çok uzun.")
    return clean


def _bounded_int(
    value: object,
    label: str,
    *,
    minimum: int = 0,
    maximum: int = 2**63 - 1,
) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise LinkError(f"{label} sayı olmalı.")
    if not minimum <= value <= maximum:
        raise LinkError(f"{label} sınır dışında.")
    return value


class LinkRegistry:
    """Keep paired-device state and allowlisted media commands in memory."""

    def __init__(self, *, clock: Callable[[], float] | None = None) -> None:
        self._clock = clock or time.time
        self._devices: dict[str, dict[str, object]] = {}
        self._commands: dict[str, deque[dict[str, object]]] = {}
        self._lock = threading.RLock()

    @staticmethod
    def _display_name(value: object) -> str:
        name = _required_text(value, "Cihaz adı", MAX_DEVICE_NAME)
        if not name.casefold().startswith("aven"):
            name = f"Aven {name}"
        return name[:MAX_DEVICE_NAME]

    @staticmethod
    def _capabilities(value: object) -> list[str]:
        if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
            raise LinkError("Yetenekler liste olmalı.")
        result: list[str] = []
        seen: set[str] = set()
        for item in value[:MAX_CAPABILITIES]:
            capability = _required_text(item, "Yetenek", 40).casefold()
            if capability not in seen:
                seen.add(capability)
                result.append(capability)
        return result

    @staticmethod
    def _media_snapshot(value: object) -> dict[str, object]:
        if not isinstance(value, Mapping):
            raise LinkError("Medya durumu nesne olmalı.")
        result: dict[str, object] = {}
        state = value.get("state")
        if state is not None:
            result["state"] = _required_text(state, "Medya durumu", 24).casefold()
        for key in ("title", "artist"):
            item = value.get(key)
            if item is not None:
                result[key] = _required_text(item, key, MAX_MEDIA_TEXT)
        for key in ("duration_ms", "position_ms"):
            item = value.get(key)
            if item is not None:
                result[key] = _bounded_int(item, key, maximum=7 * 24 * 60 * 60 * 1000)
        return result

    @classmethod
    def _status(cls, payload: Mapping[str, object]) -> dict[str, object]:
        result: dict[str, object] = {}
        if "battery_percent" in payload:
            result["battery_percent"] = _bounded_int(
                payload["battery_percent"],
                "Pil yüzdesi",
                maximum=100,
            )
        if "charging" in payload:
            if not isinstance(payload["charging"], bool):
                raise LinkError("Şarj durumu doğru/yanlış olmalı.")
            result["charging"] = payload["charging"]
        for key in ("ram_total_bytes", "ram_available_bytes"):
            if key in payload:
                result[key] = _bounded_int(payload[key], key)
        if "media" in payload:
            result["media"] = cls._media_snapshot(payload["media"])
        return result

    @staticmethod
    def _public_device(device: Mapping[str, object]) -> dict[str, object]:
        return {
            key: value
            for key, value in device.items()
            if key != "updated_at"
        }

    def register(
        self,
        device_id: str,
        name: str,
        capabilities: Sequence[str],
    ) -> dict[str, object]:
        clean_id = _required_text(device_id, "Cihaz kimliği", MAX_DEVICE_ID)
        clean_name = self._display_name(name)
        clean_capabilities = self._capabilities(capabilities)
        now = self._clock()
        with self._lock:
            previous = self._devices.get(clean_id, {})
            device: dict[str, object] = {
                "device_id": clean_id,
                "name": clean_name,
                "capabilities": clean_capabilities,
                "last_seen": now,
                "updated_at": now,
            }
            for key in (
                "battery_percent",
                "charging",
                "ram_total_bytes",
                "ram_available_bytes",
                "media",
            ):
                if key in previous:
                    device[key] = previous[key]
            self._devices[clean_id] = device
            self._commands.setdefault(clean_id, deque())
            return self._public_device(device)

    def update_status(
        self, device_id: str, payload: Mapping[str, object]
    ) -> dict[str, object]:
        clean_id = _required_text(device_id, "Cihaz kimliği", MAX_DEVICE_ID)
        if not isinstance(payload, Mapping):
            raise LinkError("Durum nesne olmalı.")
        status = self._status(payload)
        now = self._clock()
        with self._lock:
            if clean_id not in self._devices:
                raise LinkError("Cihaz önce kaydedilmeli.")
            self._devices[clean_id].update(status)
            self._devices[clean_id]["last_seen"] = now
            self._devices[clean_id]["updated_at"] = now
            return self._public_device(self._devices[clean_id])

    def snapshot(self, device_id: str | None = None) -> dict[str, object]:
        with self._lock:
            devices = list(self._devices.values())
            if device_id is not None:
                devices = [device for device in devices if device["device_id"] == device_id]
            return {
                "protocol": PROTOCOL_VERSION,
                "devices": [self._public_device(device) for device in devices],
            }

    def queue_command(
        self,
        device_id: str,
        action: str,
        args: str = "",
    ) -> dict[str, object]:
        clean_id = _required_text(device_id, "Cihaz kimliği", MAX_DEVICE_ID)
        clean_action = _required_text(action, "Medya komutu", 24).casefold()
        if clean_action not in ALLOWED_MEDIA_ACTIONS:
            raise LinkError("Medya komutu desteklenmiyor.")
        if not isinstance(args, str):
            raise LinkError("Medya komutu metin olmalı.")
        clean_args = args.strip()
        if len(clean_args) > MAX_COMMAND_ARG:
            raise LinkError("Medya komutu çok uzun.")
        command = {
            "command_id": uuid.uuid4().hex,
            "action": clean_action,
            "args": clean_args,
            "created_at": self._clock(),
        }
        with self._lock:
            if clean_id not in self._devices:
                raise LinkError("Cihaz kayıtlı değil.")
            self._commands.setdefault(clean_id, deque()).append(command)
        return dict(command)

    def commands(self, device_id: str) -> list[dict[str, object]]:
        clean_id = _required_text(device_id, "Cihaz kimliği", MAX_DEVICE_ID)
        with self._lock:
            if clean_id not in self._devices:
                raise LinkError("Cihaz kayıtlı değil.")
            return [dict(command) for command in self._commands[clean_id]]

    def acknowledge(
        self, device_id: str, command_id: str, *, ok: bool
    ) -> dict[str, object]:
        clean_id = _required_text(device_id, "Cihaz kimliği", MAX_DEVICE_ID)
        clean_command_id = _required_text(command_id, "Komut kimliği", 64)
        with self._lock:
            queue = self._commands.get(clean_id)
            if queue is None:
                raise LinkError("Cihaz kayıtlı değil.")
            remaining = deque(
                command
                for command in queue
                if command["command_id"] != clean_command_id
            )
            accepted = len(remaining) != len(queue)
            self._commands[clean_id] = remaining
        return {"command_id": clean_command_id, "accepted": accepted, "ok": bool(ok)}
