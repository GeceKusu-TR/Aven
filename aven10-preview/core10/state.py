from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from threading import RLock
from typing import Callable

VERSION = 1
COMMAND_NAMES = ("help", "status", "new", "alias", "shizuku", "exec")
ALIAS_NAME = re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")


class StateError(Exception):
    pass


def default_state() -> dict:
    return {
        "schema": VERSION,
        "session": 1,
        "requests": 0,
        "aliases": {},
        "queue": {"pending": 0, "completed": 0},
    }


def _count(value: object) -> bool:
    return type(value) is int and value >= 0


def valid_alias(name: object, command: object) -> bool:
    return (
        isinstance(name, str)
        and ALIAS_NAME.fullmatch(name) is not None
        and name not in COMMAND_NAMES
        and isinstance(command, str)
        and command in {"/" + n for n in COMMAND_NAMES if n != "alias"}
    )


def validate(data: object) -> dict:
    if type(data) is not dict or set(data) != set(default_state()):
        raise StateError("ERR_STATE_SCHEMA")
    if type(data["schema"]) is not int or data["schema"] != VERSION:
        raise StateError("ERR_STATE_SCHEMA")
    if not _count(data["session"]) or data["session"] < 1:
        raise StateError("ERR_STATE_SCHEMA")
    if not _count(data["requests"]):
        raise StateError("ERR_STATE_SCHEMA")
    aliases = data["aliases"]
    if type(aliases) is not dict or any(
        not valid_alias(key, value) for key, value in aliases.items()
    ):
        raise StateError("ERR_STATE_SCHEMA")
    queue = data["queue"]
    if (
        type(queue) is not dict
        or set(queue) != {"pending", "completed"}
        or not all(_count(value) for value in queue.values())
    ):
        raise StateError("ERR_STATE_SCHEMA")
    return data


class StateStore:
    def __init__(self, directory: str | Path | None = None):
        self.directory = Path(directory if directory is not None else Path.home() / ".aven")
        self.path = self.directory / "state.json"
        self._lock = RLock()

    def _read(self) -> dict:
        try:
            with self.path.open("r", encoding="utf-8") as file:
                return validate(json.load(file))
        except FileNotFoundError:
            return default_state()
        except (ValueError, UnicodeError):
            raise StateError("ERR_STATE_SCHEMA") from None
        except OSError:
            raise StateError("ERR_STATE_IO") from None

    def read(self) -> dict:
        with self._lock:
            return self._read()

    def _save(self, data: dict) -> None:
        validate(data)
        temporary = None
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.directory,
                prefix=".state-", delete=False,
            ) as file:
                temporary = Path(file.name)
                json.dump(data, file, sort_keys=True, separators=(",", ":"))
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
        except OSError:
            raise StateError("ERR_STATE_IO") from None
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def update(self, change: Callable[[dict], None]) -> dict:
        with self._lock:
            data = self._read()
            change(data)
            self._save(data)
            return data

    def count_request(self) -> dict:
        def change(data: dict) -> None:
            data["requests"] += 1
        return self.update(change)

    def new_session(self) -> dict:
        def change(data: dict) -> None:
            data["session"] += 1
        return self.update(change)

    def set_alias(self, name: str, command: str) -> dict:
        if not valid_alias(name, command):
            raise StateError("ERR_INVALID_ALIAS")
        def change(data: dict) -> None:
            data["aliases"][name] = command
        return self.update(change)

    def remove_alias(self, name: str) -> dict:
        def change(data: dict) -> None:
            if name not in data["aliases"]:
                raise StateError("ERR_UNKNOWN_ALIAS")
            del data["aliases"][name]
        return self.update(change)
