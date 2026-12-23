"""Deterministic conversation layer for more natural local dialogue."""

from __future__ import annotations

import re

from .corpus import IntentClassifier, load_corpus
from .local_model import LocalModelEngine
from .profile import PersonalResponseEngine
from .rivescript_engine import RiveScriptFastEngine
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
        "annem hasta",
        "babam hasta",
        "kötü bir haber aldım",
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
    AFFECTION_MARKERS = (
        "seni seviyorum",
        "iyi ki varsın",
        "iyi ki varsin",
        "seni özledim",
        "seni ozledim",
        "çok tatlısın",
        "cok tatlisin",
    )
    PLANNING_MARKERS = (
        "bir plan yapalım",
        "plan yapalım",
        "plan çıkaralım",
        "plan cikaralim",
        "bana plan çıkar",
        "bana plan cikar",
    )
    CLARIFICATION_MARKERS = (
        "daha basit anlat",
        "daha sade anlat",
        "anlamadım",
        "anlamadim",
        "tekrar açıkla",
        "tekrar acikla",
        "kısaca anlat",
    )
    FRUSTRATION_MARKERS = (
        "bu çalışmıyor",
        "bu calismiyor",
        "kafayı yiyeceğim",
        "kafayi yiyecegim",
        "kafayı yedim",
        "kafayi yedim",
        "sinirlendim",
        "yeter artık",
        "yeter artik",
        "delireceğim",
        "delirecegim",
    )
    CONCERN_MARKERS = (
        "endişeliyim",
        "endiseliyim",
        "kaygılıyım",
        "kaygiliyim",
        "hastanede",
        "sağlığı için",
        "sagligi icin",
        "kötü bir haber",
        "kotu bir haber",
    )
    VOICE_PROBLEM_MARKERS = (
        "konuşamıyor",
        "konusamiyor",
        "ses gelmiyor",
        "sesimi almıyor",
        "sesimi duymuyor",
        "mikrofon çalışmıyor",
        "mikrofon calismiyor",
        "cevap vermiyor",
        "yanıt vermiyor",
    )
    CONVERSATIONAL_STATEMENT_MARKERS = (
        "ben ",
        "bence ",
        "şu an ",
        "su an ",
        "bugün ",
        "bugun ",
        "dün ",
        "dun ",
        "şimdi ",
        "simdi ",
        "yapıyorum",
        "yapiyorum",
        "çalışıyorum",
        "calisiyorum",
        "geliştiriyorum",
        "gelistiriyorum",
        "deniyorum",
        "kullanıyorum",
        "kullaniyorum",
        "kuruyorum",
        "ekliyorum",
        "istiyorum",
        "düşünüyorum",
        "dusunuyorum",
        "öğreniyorum",
        "ogreniyorum",
        "beğeniyorum",
        "begeniyorum",
    )
    CONTEXT_REFERENCE_MARKERS = (
        "bunu",
        "buna",
        "şunu",
        "sunu",
        "ona",
        "onu",
        "burada",
        "şu konu",
        "su konu",
        "bu konu",
    )
    CONTEXT_REQUEST_MARKERS = (
        "yapabilir misin",
        "yapabilir miyiz",
        "edebilir misin",
        "yardım eder misin",
        "yardim eder misin",
        "anlıyor musun",
        "anliyor musun",
        "hatırlıyor musun",
        "hatirliyor musun",
        "daha akıllı",
        "daha akilli",
        "daha iyi",
        "düzelt",
        "duzelt",
        "geliştir",
        "gelistir",
        "çalışır mı",
        "calisir mi",
    )

    def __init__(
        self,
        personal: PersonalResponseEngine,
        classifier: IntentClassifier | None = None,
        local_model: LocalModelEngine | None = None,
    ) -> None:
        self.personal = personal
        self.classifier = classifier or IntentClassifier(load_corpus())
        self.fast_engine = RiveScriptFastEngine()
        self.local_model = local_model or LocalModelEngine()

    @staticmethod
    def _index(session: SessionState) -> int:
        return len(session.recent_turns()) // 2

    def _pick(self, options: tuple[str, ...], session: SessionState) -> str:
        start = self._index(session) % len(options)
        recent = {
            turn.text.strip()
            for turn in session.recent_turns()
            if turn.role == "assistant"
        }
        for offset in range(len(options)):
            template = options[(start + offset) % len(options)]
            rendered = template.replace("{ad}", self.personal.display_name)
            if rendered not in recent:
                return rendered
        return options[start].replace("{ad}", self.personal.display_name)

    @staticmethod
    def _topic_phrase(message: str) -> str | None:
        clean = re.sub(r"\s+", " ", message.strip(" .!?;,:"))
        clean = re.sub(
            r"^(?:benim|ben|bence|şu an|su an|bugün|bugun|dün|dun|şimdi|simdi)\s+",
            "",
            clean,
            flags=re.IGNORECASE,
        )
        clean = re.sub(
            r"\s+(?:yapıyorum|yapiyorum|çalışıyorum|calisiyorum|"
            r"geliştiriyorum|gelistiriyorum|deniyorum|kullanıyorum|kullaniyorum|"
            r"kuruyorum|ekliyorum|istiyorum|düşünüyorum|dusunuyorum|"
            r"öğreniyorum|ogreniyorum|beğeniyorum|begeniyorum)$",
            "",
            clean,
            flags=re.IGNORECASE,
        )
        clean = re.sub(r"\s+", " ", clean).strip()
        if not clean or normalize_text(clean) in {"bir şey", "bir sey"}:
            return None
        return clean[:120]

    def _is_generic_context(self, message: str) -> bool:
        normalized = normalize_text(message).rstrip("?!.,:;")
        if not normalized:
            return True
        if normalized in (
            self.THANKS
            | self.AGREEMENTS
            | self.GOODBYE
            | self.IDENTITY
            | self.CAPABILITY
        ):
            return True
        route = route_message(message)
        if route.kind is RouteKind.CONVERSATION:
            return True
        return any(
            marker in normalized
            for marker in (
                self.EMPATHY_MARKERS
                + self.POSITIVE_MARKERS
                + self.CASUAL_MARKERS
                + self.AFFECTION_MARKERS
                + self.PLANNING_MARKERS
                + self.CLARIFICATION_MARKERS
                + self.FRUSTRATION_MARKERS
                + self.CONCERN_MARKERS
                + self.VOICE_PROBLEM_MARKERS
            )
        )

    def _context_topic(self, session: SessionState) -> str | None:
        for turn in reversed(session.recent_turns()):
            if turn.role != "user" or self._is_generic_context(turn.text):
                continue
            topic = self._topic_phrase(turn.text)
            if topic:
                return topic
        return session.last_topic

    def _is_contextual_question(self, message: str, session: SessionState) -> bool:
        if not self._context_topic(session):
            return False
        normalized = normalize_text(message)
        return any(
            marker in normalized
            for marker in self.CONTEXT_REFERENCE_MARKERS + self.CONTEXT_REQUEST_MARKERS
        )

    def _contextual_question_reply(
        self, message: str, session: SessionState
    ) -> str:
        topic = self._context_topic(session) or "bu konu"
        normalized = normalize_text(message)
        if "hatırlıyor" in normalized or "hatirliyor" in normalized:
            return self._pick(
                (
                    "Evet {ad}, konuştuğumuz son konu {topic}. Oradan devam edebiliriz; "
                    "hangi ayrıntıyı açalım?",
                    "Aklımda {ad}: {topic}. Yeni sorunu bununla ilişkilendirip "
                    "kaldığımız yerden ilerleyebilirim.",
                ),
                session,
            ).replace("{topic}", topic)
        return self._pick(
            (
                "Evet {ad}; {topic} konusunda yardımcı olabilirim. Önce neyin eksik "
                "kaldığını ayıralım: sesin algılanması mı, cevabın doğal olması mı?",
                "Yapabiliriz {ad}. {topic} için son cümleni bağlamda tutup ona göre "
                "yanıt verecek bir akış kurabiliriz. Şu an hangi kısmı düzeltelim?",
                "Anladım {ad}; {topic} üzerinden devam edelim. Sorunu tek bir adıma "
                "indirirsek daha iyi ilerleriz. Önce neyi denedin?",
            ),
            session,
        ).replace("{topic}", topic)

    def _statement_reply(self, message: str, session: SessionState) -> str | None:
        topic = self._topic_phrase(message)
        if not topic:
            return None
        normalized = normalize_text(message)
        if "ses" in normalized or "konuş" in normalized or "konus" in normalized:
            return self._pick(
                (
                    "Anladım {ad}; {topic} üzerinde çalışıyorsun. Burada iki şeyi "
                    "ayırmak önemli: sesi yazıya çevirmek ve cevabı konuşmanın "
                    "bağlamına göre kurmak. Hangisinde takıldın?",
                    "Tamam {ad}, gündemimiz {topic}. Konuşmanın kopmaması için son "
                    "cümleyi takip edip kısa ama ilgili cevaplar üretmek gerekiyor. "
                    "Şu an ses algılama mı, yanıtların doğallığı mı sorun?",
                ),
                session,
            ).replace("{topic}", topic)
        return self._pick(
            (
                "Anladım {ad}; {topic} üzerinde çalışıyorsun. Bunu aklımda tutuyorum. "
                "Devamında neyi netleştirelim?",
                "Tamam {ad}, {topic} gündemimizde. İstersen bunu küçük bir adıma "
                "bölüp birlikte ilerleyelim. Şu an ne oldu?",
            ),
            session,
        ).replace("{topic}", topic)

    @staticmethod
    def _direct_phrase(message: str) -> str | None:
        clean = " ".join(message.split())
        if clean.endswith((".", "!", "?")):
            clean = clean[:-1].rstrip()
        parts = clean.split()
        if len(parts) < 3 or parts[0].casefold() not in {"bana", "şunu"}:
            return None
        if parts[-1].casefold() not in {"de", "söyle"}:
            return None
        phrase = " ".join(parts[1:-1]).strip()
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

        fast_reply = self.fast_engine.reply(
            message,
            session,
            display_name=self.personal.display_name,
        )
        if fast_reply is not None:
            return fast_reply

        route = route_message(message)
        if route.kind in {RouteKind.CONVERSATION, RouteKind.UNKNOWN}:
            model_reply = self.local_model.reply(message, session)
            if model_reply is not None:
                return model_reply
        if any(marker in normalized for marker in self.VOICE_PROBLEM_MARKERS):
            return self._pick(
                (
                    "Sesli konuşma tarafında bir şey kopmuş gibi görünüyor {ad}. "
                    "Önce mikrofon iznini, sonra konuşma hizmetini ve en son Aven "
                    "Core bağlantısını kontrol edelim. Hata mesajını yazabilir misin?",
                    "Anladım {ad}; Aven konuşamıyorsa sorunu ikiye ayıralım: ses "
                    "metne dönüşüyor mu, yoksa yanıt mı gelmiyor? Mikrofon düğmesine "
                    "bastığında ekranda ne görüyorsun?",
                ),
                session,
            )
        if self._is_contextual_question(message, session):
            return self._contextual_question_reply(message, session)
        if any(marker in normalized for marker in self.AFFECTION_MARKERS):
            return self._pick(
                (
                    "Teşekkür ederim {ad}. Bunu duymak güzel; ben de burada "
                    "seninle konuşmaktan memnunum.",
                    "Bunu söylemen hoşuma gitti {ad}. Buradayım; istersen "
                    "biraz sohbet edelim.",
                ),
                session,
            )

        if any(marker in normalized for marker in self.PLANNING_MARKERS):
            return self._pick(
                (
                    "Plan yapalım {ad}. Önce hedefi, sonra elimizdeki zamanı "
                    "ve ilk küçük adımı belirleyelim. Hedefin ne?",
                    "Olur {ad}. Planı sade tutalım: hedef, gerekli adımlar "
                    "ve kontrol noktası. Nereden başlamak istiyorsun?",
                ),
                session,
            )

        if any(marker in normalized for marker in self.CLARIFICATION_MARKERS):
            topic = self._context_topic(session) or "bu konuyu"
            return self._pick(
                (
                    f"Tabii {self.personal.display_name}. {topic} başlığını "
                    "daha basit parçalara ayırayım; önce hangi bölüm karıştı?",
                    f"Haklısın {self.personal.display_name}; {topic} için "
                    "daha sade anlatayım. Anlamadığın kısmı yaz, oradan başlayalım.",
                ),
                session,
            )

        if any(marker in normalized for marker in self.FRUSTRATION_MARKERS):
            return self._pick(
                (
                    "Sakin olalım {ad}; sorun olan kısmı birlikte ayırabiliriz. "
                    "Şu anda neyin çalışmadığını yaz, tek bir adımdan başlayalım.",
                    "Bunun can sıkıcı olduğunu anlıyorum {ad}. Buradayım; "
                    "hata mesajını veya takıldığın yeri gönder, birlikte çözelim.",
                ),
                session,
            )

        intent = self.classifier.classify(message)
        if intent == "affection":
            return self._pick(
                (
                    "Bunu söylemen çok güzel {ad}. Ben de burada seninle konuşmaktan "
                    "memnunum; istersen sohbete devam edelim.",
                    "İçten sözlerin için teşekkür ederim {ad}. Buradayım ve seni "
                    "dinlemeye hazırım.",
                ),
                session,
            )
        if intent == "planning":
            return self._pick(
                (
                    "Planı birlikte sadeleştirelim {ad}: önce hedefi, sonra zamanı "
                    "ve ilk küçük adımı yazalım. Hedefin ne?",
                    "Olur {ad}. Uygulanabilir bir yol haritası çıkarabiliriz; önce "
                    "bugün tamamlamak istediğin tek şeyi seçelim.",
                ),
                session,
            )
        if intent == "clarification":
            topic = self._context_topic(session) or "bu konuyu"
            return self._pick(
                (
                    f"Tabii {self.personal.display_name}. {topic} başlığını daha "
                    "sade anlatayım: önce temel fikri, sonra küçük bir örneği ele "
                    "alalım. Hangi bölüm karıştı?",
                    f"Haklısın {self.personal.display_name}; teknik ayrıntıyı "
                    f"azaltalım. {topic} için en önemli noktayı kısa ve net "
                    "biçimde açıklayabilirim.",
                ),
                session,
            )
        if intent == "frustration":
            return self._pick(
                (
                    "Bunun yorucu olduğunu anlıyorum {ad}. Önce son hata mesajını "
                    "ve çalışmayan tek adımı ayıralım; oradan birlikte ilerleriz.",
                    "Sakin sakin çözelim {ad}. Sorunu küçük bir parçaya bölelim ve "
                    "her denemeden sonra sonucu kontrol edelim.",
                ),
                session,
            )
        if intent == "concern":
            return self._pick(
                (
                    "Bunu duyduğuma üzüldüm {ad}. Böyle bir belirsizlikte yalnız "
                    "kalmak zorunda değilsin; güvendiğin bir yakınınla konuşmak "
                    "ve gerektiğinde bir uzmandan destek almak iyi olabilir.",
                    "Endişeni anlıyorum {ad}. Önce elindeki kesin bilgiyi ayıralım; "
                    "acil bir sağlık durumu varsa beklemeden sağlık hizmetlerine "
                    "başvurmak en güvenlisi olur.",
                ),
                session,
            )

        if route.kind is RouteKind.RESEARCH:
            return None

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
                    "Ne demek {ad}. Buradayım ve birlikte ilerleyebiliriz. "
                    "İstersen az önceki konuya devam edelim.",
                    "Rica ederim {ad}. Söylediklerini aklımda tutuyorum. "
                    "Şimdi hangi kısmı açalım?",
                    "Her zaman {ad}. Bir sonraki adımı birlikte netleştirebiliriz. "
                    "Aklındaki soruyu olduğu gibi yazabilirsin.",
                ),
                session,
            )

        if intent == "agreement" or normalized in self.AGREEMENTS:
            topic = self._context_topic(session)
            if topic:
                return self._pick(
                    (
                        "Tamam {ad}, {topic} üzerinden devam edelim. "
                        "Bu başlıkta en çok neyi merak ediyorsun?",
                        "Anlaştık {ad}. {topic} konusunu biraz daha açalım. "
                        "İstersen önce en önemli noktayı seçelim.",
                        "Peki {ad}; {topic} için sıradaki sorunu bekliyorum. "
                        "Kısa ya da ayrıntılı yazabilirsin.",
                    ),
                    session,
                ).replace("{topic}", topic)
            return self._pick(
                (
                    "Tamam {ad}, buradayım. İstersen bir konu seçelim, "
                    "istersen aklına geleni yaz. Nereden başlayalım?",
                    "Anlaştık {ad}. Gününden bir şey anlatabilir veya bir soru "
                    "sorabilirsin. Ne konuşmak istersin?",
                ),
                session,
            )

        if intent == "casual" or any(
            marker in normalized for marker in self.CASUAL_MARKERS
        ):
            topic = self._context_topic(session)
            if topic:
                return self._pick(
                    (
                        "Buradayım {ad}. {topic} üzerinden konuşabilir veya yeni "
                        "bir konu açabiliriz. Bu başlıkta seni en çok ne meraklandırıyor?",
                        "Olur {ad}. {topic} konusuna dönelim. İstersen bir ayrıntı "
                        "seçelim, istersen bambaşka bir şeye geçelim. Hangisi olsun?",
                    ),
                    session,
                ).replace("{topic}", topic)
            return self._pick(
                (
                    "Buradayım {ad}; seninle konuşuyorum. İstersen bir konu seç, "
                    "istersen aklına geleni anlat. Bugün nasıl gidiyor?",
                    "Olur {ad}, sohbet edelim. Teknoloji, günlük hayat veya aklındaki "
                    "başka bir konu olabilir. Nereden başlamak istersin?",
                    "Tabii {ad}. Bir şey anlatmamı istersen konu seçebilirsin; "
                    "bilgi gerekiyorsa internetten bakarım. Şu an ne konuşalım?",
                ),
                session,
            )

        if any(marker in normalized for marker in self.OPINION_MARKERS):
            topic = self._context_topic(session)
            if topic:
                return (
                    f"{topic} hakkında tek cümlelik bir hüküm vermek istemem. "
                    "Önce hangi ölçüte göre değerlendirdiğimizi netleştirelim. "
                    "İstersen artılarını ve eksilerini kaynaklara bakarak karşılaştırayım."
                )
            return (
                "Hangi konu hakkında fikrimi soruyorsun? Konuyu yaz, önce neyi "
                "önemsediğini anlayalım. Sonra kaynaklara bakıp artılarını ve "
                "eksilerini değerlendireyim."
            )

        if intent == "identity" or normalized in self.IDENTITY:
            return self._pick(
                (
                    "Ben Aven. Güncel konuları araştırır, kaynakları saklar ve "
                    "sohbeti bağlamıyla sürdürürüm. İstersen bir konu seçelim.",
                    "Ben Aven; sana özel tepkiler verebilen, internetten kaynaklı "
                    "araştırma yapan yerel bir asistanım. Burada neyi birlikte çözelim?",
                ),
                session,
            )

        if intent == "capability" or normalized in self.CAPABILITY:
            return self._pick(
                (
                    "Bir konuyu araştırabilir, farklı kaynakları birleştirebilir ve "
                    "önceki konuşmamızın bağlamını koruyabilirim. İstersen şimdi deneyelim.",
                    "Sorularını araştırıp Türkçe özetleyebilirim; ayrıca bana doğal "
                    "cümlelerle yeni tepkiler öğretebilirsin. Ne yapmak istersin?",
                ),
                session,
            )

        if intent in {"empathy", "concern"} or any(
            marker in normalized
            for marker in self.EMPATHY_MARKERS + self.CONCERN_MARKERS
        ):
            return self._pick(
                (
                    "Bunu duyduğuma üzüldüm {ad}. Her şeyi hemen çözmek zorunda değilsin. "
                    "İstersen seni en çok yoran şeyi anlat.",
                    "Zor bir gün geçiriyor gibisin {ad}. Buradayım ve seni dinleyebilirim. "
                    "Ne olduğunu kendi hızında anlatabilirsin.",
                    "Yanındayım {ad}. Önce biraz nefes alıp seni en çok zorlayan şeyi "
                    "ayırabiliriz. İstersen oradan başlayalım.",
                ),
                session,
            )

        if intent == "positive" or any(
            marker in normalized for marker in self.POSITIVE_MARKERS
        ):
            return self._pick(
                (
                    "Buna sevindim {ad}! Böyle anları fark etmek güzel bir motivasyon "
                    "sağlar. Bu gelişmede seni en çok ne mutlu etti?",
                    "Harika {ad}; bunu duymak güzel. Emeğinin karşılığını görmüşsün. "
                    "Sırada ne var?",
                ),
                session,
            )

        if intent == "goodbye" or normalized in self.GOODBYE:
            return (
                f"Görüşürüz {self.personal.display_name}; "
                "bugün konuştuğumuz şeyleri aklımda tutacağım. "
                "Ne zaman dönersen kaldığımız yerden devam ederiz."
            )

        if any(
            marker in normalized
            for marker in self.CONVERSATIONAL_STATEMENT_MARKERS
        ):
            return self._statement_reply(message, session)

        return None
