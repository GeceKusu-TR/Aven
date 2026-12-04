# Aven 3.0

Aven, harici yapay zeka modeli veya ücretli API kullanmadan çalışan,
Türkçe web araştırması ve yerel hafıza odaklı bağımsız bir terminal
asistanıdır. Bilinmeyen sorularda önce ücretsiz DuckDuckGo web sonuçlarına,
sonra Türkçe Wikipedia'ya bakar. Masaüstü arayüzü yoktur; doğrudan terminalden
çalışır. Sonuçları iki kaynaktan birleştirip başlık ve metin alakasına göre
sıralar; düşük alakalı sonuçları cevapta kullanmaz.

Açılışta Aven logosu terminal için gerçek renkli piksel çizimine dönüştürülür.
Logo verisi `data/aven_logo.ansi` dosyasında tutulur; kaynak PNG değişirse Windows'ta
`scripts/build_terminal_logo.ps1` ile yeniden üretilebilir.

Yerel diyalog katmanı `data/turkish_dialogue_corpus.json` içindeki 1.400 Türkçe
örnekle başlar. Bu bir LLM eğitimi değildir; niyet ve kalıp eşleştirmesini
genişletir, internetten gelen cevapların yerine geçmez.

## Kurulum

    py -3.14 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Test ve geliştirme araçları için:

    .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

## Çalıştırma

    .\.venv\Scripts\python.exe main.py

Alternatif paket girişi:

    .\.venv\Scripts\python.exe -m aven

İlk sürüm araştırma sonuçlarını Türkçe Wikipedia'dan alır ve
`%USERPROFILE%\.aven\memory.db` dosyasında yerel olarak saklar. Sana özel profil
`%USERPROFILE%\.aven\profile.json` dosyasında tutulur.

## Sana özel tepkiler

Profil ayarı için komut ezberlemek gerekmez:

    Benim adım Deniz
    Naber deyince İyiyim {ad}, sen nasılsın de

Aven bu bilgileri yerel profil dosyasına kaydeder ve sonraki oturumlarda kullanır.

## Doğal sohbet

Aven; teşekkür, onay, vedalaşma, günlük sohbet, moral ifadeleri, kimlik ve yetenek
sorularını yerel diyalog katmanında işler. 'Ne yapıyorsun?', 'sohbet edelim' ve
'bir şey anlat' gibi cümleler gereksiz web aramasına gönderilmez. Son araştırma
konusu konuşmada tutulur; örneğin
önce bir konu araştırıp sonra `tamam` dediğinde cevap konuya bağlanır. Bu katman
harici LLM kullanmaz; yanıtları bağlama, niyete ve yerel profile göre çeşitlendirir.

## Komutlar

    /ara <konu>       Konuyu internetten araştırır
    /karşılaştır <konu>  Birden fazla kaynağı yan yana özetler
    /yenile <konu>    Önbelleği atlayıp yeniden araştırır
    /kaynaklar        Son araştırmanın kaynaklarını listeler
    /aç <no>          Kaynaklardan birini tarayıcıda açar
    /not <metin>      Yerel SQLite hafızasına not kaydeder
    /notlar           Kayıtlı yerel notları listeler
    /not-sil <id>     Bir yerel notu siler
    /görev sistem durumu       Sistem bilgilerini gösterir
    /görev klasör aç <yol>     Klasör açma isteği oluşturur
    /onayla           Bekleyen güvenli görevi çalıştırır
    /reddet           Bekleyen görevi iptal eder
    /geçmiş           Bu oturumdaki mesajları gösterir
    /aktar [dosya]    Sohbeti Markdown olarak dışa aktarır
    /hafıza           Yerel hafıza kayıt sayısını gösterir
    /unut <soru>      Bir araştırma kaydını siler
    /temizle          Mevcut sohbet bağlamını temizler
    /durum            Oturum ve hafıza durumunu gösterir
    /yardım           Komut listesini gösterir
    /çık              Aven'den çıkar

Korpusu yeniden üretmek için:

    .\.venv\Scripts\python.exe scripts\build_dialogue_corpus.py

## Android (Termux)

Aven'in terminal çekirdeği Windows'a özel değildir. Android'de grafik arayüz
yerine Termux terminaliyle çalışır. Kurulum adımları için [ANDROID.md](ANDROID.md)
dosyasına bakabilirsin.

Klasöre girmeden NetoApps Aven Sihirbazı'nı doğrudan GitHub'dan başlatabilirsin:

    pkg update -y && pkg install -y curl
    curl -fsSL https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/quick_install.sh | bash

Sihirbaz ilk açılışta web araştırması, telefon kontrolleri ve geliştirici
araçlarını seçtirir; seçilen paketleri kurulumun başında tamamlar. Kurulumdan
sonra klasöre girmen veya `bash` komutu yazman gerekmez; Termux yeni bir oturum
açıp Aven'i başlatır ve doğrudan `aven` yazman yeterlidir. Android'in arka plan
izni yeni oturumu engellerse Aven mevcut oturumda otomatik açılır; paket kurulumu
tekrar başlamaz.

Telefon kontrolleri seçeneği `termux-api` komut paketini kurar. Pil ve diğer
telefon verileri için Termux:API Android uygulamasının da Termux ile aynı
kaynaktan ayrıca kurulması gerekir.

Paket deposu erişilebiliyorsa kurulum `pkg install aven` olarak tamamlanır ve
sonraki sürümler `pkg upgrade aven` ile alınır. Depo erişilemezse aynı sihirbaz
kaynak kurulumuna geri döner.

    aven

Aven içinden `/ayarlar` ile güncelleme, kurulum durumu ve çıkış seçeneklerine
ulaşabilirsin. Eski `termux_setup.sh` ve `termux_update.sh` dosyaları geriye
dönük uyumluluk için sihirbazı çağıran kısayollardır.

`quick_install.sh`, gerçek bir Magisk modülü değildir ve root istemez. Termux
içinde aynı kolay kurulum akışını sağlar; Aven'in hafıza ve ayar dosyaları
`~/.aven` altında korunur.
