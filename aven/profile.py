"""Local user profile and deterministic personalized responses."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re

from .sources import normalize_text


def normalize_trigger(text: str) -> str:
    normalized = normalize_text(text).rstrip("?!.,:;")
    return re.sub(r"[^\wçğıöşü\s]", "", normalized).strip()


@dataclass
class UserProfile:
    name: str = ""
    tone: str = "samimi"
    custom_replies: dict[str, str] = field(default_factory=dict)
    engine_name: str = ""
    assistant_label: str = ""


class ProfileStore:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> UserProfile:
        if not self.path.exists():
            return UserProfile()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return UserProfile()
        if not isinstance(data, dict):
            return UserProfile()
        replies = data.get("custom_replies", {})
        if not isinstance(replies, dict):
            replies = {}
        return UserProfile(
            name=str(data.get("name", "")).strip(),
            tone=str(data.get("tone", "samimi")).strip() or "samimi",
            custom_replies={
                normalize_trigger(str(key)): str(value)
                for key, value in replies.items()
                if normalize_trigger(str(key)) and str(value).strip()
            },
            engine_name=str(data.get("engine_name", "")).strip(),
            assistant_label=str(data.get("assistant_label", "")).strip(),
        )

    def save(self, profile: UserProfile) -> None:
        self.path.write_text(
            json.dumps(
                {
                    "name": profile.name.strip(),
                    "tone": profile.tone,
                    "custom_replies": profile.custom_replies,
                    "engine_name": profile.engine_name.strip(),
                    "assistant_label": profile.assistant_label.strip(),
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )


class PersonalResponseEngine:
    def __init__(self, profile: UserProfile) -> None:
        self.profile = profile

    @property
    def display_name(self) -> str:
        return self.profile.name.strip() or "arkadaşım"

    def _render(self, template: str) -> str:
        return template.replace("{ad}", self.display_name)

    def custom_reply(self, text: str) -> str | None:
        template = self.profile.custom_replies.get(normalize_trigger(text))
        return self._render(template) if template else None

    @staticmethod
    def extract_name(text: str) -> str | None:
        match = re.match(
            r"^\s*(?:benim\s+)?ad[ıi]m\s+(.+?)\s*[.!?]?\s*$",
            text,
            flags=re.IGNORECASE,
        )
        if not match:
            return None
        name = match.group(1).strip(" .,!?:;")
        return name[:80] or None

    @staticmethod
    def extract_reaction_instruction(text: str) -> tuple[str, str] | None:
        match = re.match(
            r"^\s*(.+?)\s+(?:deyince|dediğimde|olunca)\s+(.+?)\s+de\s*[.!?]?\s*$",
            text,
            flags=re.IGNORECASE,
        )
        if not match:
            return None
        trigger = normalize_trigger(match.group(1))
        reply = match.group(2).strip()
        if not trigger or not reply:
            return None
        return trigger, reply[:500]

    def greeting(self, index: int) -> str:
        replies = (
            "Merhaba {ad}. Hazırım; bir konu araştırabilir veya sohbet edebiliriz. "
            "Aklındaki şeyi olduğu gibi yaz, birlikte açalım. Nereden başlayalım?",
            "Selam {ad}. Bugün neyi birlikte inceleyelim? "
            "İstersen güncel bir konuyu araştırır, istersen sadece sohbet ederiz. "
            "Şu an aklında ne var?",
        )
        return self._render(replies[index % len(replies)])

    def wellbeing(self, index: int) -> str:
        replies = (
            "İyiyim {ad}, teşekkürler. Buradayım ve seni dinliyorum. "
            "Bugün ne hakkında konuşalım?",
            "Gayet iyiyim {ad}. Sohbet etmeye de araştırmaya da hazırım. "
            "Aklındaki ilk şeyi yazabilirsin.",
            "Hazırım {ad}. İstersen güncel bir konuyu internetten inceleyelim, "
            "istersen gününü anlat. Nereden başlayalım?",
        )
        return self._render(replies[index % len(replies)])
