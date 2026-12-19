"""Checkpointed, low-cost local corpus training for Aven."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from threading import Event
import time
from typing import Any, Callable

from .incremental_learning import IncrementalLearner


DEFAULT_INTENT_RESPONSES: dict[str, tuple[str, ...]] = {
    "greeting": (
        "Merhaba arkadaşım. Hazırım; aklındaki konuyu yazabilirsin.",
        "Selam arkadaşım. İstersen sohbet edelim, istersen bir konuyu birlikte çözelim.",
        "Merhaba. Buradayım; nereden başlayalım?",
    ),
    "wellbeing": (
        "İyiyim arkadaşım, teşekkür ederim. Senin günün nasıl gidiyor?",
        "Gayet iyiyim. Seni dinliyorum; bugün ne hakkında konuşalım?",
        "Hazırım ve buradayım. Sen nasılsın?",
    ),
    "thanks": (
        "Ne demek arkadaşım. Birlikte devam edebiliriz.",
        "Rica ederim. Aklındaki soruyu olduğu gibi yazabilirsin.",
        "Her zaman. Sıradaki adımı birlikte netleştirelim.",
    ),
    "agreement": (
        "Tamam, aynı yerden devam edelim. Sıradaki adımı seçebiliriz.",
        "Anlaştık. İstersen konuyu biraz daha açalım.",
        "Peki, hazırım. Şimdi hangi kısmı ele alalım?",
    ),
    "goodbye": (
        "Görüşürüz arkadaşım. Döndüğünde kaldığımız yerden devam ederiz.",
        "Hoşça kal. Ne zaman istersen yine konuşuruz.",
        "Kendine iyi bak. Sohbeti burada bırakabiliriz.",
    ),
    "identity": (
        "Ben Aven. Yerel çalışan, NetOps ve sohbet araçlarını bir araya getiren bir asistanım.",
        "Ben Aven; sorularını yerel hafıza, araçlar ve açıkça istediğin web araştırmasıyla ele alırım.",
        "Aven benim. Cihazında çalışan, konuşmayı bağlamıyla sürdürmeye odaklanan bir yardımcıyım.",
    ),
    "capability": (
        "Yerel sohbet edebilir, cihaz durumunu inceleyebilir ve açıkça istediğinde web araştırabilirim.",
        "NetOps kontrolleri, yerel hafıza, dosya işlemleri ve konuşma desteği sunabilirim.",
        "Soruyu yaz; önce yerel cevap vereyim, gerekiyorsa hangi aracın uygun olduğunu söyleyeyim.",
    ),
    "empathy": (
        "Bunu duyduğuma üzüldüm. İstersen seni en çok zorlayan şeyi anlatabilirsin.",
        "Zor bir gün geçiriyor gibisin. Buradayım; acele etmeden konuşabiliriz.",
        "Yanındayım. Önce seni yoran kısmı birlikte ayırabiliriz.",
    ),
    "positive": (
        "Buna sevindim. Emeğinin karşılığını görmek güzel; sırada ne var?",
        "Harika haber. Bu gelişmede seni en çok mutlu eden ne oldu?",
        "Çok iyi. İstersen bu ivmeyle sonraki adımı da planlayalım.",
    ),
    "help": (
        "Yardım edebilirim. Sohbet etmek için doğrudan yaz, cihaz için /cihaz, ağ için /net kullan.",
        "Komutları görmek için /yardım yazabilirsin; normal cümlelerle de konuşabiliriz.",
        "Bir konu yazman yeterli. Gerekirse yerel araçları veya açık web araştırmasını seçerim.",
    ),
    "time": (
        "Saati öğrenmek için cihaz saatini kontrol edebilirim.",
        "Şu anki zamanı cihazın yerel saatinden okuyabilirim.",
        "Saat sorusunu yerel cihaz saatine göre yanıtlarım.",
    ),
    "date": (
        "Tarihi cihazın yerel takviminden okuyabilirim.",
        "Bugünün tarihini cihaz saatine göre kontrol edebilirim.",
        "Tarih sorusunu yerel cihaz tarihine göre yanıtlarım.",
    ),
    "research": (
        "Bu konu araştırma gerektiriyor. İstersen /ara komutuyla kaynaklı inceleme başlatabilirsin.",
        "Konuyu kaynaklarla incelemek için açıkça araştırmamı isteyebilirsin.",
        "Bu başlıkta kesin cevap için kaynak bakmak daha doğru olur; istersen aramaya başlayalım.",
    ),
    "casual": (
        "Buradayım; günlük bir konudan ya da aklına gelen herhangi bir şeyden konuşabiliriz.",
        "Olur, sohbet edelim. Bugün aklında en çok ne var?",
        "Tabii. Konuyu sen seç, ben konuşmayı aynı bağlamda sürdüreyim.",
    ),
    "affection": (
        "İçten sözlerin için teşekkür ederim. Buradayım ve seni dinlemeye hazırım.",
        "Bunu söylemen çok güzel. Seninle konuşmaktan memnunum.",
        "Güzel düşüncen için teşekkür ederim; istersen sohbete devam edelim.",
    ),
    "planning": (
        "Planı birlikte sadeleştirelim: hedefi, zamanı ve ilk küçük adımı yazalım.",
        "Uygulanabilir bir yol haritası çıkarabiliriz. Önce tek bir hedef seçelim.",
        "Önce neyi tamamlamak istediğini belirleyelim, sonra adımları sıraya koyalım.",
    ),
    "clarification": (
        "Tabii. Konuyu temel fikre ve küçük bir örneğe ayırarak daha sade anlatabilirim.",
        "Teknik ayrıntıyı azaltalım; önce en önemli noktayı kısa ve net açıklayalım.",
        "Anlatımı basitleştirelim. Karışan bölümü yazarsan oradan başlayayım.",
    ),
    "frustration": (
        "Bunun yorucu olduğunu anlıyorum. Son hata mesajını ve çalışmayan adımı ayıralım.",
        "Sakin sakin çözelim. Sorunu küçük bir parçaya bölüp sonucu tek tek kontrol edelim.",
        "Can sıkıcı bir durum; önce son değişikliği geri alıp en küçük testi yapalım.",
    ),
    "concern": (
        "Bunu duyduğuma üzüldüm. Elindeki kesin bilgiyi ayırıp güvendiğin birinden destek alabilirsin.",
        "Endişeni anlıyorum. Acil bir sağlık durumu varsa beklemeden sağlık hizmetlerine başvurmak en güvenlisidir.",
        "Böyle bir belirsizlikte yalnız kalmak zorunda değilsin; güvendiğin biriyle konuşmayı dene.",
    ),
}
CHECKPOINT_FORMAT_VERSION = 3
LEGACY_CHECKPOINT_FORMAT_VERSION = 2


@dataclass(frozen=True)
class TrainingStats:
    processed: int
    total: int
    index: int
    completed: bool


class LocalCorpusTrainer:
    """Feed local text examples to the incremental learner with checkpoints."""

    def __init__(
        self,
        learner: IncrementalLearner,
        source_path: Path,
        *,
        checkpoint_path: Path,
        checkpoint_roots: tuple[Path, ...] = (),
        delay_ms: int = 100,
        reset: bool = False,
    ) -> None:
        self.learner = learner
        self.source_path = Path(source_path).expanduser().resolve()
        self.checkpoint_path = Path(checkpoint_path).expanduser().resolve()
        self.checkpoint_roots = tuple(
            Path(root).expanduser().resolve() for root in checkpoint_roots
        )
        self.delay_seconds = max(0, int(delay_ms)) / 1000
        self._validate_checkpoint_path()
        self.records = self._load_records()
        self.index = 0 if reset else self._load_index()

    def _validate_checkpoint_path(self) -> None:
        allowed_roots = (
            self.source_path.parent,
            Path.home() / ".aven",
            *self.checkpoint_roots,
        )
        for root in allowed_roots:
            try:
                self.checkpoint_path.relative_to(root.resolve())
                return
            except ValueError:
                continue
        raise ValueError(
            "Eğitim checkpoint yolu kaynak klasörünün veya ~/.aven dizininin içinde olmalı."
        )

    def _load_records(self) -> list[Any]:
        with self.source_path.open("r", encoding="utf-8") as source:
            payload = json.load(source)
        if not isinstance(payload, list):
            raise ValueError("Eğitim kaynağı JSON listesi olmalı.")
        return payload

    @staticmethod
    def _prefix_digest(records: list[Any], count: int) -> str:
        digest = hashlib.sha256()
        for record in records[:count]:
            encoded = json.dumps(
                record,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
            digest.update(encoded)
            digest.update(b"\n")
        return digest.hexdigest()

    def _load_index(self) -> int:
        self._validate_checkpoint_path()
        try:
            payload = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, json.JSONDecodeError):
            return 0
        format_version = int(payload.get("format_version", -1))
        if format_version not in {
            LEGACY_CHECKPOINT_FORMAT_VERSION,
            CHECKPOINT_FORMAT_VERSION,
        }:
            return 0
        if payload.get("source") != str(self.source_path):
            return 0
        previous_total = int(payload.get("total", -1))
        if previous_total < 0:
            return 0
        index = max(0, min(int(payload.get("index", 0)), previous_total))
        if index > len(self.records):
            return 0

        if format_version == LEGACY_CHECKPOINT_FORMAT_VERSION:
            # Version 2 checkpoints have no digest. Keep their completed index
            # so the first 1400 Android records are not trained twice.
            return index

        if payload.get("prefix_digest") != self._prefix_digest(self.records, index):
            return 0
        return index

    def _save_checkpoint(self, index: int, completed: bool) -> None:
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "format_version": CHECKPOINT_FORMAT_VERSION,
            "source": str(self.source_path),
            "total": len(self.records),
            "index": index,
            "completed": completed,
            "prefix_digest": self._prefix_digest(self.records, index),
            "updated_at": time.time(),
        }
        temporary = self.checkpoint_path.with_suffix(self.checkpoint_path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary.replace(self.checkpoint_path)

    def _example_text(self, record: Any, index: int) -> tuple[str, str] | None:
        if isinstance(record, str):
            text = record.strip()
            return (text, text) if text else None
        if not isinstance(record, dict):
            return None
        message = str(record.get("text") or record.get("message") or "").strip()
        response = str(record.get("response") or "").strip()
        if not response:
            intent = str(record.get("intent") or "").strip().casefold()
            variants = DEFAULT_INTENT_RESPONSES.get(intent, ())
            response = variants[index % len(variants)] if variants else message
        return (message, response) if message and response else None

    def run(
        self,
        *,
        max_examples: int | None = None,
        stop_event: Event | None = None,
        progress_callback: Callable[[TrainingStats], None] | None = None,
    ) -> TrainingStats:
        processed = 0
        limit = max_examples if max_examples and max_examples > 0 else None
        while self.index < len(self.records):
            if limit is not None and processed >= limit:
                break
            if stop_event is not None and stop_event.is_set():
                break

            example = self._example_text(self.records[self.index], self.index)
            if example is not None:
                self.learner.teach(*example)
            self.index += 1
            processed += 1
            completed = self.index >= len(self.records)
            self._save_checkpoint(self.index, completed)
            if progress_callback is not None:
                progress_callback(
                    TrainingStats(
                        processed=processed,
                        total=len(self.records),
                        index=self.index,
                        completed=completed,
                    )
                )
            if not completed and self.delay_seconds:
                time.sleep(self.delay_seconds)

        return TrainingStats(
            processed=processed,
            total=len(self.records),
            index=self.index,
            completed=self.index >= len(self.records),
        )

