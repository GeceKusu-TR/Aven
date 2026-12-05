"""Build the fixed-size Turkish intent corpus used by Aven."""

from __future__ import annotations

import json
from pathlib import Path


SEEDS = {
    "greeting": (
        "merhaba", "selam", "hey", "günaydın", "iyi akşamlar",
        "iyi geceler", "hoş geldin", "merhaba aven", "selam aven", "aven merhaba",
    ),
    "wellbeing": (
        "naber", "ne haber", "nasılsın", "iyi misin", "keyfin nasıl",
        "nasıl gidiyor", "merhaba nasılsın", "bugün nasılsın", "aven nasılsın", "iyi hissediyor musun",
    ),
    "thanks": (
        "teşekkürler", "teşekkür ederim", "sağ ol", "çok sağ ol", "eyvallah",
        "yardımın için teşekkürler", "minnettarım", "çok teşekkür ederim", "eline sağlık", "sağolasın",
    ),
    "agreement": (
        "evet", "tamam", "olur", "peki", "anladım",
        "anlaşıldı", "haklısın", "doğru", "aynen", "devam edelim",
    ),
    "goodbye": (
        "görüşürüz", "hoşça kal", "bay bay", "kendine iyi bak", "sonra görüşürüz",
        "şimdilik hoşça kal", "kapatabiliriz", "ben kaçıyorum", "iyi geceler", "yarın görüşürüz",
    ),
    "identity": (
        "sen kimsin", "adın ne", "kendini tanıt", "sen nesin", "aven nedir",
        "kimsin aven", "hangi asistansın", "bana kendinden bahset", "seni tanıyabilir miyim", "ismin ne",
    ),
    "capability": (
        "ne yapabiliyorsun", "bana yardım eder misin", "yardımcı olabilir misin", "hangi özelliklerin var", "neleri biliyorsun",
        "bana nasıl yardımcı olursun", "ne işe yararsın", "yeteneklerin neler", "soruları cevaplayabilir misin", "araştırma yapabilir misin",
    ),
    "empathy": (
        "canım sıkkın", "canım sıkılıyor", "canım sıkıldı", "sıkılıyorum", "sıkıldım",
        "moralim bozuk", "sinirliyim", "üzgünüm", "kötü hissediyorum", "bunaldım",
    ),
    "positive": (
        "çok mutluyum", "harikayım", "süperim", "iyi hissediyorum", "başardım",
        "çok sevindim", "keyfim yerinde", "bugün çok iyiyim", "mükemmel hissediyorum", "güzel haberim var",
    ),
    "help": (
        "yardım", "komutlar", "ne yapabilirsin", "bana yardım et", "yardım lazım",
        "nasıl kullanılır", "özellikleri göster", "yardım menüsü", "hangi komutlar var", "başlayalım",
    ),
    "time": (
        "saat kaç", "şu an saat kaç", "saati söyler misin", "zaman nedir", "şimdiki saat",
        "bana saati söyle", "saat bilgisi", "kaç oldu", "şu an kaç", "saat öğrenmek istiyorum",
    ),
    "date": (
        "tarih ne", "bugün tarih ne", "bugünün tarihi", "hangi gündeyiz", "bugün ayın kaçı",
        "tarihi söyler misin", "şu an hangi tarih", "takvimde bugün", "bugün ne zaman", "günü söyler misin",
    ),
    "research": (
        "nedir", "ne demek", "hakkında bilgi ver", "bilgi bul", "araştır",
        "kimdir", "nerede", "ne zaman", "nasıl çalışır", "kaç tane",
    ),
    "casual": (
        "ne yapıyorsun", "sıkıldım", "sohbet edelim", "biraz konuşalım", "bugün ne yapalım",
        "aklına ne geliyor", "bir şey anlat", "konuşacak mısın", "boş musun", "muhabbet edelim",
    ),
}

SUFFIXES = (
    "",
    " lütfen",
    " aven",
    " şimdi",
    " bugün",
    " ya",
    " bana cevap ver",
    " kısaca",
    " Türkçe olarak",
    " rica etsem",
)


def build() -> list[dict[str, str]]:
    rows = [
        {"text": f"{seed}{suffix}", "intent": intent}
        for intent, seeds in SEEDS.items()
        for seed in seeds
        for suffix in SUFFIXES
    ]
    assert len(rows) == 1400
    return rows


if __name__ == "__main__":
    destination = Path(__file__).resolve().parent.parent / "data" / "turkish_dialogue_corpus.json"
    destination.write_text(
        json.dumps(build(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Turkish dialogue corpus ready: {len(build())} examples")
