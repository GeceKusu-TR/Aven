# Android Termux

Aven, Android'de ilk aşamada native APK değil, Termux üzerinde çalışan terminal
uygulaması olarak kullanılabilir. Bu yaklaşım aynı Python çekirdeğini korur ve
ek bir sunucu ya da ücretli yapay zeka servisi gerektirmez.

## Kurulum

Termux'u resmi F-Droid kaynağından kurduktan sonra Aven'i klasöre girmeden tek
komutluk sihirbazla kur:

```sh
pkg update -y && pkg install -y curl
curl -fsSL https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/quick_install.sh | bash
```

Bu akış `cd Aven` veya `bash termux_setup.sh` gerektirmez. Sihirbaz güncel
kurulum dosyasını kendisi indirir, tüm bileşen seçimlerini kurulumdan önce
sorar, seçilen paketleri tek seferde kurar ve Aven'i `aven` komutuna bağlar.

Paket deposu erişilebiliyorsa kurulum gerçek Termux paketi olarak tamamlanır:
`pkg install aven`. Sonraki güncellemeler `pkg upgrade aven` üzerinden gelir.
Depo geçici olarak erişilemiyorsa sihirbaz kaynak tabanlı kuruluma otomatik
olarak geri döner.

Sihirbaz `NetoApps Aven Sihirbazı` başlığını gösterir ve şu bileşenleri seçtirir:

- Temel Python motoru (zorunlu)
- Aven 9.0 Fast yerel sohbet runtime'ı (`llama-cpp`; zorunlu)
- Web araştırması (`requests` ve `beautifulsoup4`)
- Termux:API (`termux-api`; Aven 10.0 ses ve telefon özellikleri için zorunlu komut paketi)
- `llama-cpp` (GGUF yerel sohbet runtime'ı; Termux paket bağımlılığı)
- Güncelleme desteği (`git`)
- Geliştirici araçları (`pytest`)

Kurulum tamamlanınca sihirbaz Termux'u yeniden açıp Aven'i otomatik başlatmayı
dener. Bunun için `allow-external-apps` ayarını hazırlar. Android cihazda
"Diğer uygulamaların üzerinde göster" izni kapalıysa yeni terminal oturumu
açılamaz; bu durumda Aven kurulumun sonunda mevcut oturumda otomatik başlar.
Her iki durumda da paket ve Python bağımlılığı kurulumu tekrar edilmez.

`Aven 10.0` kurulumu ve `/güncelle` akışı `termux-api` ile `llama-cpp` paketlerini otomatik kurar. Müzik, ses
seviyesi, pil ve TTS için Termux:API Android yardımcı uygulamasını da Termux ile
aynı kaynaktan ayrıca kurup izinlerini vermelisin; Android güvenliği bu APK'nın
normal bir Termux betiğiyle sessizce yüklenmesine izin vermez. Yardımcı uygulama
kurulu değilse Aven yine açılır; müzik seçimi varsayılan Android oynatıcısına
aktarılır, diğer API özellikleri kullanılabilir olmadığını bildirir.

Aven'i daha sonra her yerden şu komutla başlat:

```sh
aven
```

## Aven 10.0: Qwen sohbet, web araştırması ve birleşik NetOps

Yerel sohbet motoru Aven 9.0 Fast adını taşır ve Qwen3 1.7B Q4_K_M GGUF'nin iki parçasını kullanır:
`qwen3-1.7b-q4_k_m-00001-of-00002.gguf` ve
`qwen3-1.7b-q4_k_m-00002-of-00002.gguf`. Bunlar `~/.aven/models/` içinde olmalı.
Model yaklaşık 1.2 GB'tır ve Aven 10.0 `.avn` paketine dahil edilir. GGUF'nin
sohbet şablonunu llama.cpp seçer. Gemma dosyaları otomatik olarak yedek model
olarak kullanılmaz.

Olgusal sorular Aven'in web araştırması rotasına gider. Cevap, sorguyla eşleşen
kaynak metni bulununca oluşturulur; internet veya ilgili kaynak yoksa tahmin
edilmez. Selamlaşma ve açık sohbet mesajları yerel Qwen modeline gider.

Termux'ta NetOps için ayrı sunucu gerekmez. Aven sohbetinin kullandığı aynı
tanılama motorunu terminalden çalıştır:

```sh
aven net
aven net durum
aven net kontrol example.com
aven net dns example.com
aven net ping example.com
aven net port example.com 443
aven net web https://example.com
```

`kontrol` tek hostta DNS ve HTTPS/443 denetler. Port aralığı taramaz veya sistem
kabuk komutu çalıştırmaz. Sohbet oturumunda `/net kontrol example.com` yazılabilir.

Yerel eğitim profilini cihazda yavaşça işlemek için:

```sh
aven train
```

Eğitim `~/.aven/training_state.json` ile kaldığı yeri korur. `Ctrl+C` ile
durdurabilir, aynı komutla devam edebilirsin. `--delay-ms` işlem aralığını,
`--budget-ms` her örneğin CPU bütçesini, `--limit` bu çalışmadaki örnek sayısını
belirler. Corpus kaydı `text`/`message` ve `response` alanlarını içeriyorsa Aven
gerçek cevap çiftlerini öğrenir; sonraki sohbetlerde eşleşen kelimeler için bu
cevabı web aramasından önce kullanır. Yalnızca `intent` içeren eski kayıtlar için
yerleşik Türkçe cevaplar üretilir. Eski eğitim checkpoint'i yeni biçimle otomatik
yeniden işlenir; elle başlatmak için `aven train --reset` kullanılabilir. Bu, model
ağırlığı eğitimi değil, dış servis olmadan çalışan düşük maliyetli yerel profildir.

Termux çekirdeğinin localhost web arayüzünü açmak için:

```sh
aven serve
```

Telefonda `http://127.0.0.1:8765` adresini aç. Sohbet, NetOps, tanılama,
Android yetenekleri ve web modül manifestleri bu bağlantıda çalışır. Panel,
işlem günlüğü ile CPU/RAM durumunu gösterir; sohbet cevapları dış model
indirmeden cihazdaki yerel Python cümle kurucusuyla hazırlanır. Her cevap sonrası
tek sınırlı öğrenme adımı `memory.db` içindeki yerel istatistikleri günceller;
bu işlem model indirmez ve CPU'yu uzun süre meşgul etmez. Android
tarafında ayrıca sistem arayüzü veya root modülü kurulmaz.

Aven içinde `/ayarlar` yazınca güncelleme, kurulum durumu ve çıkış menüsü açılır.
`Güncelle` seçeneğini seçtikten sonra Enter/OK'ye basman yeterlidir; onay varsayılan
olarak evettir.
Paket kurulumunda güncelleme `pkg update`, `pkg install termux-api` ve `pkg upgrade aven` ile yapılır;
kaynak kurulumunda mevcut Git/arşiv güncellemesi kullanılır.
`termux_setup.sh` ve `termux_update.sh` eski kurulumlar için geriye dönük
uyumluluk kısayollarıdır.

Acil durumda `aven .recovery` yardımını açabilir veya doğrulanmış bir Core
paketini yerel kurabilirsin:

```sh
aven core install https://github.com/GeceKusu-TR/Aven/releases/download/v10.0.0/aven-10.0-fast.avn
```

`.avn` arşivi yalnızca izinli Core dosyalarını taşır; SHA-256 kontrolü yapılır,
önceki Core `~/.aven/recovery/backups/` altına yedeklenir ve GitHub'a yazma
yapılmaz. Aven bozulsa bile bu komutun çalışabilmesi için `aven .recovery`
akışı çekirdek modüllerini yüklemeden açılabilir.

GitHub'daki ortak profilin bu telefonda kullanılmasına izin vermek için Aven
sohbetine `/githubprofil aç` yaz. Bu, `data/remote_profile.json` içindeki motor
adını, asistan etiketini, dili, tonu ve güvenli özellik bayraklarını periyodik
olarak alır. `/githubprofil yenile` hemen denetler, `/githubprofil kapat` yerel
profilde kalır. Shell, token, veri yolu, port ve güvenlik kuralları uzaktan
değiştirilemez.

## Verified / Rebuild Mode

Aven 10.0 varsayılan olarak `VERIFIED MODE` ile çalışır. Aven Link açıkken ses
açma ve ses kısma tuşlarına birlikte basıldığında onay penceresi açılır. Yan
tuşlar çalışmazsa Termux'ta `aven rebuild` yazıp Enter/OK ile onaylayabilirsin.
Onay
verilirse `REBUILD MODE` etkinleşir, giriş uyarı sesi çalar ve bu durum cihazın
yerel Core'unda kalır. Rebuild Mode GitHub'a push yapmaz; güncelleme yalnızca
yerel deneme içindir. Hafıza, profil, eğitim ve kimlik dosyalarında silme öncesi
kritik uyarı gösterilir. Bu mod root, Magisk, keyfi shell veya güvenlik
kalkanlarını kapatma yetkisi vermez.

## Magisk notu

Aven, root veya sistem bölümü gerektirmeyen bir Termux uygulamasıdır. Bu yüzden
gerçek bir Magisk modülü olarak kurulmaz. `quick_install.sh`, Magisk'teki tek
akışlı kurulum hissini güvenli kullanıcı alanında sağlar; telefon root'lu
olmasa da çalışır ve Aven'in hafıza/ayar dosyalarını korur.

## Profil ve hafıza

Profil ve araştırma hafızası Android kullanıcısının ev klasöründeki `.aven`
klasöründe tutulur. Örnek:

```text
$HOME/.aven/profile.json
$HOME/.aven/memory.db
```

Özel tepki tanımlamak için:

```text
Benim adım Deniz
Naber deyince İyiyim {ad}, sen nasılsın de
```

Aven bu bilgileri komut gerektirmeden yerel profil dosyasına kaydeder.

Native dokunmatik eşlikçi uygulama artık `android/aven-link` altında bulunan
Aven Link projesidir. Bu uygulama Termux:API olmadan Android'in pil, RAM ve
MediaStore API'lerini kullanır. APK derleme, kurulum ve Aven Core ile token
eşleştirme adımları için [AVEN_LINK.md](AVEN_LINK.md) dosyasını kullan.
