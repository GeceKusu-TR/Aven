"""Deterministic content safety checks shared by every Aven layer."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re

from .sources import normalize_text


class ContentAction(Enum):
    ALLOW = "allow"
    MASK = "mask"
    BLOCK = "block"


@dataclass(frozen=True)
class GuardDecision:
    action: ContentAction
    sanitized: str
    message: str = ""


class ContentGuard:
    """Protect web, memory and tool layers before they see user text."""

    ADULT_PATTERNS = (
        r"(?:\+18|18\+|18\s*üstü|yetişkin\s+içerik|müstehcen)",
        r"\b(?:porno|porn|nsfw|xxx|erotik|erotizm|sexting)\b",
        r"\b(?:seks|sex)\s+(?:video|görüntü|resim|fotoğraf|içerik)\b",
        r"\bçıplak(?:lık)?\b",
    )
    PROFANITY = (
        "siktir",
        "orospu",
        "yarrak",
        "amk",
        "aq",
        "sik",
        "piç",
        "fuck",
        "shit",
        "bitch",
    )

    def inspect(self, text: str) -> GuardDecision:
        clean = str(text or "")
        normalized = normalize_text(clean)
        if any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in self.ADULT_PATTERNS):
            return GuardDecision(
                action=ContentAction.BLOCK,
                sanitized="",
                message="Bu içerik +18 güvenlik kalkanı tarafından engellendi.",
            )

        matches = self._profanity_matches(normalized)
        if matches:
            return GuardDecision(
                action=ContentAction.MASK,
                sanitized=self._mask(clean),
                message="Küfür kalkanı etkinleştirildi; ifade temizlenerek işlendi.",
            )

        return GuardDecision(ContentAction.ALLOW, clean)

    def mask(self, text: str) -> str:
        return self._mask(str(text or ""))

    def _profanity_matches(self, normalized: str) -> list[str]:
        compact = re.sub(r"[^0-9a-zçğıöşü]", "", normalized)
        matches: list[str] = []
        for token in sorted(self.PROFANITY, key=len, reverse=True):
            letters = r"[\W_]*".join(re.escape(character) for character in token)
            pattern = rf"(?<!\w){letters}(?!\w)"
            if re.search(pattern, normalized, flags=re.IGNORECASE) or token in compact:
                matches.append(token)
        return matches

    def _mask(self, text: str) -> str:
        masked = text
        for token in sorted(self.PROFANITY, key=len, reverse=True):
            letters = r"[\W_]*".join(re.escape(character) for character in token)
            masked = re.sub(
                rf"(?<!\w){letters}(?!\w)",
                "***",
                masked,
                flags=re.IGNORECASE,
            )
        return masked
