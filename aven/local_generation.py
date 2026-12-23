"""Small offline sentence composer that runs inside the Aven process."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
import re
from typing import TYPE_CHECKING, Iterable

from .sources import normalize_text

if TYPE_CHECKING:
    from .incremental_learning import IncrementalLearner


@dataclass(frozen=True)
class LocalGenerationResult:
    text: str
    backend: str
    cpu_cores: int
    candidate_count: int
    context_tokens: int

    def as_dict(self) -> dict[str, int | str]:
        return {
            "backend": self.backend,
            "cpu_cores": self.cpu_cores,
            "candidate_count": self.candidate_count,
            "context_tokens": self.context_tokens,
        }


class LocalSentenceEngine:
    """Compose bounded Turkish replies without a model or network request."""

    STOP_WORDS = frozenset(
        {
            "acaba",
            "ama",
            "ben",
            "bir",
            "bu",
            "da",
            "de",
            "daha",
            "gibi",
            "için",
            "ile",
            "bunu",
            "buna",
            "şunu",
            "şu",
            "mi",
            "mı",
            "mu",
            "mü",
            "neden",
            "nasıl",
            "ne",
            "olan",
            "olarak",
            "ve",
            "ya",
            "yani",
        }
    )

    # These words describe the symptom or the requested operation, not the
    # subject. Keeping them out of the topic avoids phrases such as "paneli
    # yavaş için" in the generated answer.
    TOPIC_TAIL_WORDS = frozenset(
        {
            "açıldı",
            "acildi",
            "açılıyor",
            "aciliyor",
            "açılmıyor",
            "acilmiyor",
            "bekliyor",
            "bozuk",
            "çalışıyor",
            "calisiyor",
            "çalışmıyor",
            "calismiyor",
            "donuyor",
            "gecikiyor",
            "görünmüyor",
            "gorunmuyor",
            "güncellenir",
            "guncellenir",
            "güncelleniyor",
            "guncelleniyor",
            "hızlanır",
            "hizlanir",
            "hızlı",
            "hizli",
            "kopuyor",
            "kapanıyor",
            "kapanmıyor",
            "kullanılır",
            "kullanilir",
            "kurulur",
            "kuruluyor",
            "çalıştırılır",
            "calistirilir",
            "açılır",
            "acilir",
            "eklenir",
            "yüklenir",
            "yuklenir",
            "indirilir",
            "nedir",
            "yavaş",
            "yavas",
            "yavaşladı",
            "yavasladi",
            "yavaşlıyor",
            "yavasliyor",
        }
    )

    OPENERS = (
        "Konuyu doğrudan ele alalım.",
        "Önce eldeki durumu düzenleyelim.",
        "Bu soruyu birkaç parçaya ayırmak daha sağlıklı olur.",
        "Buradaki ana noktayı netleştirelim.",
        "Önce neyin değiştiğine bakalım.",
        "Bu başlık için kısa bir değerlendirme hazırladım.",
    )

    OBSERVATIONS = (
        "{topic} için en güvenilir başlangıç, görünen durumu ölçülebilir bir belirtiye çevirmektir.",
        "{topic} konusunda sonuç, son değişiklik ile mevcut davranış karşılaştırılınca netleşir.",
        "{topic} başlığında küçük ve ölçülebilir adımlar, rastgele ayarlardan daha iyi sonuç verir.",
        "{topic} için önce çalışan kısmı koruyup yalnızca sorunlu adımı ayırmak gerekir.",
        "{topic} hakkında kesin bir hüküm vermeden önce görünen veriyi ve önceki işlemleri karşılaştırmak gerekir.",
        "{topic} üzerinde ilerlerken her işlemin sonucunu ayrı görmek, hatayı geri almayı kolaylaştırır.",
        "{topic} için en iyi yol, varsayımı tek bir denemeyle sınayıp sonucu kaydetmektir.",
    )

    QUESTION_OPENERS = {
        "why": (
            "Önce sorunun çerçevesini netleştirelim.",
            "Bunu kesinleştirmek için belirtiden başlayalım.",
            "Nedeni ayırmak için önce gözlenebilir duruma bakalım.",
            "Burada tahmin yerine küçük bir kontrol daha güvenilir olur.",
            "Önce beklenen sonucu mevcut davranıştan ayıralım.",
            "Bu soruyu son değişiklikle birlikte değerlendirelim.",
        ),
        "how": (
            "Bunu güvenli ve uygulanabilir bir akışa bölelim.",
            "Önce hedefi, sonra en küçük geri alınabilir adımı seçelim.",
            "Konuyu doğrudan adımlara ayıralım.",
            "Burada çalışan kurulumu korumakla başlayalım.",
            "Önce beklenen sonucu netleştirip yolu ona göre kuralım.",
            "Bu işlemi cihazın mevcut durumunu bozmadan ele alalım.",
        ),
        "what": (
            "Önce kısa tanımı, sonra pratik karşılığını ayıralım.",
            "Bu kavramı sade bir çerçeveyle açıklayalım.",
            "Konunun ne olduğunu ve ne işe yaradığını netleştirelim.",
            "Önce benzer seçeneklerden farkını belirleyelim.",
            "Bu başlığı gereksiz ayrıntıya girmeden açalım.",
            "Önce temel anlamı, ardından kullanım yerini ele alalım.",
        ),
        "status": (
            "Durumu tahminle değil, görünen sonuçla ayıralım.",
            "Önce beklenen sonucu mevcut çıktıyla karşılaştıralım.",
            "Çalışıyor, gecikiyor ve hata veriyor durumlarını ayıralım.",
            "Bu durumu tek bir ölçümle netleştirmek daha güvenilir olur.",
            "Önce son işlemin gerçekten tamamlanıp tamamlanmadığına bakalım.",
            "Burada ekran çıktısı en hızlı kanıtı verebilir.",
        ),
        "general": (
            "Önce sorunun çerçevesini netleştirelim.",
            "Bunu kesinleştirmek için belirtiden başlayalım.",
            "Konuyu doğrudan ve ölçülebilir biçimde ele alalım.",
            "Burada tahmin yerine küçük bir kontrol daha güvenilir olur.",
            "Önce beklenen sonucu mevcut davranıştan ayıralım.",
            "Bu soruyu bağlamıyla birlikte değerlendirelim.",
        ),
    }

    QUESTION_OBSERVATIONS = {
        "why": (
            "{topic} için nedeni bulmanın ilk adımı, belirtiyi son değişiklikle eşleştirmektir.",
            "{topic} konusunda görülen belirtiyi tek bir sebebe bağlamak yerine ağ, işlem yükü ve son değişikliği ayrı kontrol etmek daha güvenilir olur.",
            "{topic} için belirti sürekli mi, yoksa yalnızca belirli bir işlemden sonra mı ortaya çıkıyor; ayrım burada başlar.",
            "{topic} hakkında doğru teşhis için beklenen sonuç ile gerçekten görülen belirtiyi yan yana koymak gerekir.",
            "{topic} için çalışan kısmı koruyup yalnızca belirti veren gecikme veya hataya yol açan adımı sınamak gerekir.",
            "{topic} konusunda belirtinin kaynağı netleşmeden yapılan toplu değişiklikler sorunu büyütebilir.",
            "{topic} için önce belirtiyi ölçmek, sonra değişiklik yapmak en az yanılma payını bırakır.",
        ),
        "how": (
            "{topic} için uygulanabilir yol, hedefi ve mevcut çalışma koşulunu netleştirip tek bir adımı denemektir.",
            "{topic} konusunda önce güvenli ve geri alınabilir adımı seçmek, ayarları topluca değiştirmekten daha sağlıklıdır.",
            "{topic} için gerekli adımlar, cihazı ve mevcut kurulumu bildiğimizde daha doğru sıraya konabilir.",
            "{topic} hakkında iyi bir çözüm, ne yapılacağını kadar hangi sonucu beklediğini de açıkça belirtir.",
            "{topic} için çalışan kurulumu bozmadan küçük bir doğrulama yapmak en güvenli başlangıçtır.",
            "{topic} konusunda tek seferde çok değişiklik yapmak yerine her adımı ayrı doğrulamak gerekir.",
            "{topic} için sonuç alınca kullanılan adımı kaydetmek, aynı işlemi tekrar etmeyi kolaylaştırır.",
        ),
        "what": (
            "{topic} hakkında önce kısa tanımı, ardından ne işe yaradığını ayırmak cevabı daha anlaşılır kılar.",
            "{topic} için doğru açıklama, kavramın ne olduğunu ve hangi durumda kullanılacağını birlikte vermelidir.",
            "{topic} konusunda ayrıntıya geçmeden önce hangi kısmı öğrenmek istediğini netleştirmek gerekir.",
            "{topic} hakkında kesin konuşmak için kavramı benzer görünen seçeneklerden ayıran özelliğe bakmak gerekir.",
            "{topic} için pratik değer, tanımdan çok hangi sorunu çözdüğünde ortaya çıkar.",
            "{topic} başlığında en anlaşılır yol, tanım, kullanım alanı ve sınırları sırayla ele almaktır.",
            "{topic} için önce kısa çerçeveyi kurup sonra yalnızca gerekli ayrıntıya inmek daha verimlidir.",
        ),
        "status": (
            "{topic} için durum kontrolünde beklenen sonucu gerçek ölçümden ayırmak gerekir.",
            "{topic} konusunda çalışıyor denebilmesi için işlem sonucunu ve görünen belirtiyi birlikte doğrulamak gerekir.",
            "{topic} için en hızlı kontrol, son işlemin çıktısını ve mevcut bağlantı durumunu karşılaştırmaktır.",
            "{topic} hakkında kesin yanıt vermeden önce hangi adımın tamamlandığını görmek gerekir.",
            "{topic} için başarısızlık ile gecikmeyi ayırmak, sonraki kontrolün yönünü belirler.",
            "{topic} konusunda tek bir ekran görüntüsü yerine işlem sonucu ve hata metni daha güçlü kanıt sağlar.",
            "{topic} için durum net değilse önce değişmeyen temel ölçümü alıp sonra yeniden denemek gerekir.",
        ),
        "general": (
            "{topic} için doğru cevap, görünen belirtiyi ve beklenen sonucu birlikte ele almalıdır.",
            "{topic} konusunda önce mevcut durumu netleştirmek, ardından uygulanabilir seçeneği ayırmak gerekir.",
            "{topic} hakkında güvenilir bir değerlendirme için son değişiklik ile bugünkü davranışı karşılaştırmak gerekir.",
            "{topic} için küçük bir doğrulama, uzun bir varsayım listesinden daha iyi sonuç verir.",
            "{topic} başlığında çalışan kısmı koruyup yalnızca hedeflenen davranışı değiştirmek daha güvenlidir.",
            "{topic} için seçenekleri kullanım amacı, risk ve geri alma kolaylığıyla karşılaştırmak gerekir.",
            "{topic} üzerinde ilerlerken her adımı ayrı gözlemlemek, cevabı gereksiz tahminlerden uzak tutar.",
        ),
    }

    NEXT_STEPS = (
        "İlk adım olarak tek bir hedef seçip sonucu kısa bir denemeyle doğrulamak mantıklı olur.",
        "İstersen sonraki mesajda bunu tek bir hedefe indirip uygulanabilir adımlara bölebilirim.",
        "Böylece neyin işe yaradığını görür, gereksiz ayarları değiştirmeyiz.",
        "Sonucu paylaşırsan bir sonraki adımı aynı bağlamı koruyarak kurabilirim.",
        "Bir sonraki adımı seçerken çalışan kurulumu koruyup geri alınabilir değişiklikleri tercih ederim.",
    )

    QUESTION_NEXT_STEPS = {
        "why": (
            "Gördüğün belirtiyi, son değişikliği ve varsa hata metnini yazarsan nedeni daraltabilirim.",
            "Sorunun ne zaman başladığını söylersen olası nedenleri önem sırasına koyabilirim.",
            "İstersen önce tek bir ölçüm alalım; sonucu paylaşınca sonraki kontrolü seçelim.",
            "Aynı işlemin temiz bir oturumda nasıl davrandığını karşılaştırmak iyi bir sonraki adımdır.",
            "Böylece tahmin yürütmek yerine sorunu kanıtla ayırabiliriz.",
        ),
        "how": (
            "Hedefini, kullandığın cihazı ve şu an hangi adımda olduğunu yazarsan sırayı netleştirebilirim.",
            "İstersen önce en küçük geri alınabilir adımı seçip sonucu birlikte kontrol edelim.",
            "Mevcut hata metnini paylaşırsan genel anlatım yerine doğrudan uygulanacak adımları kurabilirim.",
            "Kurulumun bozulmaması için her adımı tek tek uygulayıp çıktıyı saklamak en güvenli yoldur.",
            "Sonucu yazdığında bir sonraki adımı aynı bağlamı koruyarak daraltabilirim.",
        ),
        "what": (
            "Tanım mı, kullanım amacı mı, yoksa kendi projen içindeki uygulaması mı önemli; bunu belirtirsen açıklamayı odaklayabilirim.",
            "İstersen konuyu önce kısa bir tanımla, sonra gerçek bir örnekle açabilirim.",
            "Benzer iki seçeneği karşılaştırmamı istersen adlarını yazman yeterli.",
            "Kavramı hangi iş için düşündüğünü söylersen gereksiz ayrıntıyı eleyebilirim.",
            "Böylece ezber bir tanım yerine doğrudan işine yarayan açıklamayı kurabiliriz.",
        ),
        "status": (
            "Beklediğin sonucu, gördüğün çıktıyı ve varsa hata metnini yazarsan durumu ayırabilirim.",
            "İstersen önce mevcut ölçümü alıp işlemin gerçekten tamamlanıp tamamlanmadığını doğrulayalım.",
            "Son denemede hangi adımın çalıştığını söylersen kalan kontrolü daraltabilirim.",
            "Ekran görüntüsü veya kısa terminal çıktısı, tahminden daha hızlı teşhis sağlar.",
            "Böylece çalışıyor, gecikiyor ve hata veriyor durumlarını birbirine karıştırmayız.",
        ),
        "general": (
            "Gördüğün belirtiyi, son değişikliği ve beklediğin sonucu yazarsan cevabı somutlaştırabilirim.",
            "İstersen önce mevcut durumu tek bir örnek üzerinden inceleyelim.",
            "Bir sonraki mesajda kullandığın adımı ve çıkan sonucu paylaşırsan gereksiz tahmini eleyebilirim.",
            "Sonucu gördükten sonra yalnızca gerekli değişikliği seçmek daha güvenli olur.",
            "Böylece cevabı genel tavsiyede bırakmadan uygulanabilir bir adıma çevirebiliriz.",
        ),
    }

    DISPLAY_WORDS = {
        "adb": "ADB",
        "android": "Android",
        "api": "API",
        "aven": "Aven",
        "cpu": "CPU",
        "github": "GitHub",
        "gpu": "GPU",
        "link": "Link",
        "netops": "NetOps",
        "ram": "RAM",
        "sqlite": "SQLite",
        "termux": "Termux",
        "url": "URL",
    }

    @classmethod
    def _question_kind(cls, text: str) -> str | None:
        normalized = normalize_text(text).strip()
        clean = normalized.rstrip("?!.,:;").strip()
        if not clean:
            return None
        if re.search(r"\b(?:neden|niye|niçin)\b", clean):
            return "why"
        if re.search(r"\bnasıl\b", clean) or any(
            marker in clean
            for marker in ("yapabilir misin", "kurulur", "açılır", "çalıştırılır")
        ):
            return "how"
        if re.search(r"\b(?:mı|mi|mu|mü)\b", clean):
            return "status"
        if clean.startswith(("ne ", "hangi ", "kaç ", "ne kadar ", "ne zaman ")) or clean.endswith(
            (" nedir", " ne")
        ):
            return "what"
        if normalized.endswith("?"):
            return "general"
        return None

    def __init__(
        self,
        *,
        cpu_cores: int | None = None,
        learner: "IncrementalLearner | None" = None,
    ) -> None:
        self.cpu_cores = max(1, int(cpu_cores or os.cpu_count() or 1))
        self.learner = learner

    @classmethod
    def _tokens(cls, text: str) -> list[str]:
        return re.findall(r"[0-9a-zçğıöşü]+", normalize_text(text))

    @classmethod
    def _meaningful_tokens(cls, text: str) -> list[str]:
        return [
            token
            for token in cls._tokens(text)
            if token not in cls.STOP_WORDS and len(token) > 2
        ]

    @classmethod
    def _topic(cls, message: str, context: Iterable[str]) -> str:
        message_tokens = cls._meaningful_tokens(message)
        focused_message = [
            token for token in message_tokens if token not in cls.TOPIC_TAIL_WORDS
        ]
        selected = list(dict.fromkeys(focused_message))
        context_tokens = cls._meaningful_tokens(" ".join(context))
        if len(selected) < 2:
            selected.extend(token for token in context_tokens if token not in selected)
        if not selected:
            selected = message_tokens or context_tokens
        selected = list(dict.fromkeys(selected))[:6]
        if not selected:
            return "bu konu"
        return " ".join(cls.DISPLAY_WORDS.get(token, token) for token in selected)

    @classmethod
    def _score(cls, candidate: str, message_tokens: set[str], context_tokens: set[str]) -> int:
        candidate_tokens = set(cls._tokens(candidate))
        return (
            len(candidate_tokens & message_tokens) * 4
            + len(candidate_tokens & context_tokens) * 2
            + len(candidate_tokens) // 20
        )

    def generate(
        self,
        message: str,
        *,
        context: Iterable[str] = (),
        memory: Iterable[str] = (),
        avoid: Iterable[str] = (),
    ) -> LocalGenerationResult:
        context_values = tuple(context)
        memory_values = tuple(memory)
        avoid_values = {
            normalize_text(value).strip()
            for value in avoid
            if str(value).strip()
        }
        topic = self._topic(message, context_values + memory_values)
        question_kind = self._question_kind(message)
        message_tokens = set(self._meaningful_tokens(message))
        context_tokens = set(
            self._meaningful_tokens(" ".join(context_values + memory_values))
        )
        if question_kind:
            openings = self.QUESTION_OPENERS[question_kind]
            observations = self.QUESTION_OBSERVATIONS[question_kind]
            next_steps = self.QUESTION_NEXT_STEPS[question_kind]
        else:
            openings = self.OPENERS
            observations = self.OBSERVATIONS
            next_steps = self.NEXT_STEPS
        candidates = [
            f"{opening} {observation.format(topic=topic)} {next_step}"
            for opening in openings
            for observation in observations
            for next_step in next_steps
        ]
        ranked = sorted(
            candidates,
            key=lambda candidate: (
                self._score(candidate, message_tokens, context_tokens),
                self.learner.score(candidate) if self.learner else 0.0,
                candidate,
            ),
            reverse=True,
        )
        shortlist = [
            candidate
            for candidate in ranked
            if normalize_text(candidate).strip() not in avoid_values
        ][: min(16, len(ranked))]
        if not shortlist:
            shortlist = ranked[: min(16, len(ranked))]
        digest = hashlib.blake2b(
            (normalize_text(message) + "|" + "|".join(context_values)).encode("utf-8"),
            digest_size=8,
        ).digest()
        selected = shortlist[int.from_bytes(digest, "big") % len(shortlist)]
        return LocalGenerationResult(
            text=selected,
            backend="local-python",
            cpu_cores=self.cpu_cores,
            candidate_count=len(candidates),
            context_tokens=len(context_tokens),
        )

    def runtime_info(self) -> dict[str, int | str]:
        learning = self.learner.snapshot() if self.learner else None
        return {
            "backend": "local-python",
            "cpu_cores": self.cpu_cores,
            "candidate_pool": len(self.OPENERS) * len(self.OBSERVATIONS) * len(self.NEXT_STEPS),
            "learned_examples": learning.examples if learning else 0,
            "learned_reply_examples": learning.reply_examples if learning else 0,
            "learning_queue": learning.pending if learning else 0,
        }

    def observe(self, message: str, response: str) -> None:
        if self.learner:
            self.learner.observe(message, response)

    def teach(self, message: str, response: str) -> bool:
        if self.learner is None:
            return False
        self.learner.teach(message, response)
        return True

    def learned_response(self, message: str) -> str | None:
        if not self.learner:
            return None
        return self.learner.response_for(message)

    def manually_taught_response(self, message: str) -> str | None:
        if not self.learner:
            return None
        return self.learner.manual_response_for(message)
