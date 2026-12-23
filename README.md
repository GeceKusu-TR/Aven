<h1 align="center">AVEN <sup>9.0 Flash</sup></h1>

<p align="center"><strong>LOCAL-FIRST NETOPS</strong><br>Terminal çekirdeği · Android eşlikçisi · Termux</p>

<p align="center">
  <img alt="Kaynak sürümü 9.0.0" src="https://img.shields.io/badge/source-9.0.0-087f8c?style=flat-square">
  <a href="https://github.com/GeceKusu-TR/Aven/releases"><img alt="Son GitHub yayını" src="https://img.shields.io/github/v/release/GeceKusu-TR/Aven?display_name=tag&amp;style=flat-square"></a>
  <a href="https://github.com/GeceKusu-TR/Aven/blob/main/LICENSE"><img alt="MIT lisansı" src="https://img.shields.io/github/license/GeceKusu-TR/Aven?style=flat-square"></a>
  <a href="https://github.com/GeceKusu-TR/Aven/stargazers"><img alt="GitHub yıldızları" src="https://img.shields.io/github/stars/GeceKusu-TR/Aven?style=flat-square"></a>
</p>

<p align="center">
  <img alt="Python çekirdeği" src="https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square">
  <img alt="Android eşlikçisi" src="https://img.shields.io/badge/Android-companion-3ddc84?style=flat-square">
  <img alt="Termux desteği" src="https://img.shields.io/badge/Termux-supported-222222?style=flat-square">
  <img alt="NetOps araçları" src="https://img.shields.io/badge/NetOps-network%20tools-087f8c?style=flat-square">
  <img alt="Yerel hafıza" src="https://img.shields.io/badge/memory-local-59636e?style=flat-square">
</p>

<p align="center"><sub>BUILD / DELIVERY</sub></p>
<p align="center">
  <a href="https://github.com/GeceKusu-TR/Aven/actions/workflows/tests.yml"><img alt="Paket derleme ve Python testleri" src="https://img.shields.io/github/actions/workflow/status/GeceKusu-TR/Aven/tests.yml?branch=main&amp;label=build%20%2B%20tests&amp;style=flat-square&amp;color=087f8c"></a>
  <a href="https://github.com/GeceKusu-TR/Aven/actions/workflows/aven-link.yml"><img alt="Aven Link Android derlemesi" src="https://img.shields.io/github/actions/workflow/status/GeceKusu-TR/Aven/aven-link.yml?branch=main&amp;label=Android%20build&amp;style=flat-square&amp;color=087f8c"></a>
  <a href="https://github.com/GeceKusu-TR/Aven/actions/workflows/codeql.yml"><img alt="CodeQL güvenlik analizi" src="https://img.shields.io/github/actions/workflow/status/GeceKusu-TR/Aven/codeql.yml?branch=main&amp;label=CodeQL&amp;style=flat-square&amp;color=087f8c"></a>
</p>

<p align="center"><sub>SECURITY / QUALITY / SUPPLY CHAIN</sub></p>
<p align="center">
  <a href="https://scorecard.dev/viewer/?uri=github.com/GeceKusu-TR/Aven"><img alt="Canlı OpenSSF Scorecard puanı" src="https://api.scorecard.dev/projects/github.com/GeceKusu-TR/Aven/badge?refresh=1"></a>
  <a href="https://codecov.io/gh/GeceKusu-TR/Aven"><img alt="Canlı Codecov kapsamı" src="https://codecov.io/gh/GeceKusu-TR/Aven/branch/main/graph/badge.svg"></a>
  <a href="https://sonarcloud.io/project/overview?id=GeceKusu-TR_Aven"><img alt="SonarCloud kalite kapısı" src="https://sonarcloud.io/api/project_badges/measure?project=GeceKusu-TR_Aven&amp;metric=alert_status"></a>
  <a href="https://github.com/GeceKusu-TR/Aven/blob/criticality-data/criticality.json"><img alt="OpenSSF Criticality Score, yalnızca GitHub sinyalleri; deps.dev hariç" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FGeceKusu-TR%2FAven%2Fcriticality-data%2Fcriticality-badge.json"></a>
  <a href="https://www.bestpractices.dev/en/projects/18111/baseline-1"><img alt="OpenSSF Baseline Level 1: 100% achieved" src="https://www.bestpractices.dev/projects/18111/baseline"></a>
  <a href="https://github.com/GeceKusu-TR/Aven/blob/main/.github/workflows/release.yml"><img alt="SLSA Build L3 workflow configured; first verified release pending" src="https://img.shields.io/badge/SLSA-Build%20L3%20configured-4aa3a1?style=flat-square"></a>
</p>

<p align="center"><sub>COMMUNITY PULSE / CHAOSS-INSPIRED REPOSITORY SIGNALS</sub></p>
<p align="center">
  <a href="https://www.chaoss.community/kb-metrics-and-metrics-models/"><img alt="GitHub katkıcıları" src="https://img.shields.io/github/contributors/GeceKusu-TR/Aven?label=contributors&amp;style=flat-square&amp;color=59636e"></a>
  <a href="https://www.chaoss.community/kb-metrics-and-metrics-models/"><img alt="Son bir aydaki commit etkinliği" src="https://img.shields.io/github/commit-activity/m/GeceKusu-TR/Aven?label=commits%20%2F%20month&amp;style=flat-square&amp;color=59636e"></a>
  <a href="https://www.chaoss.community/kb-metrics-and-metrics-models/"><img alt="Kapatılan issue sayısı" src="https://img.shields.io/github/issues-closed/GeceKusu-TR/Aven?label=issues%20closed&amp;style=flat-square&amp;color=59636e"></a>
  <a href="https://www.chaoss.community/kb-metrics-and-metrics-models/"><img alt="Son yayın tarihi" src="https://img.shields.io/github/release-date/GeceKusu-TR/Aven?label=last%20release&amp;style=flat-square&amp;color=59636e"></a>
</p>

Aven, harici yapay zeka modeli veya ücretli API kullanmadan çalışan,
NetOps ölçümleri, Türkçe web araştırması, yerel hafıza ve güvenli cihaz
araçlarını ayrı katmanlarda sunan bağımsız bir terminal asistanıdır. Masaüstü
native arayüzü yoktur; terminal veya isteğe bağlı localhost web panelinden
çalışır. NetOps komutları sohbet veya web cevabına dönüşmez; ölçüm sonucu ya da
açık hata döndürür.

Açılışta Aven logosu terminal için gerçek renkli piksel çizimine dönüştürülür.
Logo verisi `data/aven_logo.ansi` dosyasında tutulur; kaynak PNG değişirse Windows'ta
`scripts/build_terminal_logo.ps1` ile yeniden üretilebilir.

Yerel diyalog katmanı `data/turkish_dialogue_corpus.json` içindeki 4.200 Türkçe
örnekle başlar. Bu bir LLM eğitimi değildir; niyet ve kalıp eşleştirmesini
genişletir, internetten gelen cevapların yerine geçmez.

## Kurulum

    py -3.14 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt

Test ve geliştirme araçları için:

    .\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-dev.txt

## Çalıştırma

    .\.venv\Scripts\python.exe main.py

Alternatif paket girişi:

    .\.venv\Scripts\python.exe -m aven

## Localhost Web Arayüzü

Terminal çekirdeği üzerinde mobil öncelikli web panelini açabilirsin:

    .\.venv\Scripts\python.exe -m aven serve

Tarayıcıdan `http://127.0.0.1:8765` adresine git. Panel Android'e özel bir
ekran değildir; Aven çekirdeğine bağlanan responsive web istemcisidir. NetOps,
sohbet, web sayfası okuma, tanılama, Android yetenekleri ve metadata modülleri
aynı localhost API üzerinden çalışır. Panel sohbet uygulaması görünümü yerine
işlem günlüğü, CPU/RAM ölçümleri ve gerçek araç çağrılarını gösteren yerel bir
operasyon konsoludur. Varsayılan bağlantı yalnızca aynı cihazdadır. Yerel ağ
erişimi gerekiyorsa token ile aç:

Yerel sunucuyu Termux'ta kapatmak için çalışan `aven serve` oturumunda `Ctrl+C`
kullanabilirsin. Web panelindeki sohbet alanına `/exit`, `/quit`, `/çık` veya
`kapat` yazıldığında Aven önce yanıtı döndürür, ardından localhost sunucusunu
güvenli şekilde kapatır. Kapatılan sunucuyu yeniden açmak için Termux'ta yine
`aven serve` çalıştırılır.

    .\.venv\Scripts\python.exe -m aven serve --host 0.0.0.0 --token DEGISKEN_TOKEN

Root, sistem dosyası değişikliği ve Magisk enjeksiyonu yapılmaz.

İlk sürüm araştırma sonuçlarını Türkçe Wikipedia'dan alır ve
`%USERPROFILE%\.aven\memory.db` dosyasında yerel olarak saklar. Sana özel profil
`%USERPROFILE%\.aven\profile.json` dosyasında tutulur.

## GitHub profil senkronizasyonu

Birden fazla cihazın aynı görünen Aven profilini kullanması için GitHub'daki
`data/remote_profile.json` dosyası kullanılabilir. Telefonda veya Termux'ta bir
kez `/githubprofil aç` yazıldığında Aven bu dosyayı yalnızca izinli HTTPS GitHub
adresinden okur; sonraki açılışlarda değişiklikleri periyodik olarak denetler.
Motor adı, asistan etiketi, dil, ton ve özellik bayrakları cihazda güncellenir.

Bu dosya çalıştırılabilir kod değildir. Shell komutu, güncelleme adresi, token,
veri yolu, ağ bağlama ayarı, paket bağımlılığı ve +18/küfür güvenlik kuralları
uzaktan değiştirilemez; manifestte gönderilirse raporlanır ve yerelde yok sayılır.
Senkronizasyonu kapatmak için `/githubprofil kapat`, elle yenilemek için
`/githubprofil yenile` yazabilirsin. İnternet veya GitHub yoksa cihaz son geçerli
yerel profili kullanmaya devam eder.

## Verified ve Rebuild Mode

Aven 9.0 Flash normalde `VERIFIED MODE` ile açılır. Android Aven Link uygulamasında
ses açma ve ses kısma tuşlarına aynı anda veya 1,5 saniye içinde sırayla basınca
önce açık bir uyarı gösterilir;
onaydan sonra Core'a `REBUILD MODE` isteği gönderilir ve giriş sesi çalınır.
Bu mod deneysel değişiklikleri yalnızca cihazın yerel `.aven` alanında tutar.

Rebuild Mode'da GitHub güncellemesi yalnızca yeni tabanı okumak/denemek içindir;
cihaz kendiliğinden push yapmaz. Kritik hafıza, profil, eğitim, kimlik ve mod
dosyaları silinmeden önce `CORE - SİLME` uyarısı gösterilir. Root, Magisk,
keyfi shell çalıştırma, gizli uzak komutlar, +18/küfür kalkanını kapatma ve
uygulama içinden geri dönüp korumaları kaldırma desteklenmez.

Android yan tuşları çalışmazsa Termux'ta `aven rebuild` veya sohbet içinde
`/rebuild` yazabilirsin. Enter varsayılan onaydır; `h` ile iptal edilir.

  Rebuild Mode'da yalnızca bu cihaza özel görünen adı değiştirmek için
  `/avenad Nova` yazabilirsin. Bu ayar GitHub'a gönderilmez ve diğer cihazları
  değiştirmez. `/ad Deniz` ise sana nasıl hitap edileceğini değiştirir.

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
Araştırma başarısız olduğunda `LocalSentenceEngine`, dış model indirmeden aday
cümleleri CPU üzerinde puanlar; son oturum ve SQLite hafızasından bağlam alır.
Her yanıtın ardından `IncrementalLearner` yalnızca bir küçük örneği düşük bütçeyle
işler; yanıt kelime/bigram istatistiklerini aynı cihazdaki SQLite dosyasına yazar.
Eğitim corpus'unda `text`/`message` ile `response` alanları varsa bunları gerçek
girdi-cevap çifti olarak kaydeder. Sonraki mesajda kelimeler yeterince eşleşirse
öğrenilmiş cevap, sabit diyalog veya web araştırmasından önce kullanılır. Yalnızca
`intent` içeren eski kayıtlar için yerleşik Türkçe cevap varyasyonları üretilir.
Bu, model ağırlığı eğitimi değil, sunucusuz ve cihazdan cihaza otomatik yayılmayan
kademeli yerel kişiselleştirmedir.

## 9.0 Flash: hızlı çekirdek ve isteğe bağlı sohbet modeli

Aven'in yerel sohbet katmanı önce UTF-8 RiveScript kurallarını çalıştırır. Kural
eşleşmezse, yalnızca isteğe bağlı model dosyası ve çalışma zamanı mevcutsa yerel
sohbet modeli devreye girer. Araştırma web rotasında; NetOps ve cihaz komutları
ayrı, kural tabanlı rotada kalır.

- RiveScript Python makroları kapalıdır; kural dosyaları yerel metin eşleştirme
  ve yanıt şablonları için kullanılır.
- Oturum adı ve son araştırma konusu yanıta aktarılır.
- Model varsayılan kurulumun parçası değildir; ağırlık dosyası Git'e veya Aven Link APK'sına eklenmez.
- Model sohbet gerektiğinde yüklenir; 1.024 token bağlam, iki CPU iş parçacığı ve
  96 token yanıt sınırı kullanır. 60 saniye boşta kalınca kapatılır.
- Android/Linux'ta kullanılabilir bellek 1 GiB altındaysa model yüklenmez; Aven'in
  mevcut hafif yanıtı kullanılır. Bu bir RAM garantisi değildir.
- Kaynak model Qwen3-0.6B'dir. Uygulama adı Aven 9.0 Flash olsa da model kaynağı
  ve lisans bilgisi korunur.

Qwen3-0.6B Q4_K_M GGUF, model içeren tek parça `aven-9.0-fast.avn` Core paketine
konur ve kurulumda `~/.aven/models/qwen3-0.6b-q4_k_m.gguf` konumuna çıkarılır.
Yaklaşık 484 MB model Aven Link APK'sına veya normal Python dağıtımına girmez.
`.avn` arşivi büyük dosyayı belleğe almadan doğrular ve yazar; model SHA-256 bilgisi
manifestte tutulur. Python çalışma zamanı `llama-cpp-python==0.3.38` ayrıca
kurulmalıdır; modelin bulunması tek başına inference çalışma zamanını kurmaz. Model
kullanılırken ağırlıkların dışında çalışma belleği de gerekir. Telefon
üzerindeki Termux derlemesi ve bellek/sıcaklık davranışı ayrıca doğrulanmadan bu
özellik mobilde kararlı/yayına hazır sayılmaz. Modeli kapatmak için
`AVEN_FLASH_ENABLED=0` kullanılabilir.

Model içeren `.avn`, `.github/workflows/publish-aven-fast-bundle.yml` üzerinden
manuel hazırlanır ve tek dosya olarak GitHub Release'e eklenir. Normal APK ve Python
sürüm paketleri model ağırlığını içermez. Upstream Qwen3-0.6B lisans ve kaynak
atıfları release notlarında belirtilir.

Bu ilk 9.0 Flash altyapı adımıdır; yeni konuşma niyetleri ve testleri aynı
`.rive` kural dosyasına eklenerek aşamalı taşınacaktır.

Eski yerel diyalog fallback'ı ile RiveScript'i aynı 18 mesajlık çevrimdışı
senaryoda karşılaştırmak için `python scripts/compare_dialogue_engines.py`
çalıştır. Varsayılan 3 tur sonucu `reports/aven-9-fast-comparison.json`
dosyasına yazar. Anahtar ifade kontrolü cevap kalitesinin nesnel puanı değildir;
latans ve yerel yanıt kapsamı ayrı raporlanır.

## NetOps ve cihaz özellikleri

Aven 9.0 Flash; çekirdeği NetOps'tan ayırmadan cihaz profili, güvenli modül sözleşmesi
ve terminal-localhost ortak oturumuyla çalışır. Harici LLM, ücretli API, root veya
Magisk gerekmez. Cihaz profilini görmek ve localhost erişimini değiştirmek için
`/ayarlar` menüsündeki `Localhost erişimini aç/kapat` seçeneğini kullanabilirsin.

- Cihaz profili işlemci sayısına göre web sonuç bütçesi ve cache süresi seçer; `~/.aven/device_profile.json` içinde saklanır.
- Modüller yalnızca açıkça bildirilmiş komut/sağlayıcı sözleşmesiyle router'a bağlanır; manifest eklentileri kod çalıştırmaz.
- Terminal ve localhost aynı SQLite konuşma geçmişi, son konu ve kaynak snapshot'ını kullanır.

- `/net kontrol`, `/net dns`, `/net ping`, `/net port`, `/net web`, `/net durum`: salt-okuma NetOps ölçümleri.
- `/oku <url>`: script ve stil temizlenmiş tam HTML sayfası okuma.
- `/hafıza ara <metin>`: SQLite FTS5 veya güvenli LIKE yedeğiyle yerel arama.
- `/hatırlat 10 dakika sonra <metin>` ve `/hatırlat yarın 09:30 <metin>`: kalıcı hatırlatıcılar.
- `/dosya indeksle <klasör>`, `/dosya ara <metin>`, `/dosya oku <dosya>`: seçilen klasörde yerel TXT/MD/JSON araması.
- `/doctor`: Python, web ve hafıza durumunu raporlar.
- `/cihaz yetkinlik`: Termux:API özelliklerinin gerçekten kurulu olup olmadığını gösterir.
- `şarkı çal`, `çalan şarkı` veya `/müzik liste`: Termux müzik klasöründeki parçaları numaralı listeler; `/müzik çal <numara>` seçilen parçayı başlatır.
- `/müzik çal <dosya>` ve `/ses durum|ses <0-100>|söyle <metin>`: Termux:API ile yerel ses oynatma, ses seviyesi ve Türkçe TTS. Termux:API yardımcı APK’si yoksa müzik varsayılan Android oynatıcısında açılır.
- `/eklenti`: yalnızca metadata manifestlerini listeler; eklentiler rastgele kod veya shell çalıştıramaz.
- `aven .recovery`: acil durum kurtarma yardımını açar; `aven core install <dosya.avn|GitHub URL>` doğrulanmış Core'u yerel olarak kurar.
- +18 içerik web'e veya hafızaya gönderilmeden engellenir; küfürlü ifade temizlenerek işlenir.

Yerel paneldeki `Etkinlik günlüğü`, her API işleminde yöntemi, yolu, durum
kodunu ve süreyi gösterir. Böylece sohbet, NetOps veya tanılama sırasında
arka planda ne çalıştığı saklanmaz.

## Yerel eğitim modu

Aven 9.0 Flash, yerel eğitim aracını RiveScript yanıt kurallarından ayrı tutar.
Eğitim kayıtları mevcut kişiselleştirme katmanını besler; kendi başına RiveScript
kuralı veya dil modeli ağırlığı üretmez:

```sh
aven train
```

Bu komut varsayılan `data/turkish_dialogue_corpus.json` dosyasını tek örnek
adımlarıyla işler, ilerlemeyi `~/.aven/training_state.json` içine yazar ve
`Ctrl+C` sonrası aynı yerden devam eder. Hızı azaltmak veya sınır koymak için
`aven train --limit 5000 --delay-ms 250 --budget-ms 2` kullanabilirsin. `--limit`
yalnızca mevcut kayıtların bu çalışmada kaç tanesinin işleneceğini belirler; yeni
kayıt üretmez. Korpus büyüdüğünde Aven eski checkpoint'ten devam eder ve eski
kayıtları baştan kopyalamaz. Özel bir
konuşma öğretmek için corpus'a şu biçimde kayıt eklenir:

```json
{"text": "merhaba nasılsın", "response": "İyiyim, senin günün nasıl gidiyor?"}
```

Eğitim biçimi değiştiğinde eski checkpoint otomatik geçersiz kalır; istersen
`aven train --reset` ile baştan da çalıştırabilirsin. Bu işlem sinir ağı ağırlığı
eğitimi değildir; dış model indirmeden yerel kelime/bigram profili ve cevap çiftleri
oluşturur.

## Komutlar

    /ara <konu>       Konuyu internetten araştırır
    /karşılaştır <konu>  Birden fazla kaynağı yan yana özetler
    /oku <url>       Bir web sayfasını temizleyerek okur
    /net kontrol <host>  /net dns <host>  /net ping <host>
    /net port <host> <port>  /net web <url>  /net durum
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
    /hafıza ara <metin>  Yerel kayıtlar içinde arama yapar
    /hatırlat <zaman> <metin>  Hatırlatıcı kaydeder
    /hatırlat liste  Aktif hatırlatıcıları listeler
    /hatırlat kontrol  Vadesi geçen hatırlatıcıları gösterir
    /hatırlat tamam <id>  Hatırlatıcıyı tamamlar
    /dosya indeksle <klasör>  Yerel dosyaları indeksler
    /dosya ara <metin>  İndekste arama yapar
    /dosya oku <dosya>  İndeks kökünde dosya okur
    /doctor           Kurulum ve erişim tanılaması
    /cihaz yetkinlik  Android yeteneklerini gösterir
    /eklenti          Güvenli metadata eklentilerini listeler
    /unut <soru>      Bir araştırma kaydını siler
    /rebuild          Enter onayıyla Rebuild Mode'a geçer
    /temizle          Mevcut sohbet bağlamını temizler
    /durum            Oturum ve hafıza durumunu gösterir
    aven .recovery    Acil durum recovery yardımını açar
    aven core install <dosya.avn|GitHub URL>  Doğrulanmış Core'u yerel kurar
    aven core backups Yerel recovery yedeklerini listeler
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

Termux'ta sohbet ve NetOps aynı kurulumda bulunur. `aven net` ile komut yardımını,
`aven net kontrol example.com` ile tek host için DNS ve HTTPS/443 durumunu gör.
`aven net dns`, `ping`, `port` ve `web` komutları ile aynı tanılamaları ayrı ayrı
çalıştırabilirsin; sohbet içinde `/net ...` karşılıkları vardır. Kontroller hedef
başına sınırlıdır, geniş tarama veya keyfi kabuk komutu çalıştırmaz.

`Aven 9.0 Flash` kurulumu ve `/güncelle` akışı `termux-api` komut paketini otomatik kurar. Pil, müzik,
ses seviyesi ve TTS için Termux:API Android yardımcı uygulamasının da Termux ile
aynı kaynaktan ayrıca kurulması ve izinlerinin verilmesi gerekir; Android bunu
normal bir Termux betiğinin sessizce kurmasına izin vermez.

Paket deposu erişilebiliyorsa kurulum `pkg install aven` olarak tamamlanır ve
sonraki sürümler `pkg upgrade aven` ile alınır. Depo erişilemezse aynı sihirbaz
kaynak kurulumuna geri döner.

    aven

Aven içinden `/ayarlar` ile güncelleme, kurulum durumu ve çıkış seçeneklerine
ulaşabilirsin. `Güncelle` seçeneğini seçip Enter/OK'ye basman yeterlidir; onay
varsayılan olarak evettir. Eski `termux_setup.sh` ve `termux_update.sh` dosyaları geriye
dönük uyumluluk için sihirbazı çağıran kısayollardır.

## Acil durum recovery

`.avn` dosyaları yalnızca `aven/`, `data/`, `web/` ve temel proje dosyalarını
içeren doğrulanmış ZIP arşivleridir. İçlerinde çalıştırılabilir kurulum komutu
yoktur. Paket içindeki her dosya boyut ve SHA-256 özetiyle kontrol edilir; kurulum
öncesinde mevcut Core otomatik olarak `~/.aven/recovery/backups/` altında başka
bir `.avn` yedeğine alınır.

```sh
aven .recovery
aven core install https://github.com/GeceKusu-TR/Aven/releases/download/aven-9.0-fast/aven-9.0-fast.avn
```

Yalnızca HTTPS GitHub adresleri kabul edilir. Kurulum yereldir, GitHub'a push
yapmaz ve kritik dosyaları silmez. Kurulumdan sonra `aven` yeniden başlatılır.

`quick_install.sh`, gerçek bir Magisk modülü değildir ve root istemez. Termux
içinde aynı kolay kurulum akışını sağlar; Aven'in hafıza ve ayar dosyaları
`~/.aven` altında korunur.

## Native Aven Link

Termux çekirdeğinin yanında Android için native bir `Aven Link` eşlikçi
uygulaması da bulunur. Uygulama Android'in kendi `BatteryManager`, RAM,
`MediaStore` ve `MediaPlayer` API'lerini kullanır; Termux:API, root, Magisk,
bulut sunucusu veya üçüncü taraf mesaj uygulaması gerektirmez. Pil, şarj, RAM,
yerel müzik durumu ve Aven mesajları Aven Core'a token korumalı yerel ağ
bağlantısıyla aktarılır.

Kurulum, APK derleme, `git clone`, token eşleştirme ve güncelleme adımları için
[AVEN_LINK.md](AVEN_LINK.md) rehberine bak. Android Studio kullanmadan proje
klasöründe `gradlew.bat :app:assembleDebug` veya `./gradlew :app:assembleDebug`
çalıştırılabilir.
