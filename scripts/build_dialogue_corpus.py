"""Build the 4200-example Turkish intent corpus used by Aven 6.0."""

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

EXPANSION_SEEDS = {
    "greeting": (
        "selamlar, bugün buradasın",
        "günaydın aven",
        "iyi akşamlar aven",
        "sana selam vermek istedim",
        "konuşmaya merhaba ile başlayalım",
        "aven, müsait misin",
        "buraya yeni geldim, selam",
        "sana iyi günler dilerim",
        "sohbete başlamak istiyorum",
        "merhaba, beni duyuyor musun",
    ),
    "wellbeing": (
        "bugün keyfin nasıl",
        "kendini iyi hissediyor musun",
        "günün nasıl geçiyor",
        "şu an moralin yerinde mi",
        "bugün enerjin nasıl",
        "iyi durumda mısın",
        "nasıl olduğunu merak ettim",
        "sana nasıl gittiğini soruyorum",
        "bugün sakin misin",
        "kendini nasıl buluyorsun",
    ),
    "thanks": (
        "yardımın için sağ ol",
        "desteğin için teşekkür ederim",
        "çok yardımcı oldun",
        "emeğine sağlık",
        "bunu açıkladığın için sağ ol",
        "cevabın için teşekkürler",
        "yardımını takdir ediyorum",
        "çok makbule geçti",
        "sayende anladım",
        "ilgin için teşekkür ederim",
    ),
    "agreement": (
        "bu plana katılıyorum",
        "söylediğin mantıklı",
        "aynı fikirdeyim",
        "öyle yapalım",
        "devam etmeye hazırım",
        "bu yaklaşımı kabul ediyorum",
        "tam olarak bunu istiyorum",
        "önerin bana uyuyor",
        "kararımız kesin",
        "anlattıklarını kabul ettim",
    ),
    "goodbye": (
        "şimdilik ayrılalım",
        "sohbeti burada bitirelim",
        "daha sonra konuşuruz",
        "ben artık çıkıyorum",
        "sonra yeniden görüşelim",
        "şimdilik sana veda ediyorum",
        "bugünlük bu kadar yeter",
        "birazdan dönerim",
        "kendine dikkat et",
        "konuşmayı kapatabiliriz",
    ),
    "identity": (
        "kendini kısaca anlatır mısın",
        "senin görevin nedir",
        "hangi asistan olduğunu söyle",
        "Aven adının anlamı ne",
        "seni kim geliştirdi",
        "hangi amaçla çalışıyorsun",
        "senin hakkında bilgi ver",
        "nasıl bir yardımcı olduğunu anlat",
        "yerel çalışan bir asistan mısın",
        "sistemdeki rolün nedir",
    ),
    "capability": (
        "hangi işleri yapabilirsin",
        "telefon konusunda yardımcı olur musun",
        "ağ sorunlarını inceleyebilir misin",
        "dosyalarla çalışabilir misin",
        "sorularımı anlayabilir misin",
        "bana bir plan hazırlayabilir misin",
        "yerel hafızayı kullanıyor musun",
        "internetten kaynak bulabilir misin",
        "doğal cümlelerle konuşabilir misin",
        "cihaz durumunu kontrol eder misin",
    ),
    "empathy": (
        "bugün kendimi kötü hissediyorum",
        "biraz moral desteğine ihtiyacım var",
        "çok yorucu bir gün oldu",
        "içim hiç rahat değil",
        "kendimi yalnız hissediyorum",
        "bu durum beni üzdü",
        "çok stresliyim",
        "aklım çok karışık",
        "biraz konuşmaya ihtiyacım var",
        "bugün hiçbir şey yolunda gitmedi",
    ),
    "positive": (
        "bugün güzel bir haber aldım",
        "kendimle gurur duyuyorum",
        "işler beklediğimden iyi gitti",
        "çok güzel bir gün geçiriyorum",
        "hedefime biraz daha yaklaştım",
        "bu gelişme beni mutlu etti",
        "sonuçtan gerçekten memnunum",
        "harika bir şey başardım",
        "bugün içim umut dolu",
        "çabamın karşılığını aldım",
    ),
    "help": (
        "nereden başlayacağımı bilmiyorum",
        "bana yol gösterebilir misin",
        "bu konuda desteğe ihtiyacım var",
        "kullanım şeklini açıklar mısın",
        "adım adım yardımcı olur musun",
        "hangi seçeneği kullanmalıyım",
        "bir sorunu çözmem gerekiyor",
        "bunu nasıl yapacağımı anlat",
        "özellikleri hakkında bilgi ver",
        "yardım isteğimi dinler misin",
    ),
    "time": (
        "telefonumda saat kaç",
        "şu anki zamanı öğrenebilir miyim",
        "saat bilgisini kontrol et",
        "geç oldu mu",
        "zamanı söyler misin",
        "yerel saat nedir",
        "şimdiki saati göster",
        "saat bilgisini ver",
        "şu an hangi saatteyiz",
        "vakit kaç oldu",
    ),
    "date": (
        "telefonumda bugün hangi tarih",
        "tarihi kontrol eder misin",
        "bugün ayın kaçı",
        "takvimde hangi gündeyiz",
        "şu anın tarihini söyle",
        "bugünün gününü öğrenmek istiyorum",
        "tarih bilgisini göster",
        "hangi aydayız",
        "bugün ne zaman",
        "yerel tarihi söyler misin",
    ),
    "research": (
        "bu konu hakkında kaynak bul",
        "bana ayrıntılı bilgi getir",
        "konuyu araştırıp anlat",
        "bunun anlamını açıklar mısın",
        "bu olay hakkında ne biliyoruz",
        "güvenilir bilgi arıyorum",
        "bu soruya kaynaklı cevap ver",
        "konunun geçmişini incele",
        "bana bu başlığı açıkla",
        "bu konuda araştırma yap",
    ),
    "casual": (
        "biraz laflayalım mı",
        "günlük bir şeylerden konuşalım",
        "aklımdan geçenleri anlatmak istiyorum",
        "sakin sakin sohbet edelim",
        "bugün ne konuşsak",
        "muhabbet için buradayım",
        "bana eşlik eder misin",
        "bir konu seçip konuşalım",
        "kafamı dağıtmak istiyorum",
        "serbestçe konuşabilir miyiz",
    ),
}

EXPANSION_SUFFIXES = (
    "",
    " lütfen",
    " aven",
    " bugün",
    " şimdi",
    " Türkçe anlat",
    " biraz aç",
    " kısa cevap ver",
    " doğal biçimde anlat",
    " anlaşılır yaz",
)

NEW_DIALOGUE_SEEDS = {
    "affection": (
        "sana karşı güzel duygular besliyorum",
        "seni sevdiğimi söylemek istiyorum",
        "iyi ki varsın, seninle konuşmak güzel",
        "seni özlediğimi fark ettim",
        "seninle konuşmak bana iyi geliyor",
        "çok tatlı ve anlayışlısın",
        "burada olmanı takdir ediyorum",
        "sana içten bir teşekkür ve sevgi göndermek istiyorum",
    ),
    "planning": (
        "bugün için bir plan çıkaralım",
        "hedefime ulaşmak için plan yapalım",
        "bu işi adımlara bölerek planlayalım",
        "önümüzdeki hafta için program hazırlayalım",
        "nereden başlayacağımı planlamak istiyorum",
        "bana uygulanabilir bir yol haritası hazırla",
        "günüme düzen vermek için bir plan lazım",
        "bu projeyi birlikte planlayabilir miyiz",
    ),
    "clarification": (
        "bunu daha sade şekilde açıklar mısın",
        "anlatılan kısmı daha basit söyler misin",
        "bu konuyu anlaşılır biçimde yeniden anlat",
        "kafam karıştı, adım adım açıkla",
        "teknik kelimeler olmadan anlatabilir misin",
        "aynı şeyi daha kolay bir dille söyler misin",
        "buradaki noktayı biraz daha açar mısın",
        "cevabını kısa ve net hale getir",
    ),
    "frustration": (
        "bu hata beni çıldırtıyor",
        "ne denediysem çalışmadı ve çok sinirlendim",
        "bu sorun yüzünden artık çok yoruldum",
        "program yine bozuldu, gerçekten bıktım",
        "hiçbir şey istediğim gibi çalışmıyor",
        "bu durum karşısında ne yapacağımı şaşırdım",
        "aynı hatayı görmek beni çok geriyor",
        "sorunu çözemediğim için moralim bozuldu",
    ),
    "concern": (
        "kardeşim hastanede, çok endişeliyim",
        "annem için kaygılanıyorum",
        "babamın durumu beni korkutuyor",
        "kötü bir haber aldım ve ne yapacağımı bilmiyorum",
        "yakınım zor bir dönemden geçiyor",
        "içimde büyük bir endişe var",
        "birinin sağlığı için çok kaygılıyım",
        "bu belirsizlik beni huzursuz ediyor",
    ),
}

NEW_DIALOGUE_SUFFIXES = (
    "",
    " lütfen",
    " aven",
    " bugün",
    " şimdi",
    " biraz",
    " açıkça",
    " sakin biçimde",
    " mümkünse",
    " benimle",
    " birlikte",
    " adım adım",
    " tekrar",
    " kısa biçimde",
    " doğal bir dille",
    " Türkçe",
    " bu konuda",
    " rica etsem",
    " hemen",
    " ayrıntılı olarak",
)

BONUS_INTENTS = (
    "greeting",
    "wellbeing",
    "thanks",
    "agreement",
    "goodbye",
    "identity",
)


def build() -> list[dict[str, str]]:
    def expand(seeds_by_intent, suffixes):
        return [
            {"text": f"{seed}{suffix}", "intent": intent}
            for intent, seeds in seeds_by_intent.items()
            for seed in seeds
            for suffix in suffixes
        ]

    base_rows = expand(SEEDS, SUFFIXES)
    expansion_rows = expand(EXPANSION_SEEDS, EXPANSION_SUFFIXES)
    bonus_seeds = {
        intent: tuple(
            f"{seed} üzerine konuşalım" for seed in EXPANSION_SEEDS[intent]
        )
        for intent in BONUS_INTENTS
    }
    bonus_rows = expand(bonus_seeds, EXPANSION_SUFFIXES)
    new_dialogue_rows = expand(NEW_DIALOGUE_SEEDS, NEW_DIALOGUE_SUFFIXES)
    rows = base_rows + expansion_rows + bonus_rows + new_dialogue_rows
    assert len(base_rows) == 1400
    assert len(expansion_rows) == 1400
    assert len(bonus_rows) == 600
    assert len(new_dialogue_rows) == 800
    assert len(rows) == 4200
    return rows


if __name__ == "__main__":
    destination = Path(__file__).resolve().parent.parent / "data" / "turkish_dialogue_corpus.json"
    destination.write_text(
        json.dumps(build(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Turkish dialogue corpus ready: {len(build())} examples")
