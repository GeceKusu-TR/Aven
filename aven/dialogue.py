"""Deterministic conversation layer for more natural local dialogue."""

from __future__ import annotations

import re

from .corpus import IntentClassifier, load_corpus
from .profile import PersonalResponseEngine
from .router import RouteKind, route_message
from .session import SessionState
from .sources import normalize_text


class DialogueEngine:
    """Handle everyday conversation before falling back to web research."""

    THANKS = {
        "teşekkürler",
        "teşekkür ederim",
        "sağ ol",
        "çok sağ ol",
        "eyvallah",
    }
    AGREEMENTS = {"evet", "tamam", "olur", "peki", "anladım", "anlaşıldı"}
    GOODBYE = {"görüşürüz", "hoşça kal", "bay bay"}
    IDENTITY = {"sen kimsin", "adın ne", "kendini tanıt"}
    CAPABILITY = {
        "ne yapabiliyorsun",
        "bana yardım eder misin",
        "yardımcı olabilir misin",
    }
    EMPATHY_MARKERS = (
        "canım sıkkın",
        "canım sıkılıyor",
        "canım sıkıldı",
        "sıkılıyorum",
        "sıkıldım",
        "yoruldum",
        "yorgunum",
        "çok yoruldum",
        "moralim bozuk",
        "sinirliyim",
        "üzgünüm",
        "kötü hissediyorum",
        "bunaldım",
    )
    POSITIVE_MARKERS = (
        "çok mutluyum",
        "harikayım",
        "süperim",
        "iyi hissediyorum",
        "başardım",
    )
    CASUAL_MARKERS = (
        "ne yapıyorsun",
        "sohbet edelim",
        "bir şey anlat",
        "bir sey anlat",
        "biraz konuşalım",
        "biraz konusalim",
        "muhabbet edelim",
    )
    OPINION_MARKERS = (
        "senin fikrin ne",
        "ne düşünüyorsun",
        "ne dusunuyorsun",
        "sence ne",
    )

    def __init__(
        self,
        personal: PersonalResponseEngine,
        classifier: IntentClassifier | None = None,
    ) -> None:
        self.personal = personal
        self.classifier = classifier or IntentClassifier(load_corpus())

    @staticmethod
    def _index(session: SessionState) -> int:
        return len(session.recent_turns()) // 2

    def _pick(self, options: tuple[str, ...], session: SessionState) -> str:
        template = options[self._index(session) % len(options)]
        return template.replace("{ad}", self.personal.display_name)

    @staticmethod
    def _direct_phrase(message: str) -> str | None:
        match = re.match(
            r"^\s*(?:bana|şunu)\s+(.+?)\s+(?:de|söyle)\s*[.!?]?\s*$",
            message,
            flags=re.IGNORECASE,
        )
        if not match:
            return None
        phrase = match.group(1).strip()
        return phrase[:300] or None

    def is_direct_phrase(self, message: str) -> bool:
        return self._direct_phrase(message) is not None

    def paragraph_response(
        self,
        message: str,
        session: SessionState,
        *,
        opening: str | None = None,
    ) -> str:
        """Build a longer local reply without opening a source or URL."""

        phrase = re.sub(r"\s+", " ", message.strip()).strip(".!?")[:240]
        phrase = phrase or "bu konu"
        first = opening.strip() if opening else (
            f'"{phrase}" üzerine düşünürken, önce konuyu sakin biçimde '
            "anlamlandırmak iyi bir başlangıçtır."
        )
        if first[-1:] not in ".!?":
            first += "."

        topic = session.last_topic or "bu konu"
        options = (
            f"{first} Bazen bir soruya hemen cevap bulmak yerine, onu küçük "
            "parçalara ayırmak daha anlaşılır bir yol açar. Karşılaşılan "
            "güçlükler ilerlemeyi durdurmak zorunda değildir; her deneyim "
            "neyin işe yaradığını görmemize yardımcı olur. İstersen "
            f"{topic} üzerinden devam edip atılabilecek en küçük adımı "
            "birlikte seçebiliriz.",
            f"{first} Hayat, her gün yeni bir başlangıç yapabilmek için "
            "fırsatlar sunar. Bazen küçük bir ilerleme bile düşünceleri "
            "netleştirir ve insanın kendine güvenini artırır. Önemli olan, "
            "sabırla ilerlemek ve her deneyimden yeni bir şey öğrenmektir.",
            f"{first} Zorluklar çoğu zaman yolun bittiğini değil, yaklaşımı "
            "yeniden gözden geçirme zamanının geldiğini gösterir. Sakin "
            "düşünüldüğünde seçenekler daha görünür hale gelir ve karar "
            "vermek kolaylaşır. İstersen bu düşünceyi birlikte daha somut "
            "bir plana dönüştürebiliriz.",
        )
        return options[self._index(session) % len(options)]

    def reply(self, message: str, session: SessionState) -> str | None:
        normalized = normalize_text(message).rstrip("?!.,:;")
        if not normalized:
            return None

        direct_phrase = self._direct_phrase(message)
        if direct_phrase is not None:
            return direct_phrase

        route = route_message(message)
        if route.kind is RouteKind.RESEARCH:
            return None

        intent = self.classifier.classify(message)
        if intent == "greeting":
            return self.personal.greeting(self._index(session))
        if intent == "wellbeing":
            return self.personal.wellbeing(self._index(session))

        if route.kind is RouteKind.CONVERSATION:
            if route.intent == "greeting":
                return self.personal.greeting(self._index(session))
            return self.personal.wellbeing(self._index(session))

        if intent == "thanks" or normalized in self.THANKS:
            return self._pick(
                (
                    "Ne demek {ad}.",
                    "Rica ederim {ad}; birlikte ilerliyoruz.",
                    "Her zaman {ad}.",
                ),
                session,
            )

        if intent == "agreement" or normalized in self.AGREEMENTS:
            if session.last_topic:
                return self._pick(
                    (
                        "Tamam {ad}, {topic} üzerinden devam edebiliriz.",
                        "Anlaştık {ad}. {topic} konusunu biraz daha açalım.",
                        "Peki {ad}; {topic} için sıradaki sorunu bekliyorum.",
                    ),
                    session,
                ).replace("{topic}", session.last_topic)
            return self._pick(
                (
                    "Tamam {ad}, buradayım. Ne konuşalım?",
                    "Anlaştık {ad}. Bir konu seçelim mi?",
                ),
                session,
            )

        if intent == "casual" or any(
            marker in normalized for marker in self.CASUAL_MARKERS
        ):
            if session.last_topic:
                return self._pick(
                    (
                        "Buradayım {ad}; istersen {topic} üzerinden konuşalım, istersen yeni bir konu açalım.",
                        "Olur {ad}. {topic} konusunu birlikte açabilir veya başka bir şey anlatabilirim.",
                    ),
                    session,
                ).replace("{topic}", session.last_topic)
            return self._pick(
                (
                    "Buradayım {ad}; seninle konuşuyorum. İstersen bir konu seç, istersen aklına geleni anlat.",
                    "Olur {ad}, sohbet edelim. Teknoloji, günlük hayat veya aklındaki başka bir konu olabilir.",
                    "Tabii {ad}. Bir şey anlatmamı istersen konu seçebilirsin; bilgi gerekiyorsa internetten bakarım.",
                ),
                session,
            )

        if any(marker in normalized for marker in self.OPINION_MARKERS):
            if session.last_topic:
                return (
                    f"{session.last_topic} hakkında kişisel bir görüş uydurmayayım. "
                    "İstersen kaynaklara bakıp artılarını ve eksilerini karşılaştırayım."
                )
            return "Hangi konu hakkında fikrimi soruyorsun? Konuyu yaz, kaynaklara bakıp artılarını ve eksilerini değerlendireyim."

        if intent == "identity" or normalized in self.IDENTITY:
            return self._pick(
                (
                    "Ben Aven. Güncel konuları araştırır, kaynakları saklar ve sohbeti bağlamıyla sürdürürüm.",
                    "Ben Aven; sana özel tepkiler verebilen, internetten kaynaklı araştırma yapan yerel bir asistanım.",
                ),
                session,
            )

        if intent == "capability" or normalized in self.CAPABILITY:
            return self._pick(
                (
                    "Bir konuyu araştırabilir, kaynak gösterebilir ve önceki konuşmamızın bağlamını koruyabilirim.",
                    "Sorularını araştırıp Türkçe özetleyebilirim; ayrıca bana doğal cümlelerle yeni tepkiler öğretebilirsin.",
                ),
                session,
            )

        if intent == "empathy" or any(
            marker in normalized for marker in self.EMPATHY_MARKERS
        ):
            return self._pick(
                (
                    "Bunu duyduğuma üzüldüm {ad}. İstersen anlat, birlikte düşünelim.",
                    "Zor bir gün geçiriyor gibisin {ad}. Buradayım; ne olduğunu anlatabilirsin.",
                    "Yanındayım {ad}. İstersen önce seni en çok yoran şeyi konuşalım.",
                ),
                session,
            )

        if intent == "positive" or any(
            marker in normalized for marker in self.POSITIVE_MARKERS
        ):
            return self._pick(
                (
                    "Buna sevindim {ad}! İstersen bu güzel gelişmeyi biraz daha anlat.",
                    "Harika {ad}; bunu duymak güzel. Sırada ne var?",
                ),
                session,
            )

        if intent == "goodbye" or normalized in self.GOODBYE:
            return "Görüşürüz {ad}; ne zaman istersen buradayım.".replace(
                "{ad}", self.personal.display_name
            )

        return None
