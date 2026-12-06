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

    OPENERS = (
        "Konuyu doğrudan ele alalım.",
        "Önce eldeki durumu düzenleyelim.",
        "Bu soruyu birkaç parçaya ayırmak daha sağlıklı olur.",
        "Buradaki ana noktayı netleştirelim.",
        "Önce neyin değiştiğine bakalım.",
        "Bu başlık için yerel bir değerlendirme hazırladım.",
    )

    OBSERVATIONS = (
        "{topic} için en güvenli yaklaşım, önce mevcut durumu ölçmektir.",
        "{topic} konusunda sonuç, kullanılan ayarlara ve eldeki bağlama göre değişir.",
        "{topic} başlığında küçük ve ölçülebilir adımlar, rastgele değişikliklerden daha iyi sonuç verir.",
        "{topic} için önce çalışan kısmı koruyup yalnızca sorunlu adımı ayırmak gerekir.",
        "{topic} hakkında kesin bir hüküm vermeden önce görünen veriyi ve önceki işlemleri karşılaştırmak gerekir.",
        "{topic} için yerel bağlam, sorunun tek bir nedenden değil birkaç küçük etkiden oluşabileceğini gösteriyor.",
        "{topic} üzerinde ilerlerken yapılan her işlemin sonucunu ayrı görmek, hatayı geri almayı kolaylaştırır.",
    )

    NEXT_STEPS = (
        "İlk adım olarak tek bir hedef seçip sonucu kısa bir denemeyle doğrulamak mantıklı olur.",
        "İstersen sonraki mesajda bunu tek bir hedefe indirip uygulanabilir adımlara bölebilirim.",
        "Böylece neyin işe yaradığını görür, gereksiz ayarları sisteme yüklemeyiz.",
        "Sonucu paylaşırsan bir sonraki adımı aynı bağlamı koruyarak kurabilirim.",
        "Bu yaklaşım dışarıdan model indirmeden, cihazın kendi işlem gücüyle çalışır.",
    )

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
        context_tokens = cls._meaningful_tokens(" ".join(context))
        selected = list(dict.fromkeys(message_tokens + context_tokens))[:6]
        return " ".join(selected) or "bu konu"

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
        message_tokens = set(self._meaningful_tokens(message))
        context_tokens = set(
            self._meaningful_tokens(" ".join(context_values + memory_values))
        )
        candidates = [
            f"{opening} {observation.format(topic=topic)} {next_step}"
            for opening in self.OPENERS
            for observation in self.OBSERVATIONS
            for next_step in self.NEXT_STEPS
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
