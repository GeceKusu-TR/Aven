"""Deterministic message routing for Aven."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .sources import normalize_text


class RouteKind(Enum):
    CONVERSATION = "conversation"
    RESEARCH = "research"
    UTILITY = "utility"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Route:
    kind: RouteKind
    intent: str
    normalized_text: str


WELLBEING_PHRASES = {
    "naber",
    "ne haber",
    "nasılsın",
    "nasilsin",
    "iyi misin",
    "iyi misin",
}

GREETING_PHRASES = {
    "merhaba",
    "selam",
    "hey",
    "günaydın",
    "iyi akşamlar",
    "iyi geceler",
    "aven",
}

UTILITY_PHRASES = {
    "saat kaç": "time",
    "şu an saat kaç": "time",
    "tarih ne": "date",
    "bugün tarih ne": "date",
    "yardım": "help",
    "komutlar": "help",
    "ne yapabilirsin": "help",
    "telefon durumu": "device",
    "cihaz durumu": "device",
    "pilim kaç": "battery",
    "pilim kac": "battery",
    "telefonumun pili kaç": "battery",
    "telefonumun pili kac": "battery",
}

AUDIO_PREFIXES = (
    "müzik ",
    "muzik ",
    "şarkı ",
    "sarki ",
    "müziği ",
    "muzigi ",
    "şarkıyı ",
    "sarkiyi ",
    "çalan şarkı",
    "çalan müzik",
    "şarkı listesi",
    "müzik listesi",
    "hangi şarkı",
)

RESEARCH_MARKERS = (
    "nedir",
    "ne demek",
    "hakkında",
    "bilgi bul",
    "bilgi ver",
    "araştır",
    "kimdir",
    "nerede",
    "ne zaman",
    "nasıl çalışır",
    "kaç",
)


def route_message(text: str) -> Route:
    normalized = normalize_text(text).rstrip("?!.,:;")
    if not normalized:
        return Route(RouteKind.UNKNOWN, "empty", normalized)

    if normalized in WELLBEING_PHRASES:
        return Route(RouteKind.CONVERSATION, "wellbeing", normalized)

    if normalized in GREETING_PHRASES:
        return Route(RouteKind.CONVERSATION, "greeting", normalized)

    has_greeting = any(phrase in normalized for phrase in GREETING_PHRASES)
    has_wellbeing = any(phrase in normalized for phrase in WELLBEING_PHRASES)
    if has_greeting and has_wellbeing:
        return Route(RouteKind.CONVERSATION, "wellbeing", normalized)

    if normalized in UTILITY_PHRASES:
        return Route(RouteKind.UTILITY, UTILITY_PHRASES[normalized], normalized)

    if normalized.startswith(AUDIO_PREFIXES):
        return Route(RouteKind.UTILITY, "audio", normalized)

    if any(marker in normalized for marker in RESEARCH_MARKERS):
        return Route(RouteKind.RESEARCH, "research", normalized)

    if text.rstrip().endswith("?"):
        return Route(RouteKind.RESEARCH, "research", normalized)

    return Route(RouteKind.UNKNOWN, "unknown", normalized)
