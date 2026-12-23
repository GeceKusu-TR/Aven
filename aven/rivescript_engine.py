"""Small, deterministic RiveScript runtime for Aven 9.0 Flash."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4
import warnings
from weakref import WeakKeyDictionary

from rivescript import RiveScript

from .session import SessionState
from .sources import normalize_text


_NO_MATCH = "__AVEN_NO_MATCH__"
_DEFAULT_TOPIC = "son konuşmamız"


class RiveScriptFastEngine:
    """Run local RiveScript rules with per-session variables and no model."""

    def __init__(self, rules_path: Path | None = None) -> None:
        self._bot = RiveScript(utf8=True, debug=False)
        self._bot.set_handler("python", None)
        source = (rules_path or self._default_rules_path()).read_text(encoding="utf-8")
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore",
                category=DeprecationWarning,
                module=r"rivescript\.parser",
            )
            self._bot.stream(source)
        self._bot.sort_replies()
        self._session_ids: WeakKeyDictionary[SessionState, str] = WeakKeyDictionary()
        self._reply_counts: WeakKeyDictionary[SessionState, int] = WeakKeyDictionary()

    @staticmethod
    def _default_rules_path() -> Path:
        return Path(__file__).resolve().parent.parent / "data" / "aven9_fast.rive"

    def reply(
        self,
        message: str,
        session: SessionState,
        *,
        display_name: str = "Dostum",
    ) -> str | None:
        user_id = self._session_ids.setdefault(session, uuid4().hex)
        self._bot.set_uservar(user_id, "name", display_name.strip()[:60] or "Dostum")
        self._bot.set_uservar(
            user_id,
            "last_topic",
            (session.last_topic or _DEFAULT_TOPIC).strip()[:120],
        )
        turn = self._reply_counts.get(session, 0)
        self._bot.set_uservar(user_id, "reply_variant", str(turn % 2))

        answer = self._bot.reply(user_id, normalize_text(message)).strip()
        self._reply_counts[session] = turn + 1
        if not answer or answer == _NO_MATCH or answer.startswith("ERR:"):
            return None
        return answer[:240]
