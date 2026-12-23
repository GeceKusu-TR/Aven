# Aven Link: Clone, Build and Pair

`Aven Link`, Aven Core ile ayni ev aginda calisan native Android eslikci
uygulamasidir. Core Python/Termux tarafinda, Link ise telefonda calisir.
Ilk surumde veri akisi yerlidir: **No cloud**, hesap ve uzak relay sunucusu
yoktur.

## 1. Depoyu klonla

Windows PowerShell, Linux veya Termux:

```sh
git clone https://github.com/GeceKusu-TR/Aven.git
cd Aven
```

Daha once klonladiysan:

```sh
cd Aven
git pull --ff-only
```

## 2. Aven Core'u baslat

### Windows

Python 3.10 veya daha yenisini kur. Python ortamini ve cekirdegi hazirla:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
```

Link kimligi icin bir token uret ve ekrana yalnizca sen istediginde cikar:

```powershell
.\.venv\Scripts\python.exe -m aven link-token --show
```

Ciktidaki token'i kopyala. Sonra Core'u yerel agdan erisilebilir sekilde ac:

```powershell
.\.venv\Scripts\python.exe -m aven serve --host 0.0.0.0 --token TOKEN_BURAYA
```

`TOKEN_BURAYA` yerine gercek token'i yaz. Windows Guvenlik Duvari sorarsa
yalnizca guvendigin ozel ag icin TCP `8765` erisimine izin ver.

PC'nin yerel IP adresini gormek icin:

```powershell
ipconfig
```

Telefonda Core adresi `http://PC_IP_ADRESI:8765` biciminde olacak. Ornegin:
`http://192.168.1.20:8765`.

### Termux

Termux'ta Core'u calistirmanin en kolay yolu, Aven kurulum sihirbazini
calistirmaktir:

```sh
pkg update -y
pkg install -y curl
curl -fsSL https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/quick_install.sh | bash
```

Sihirbaz tamamlandiktan sonra:

```sh
aven serve
```

Ayni telefondaki Aven Link icin uygulamadaki kurulum ipucunu da takip
edebilirsin. Core adresi `http://127.0.0.1:8765` olur ve token gerekmez.
Kaynak koddan kurmak isteyenler icin alternatif akista:

```sh
pkg update -y && pkg install -y git python
git clone https://github.com/GeceKusu-TR/Aven.git
cd Aven
bash install.sh
aven serve
```

Aven Link ayni telefonda calisiyorsa Core adresi `http://127.0.0.1:8765` olur ve
token gerekmez. Baska cihaz baglanacaksa Core'u `--host 0.0.0.0 --token
TOKEN_BURAYA` ile ac, Termux cihazinin yerel IP'sini kullan ve ayni Wi-Fi
aginda oldugundan emin ol.

### Aven Link icinden baslatma ve guncelleme

Uygulamanin `Ayarlar` sekmesinde:

- `Core'u Termux'ta baslat`, Termux RunCommandService ile `aven serve`
  komutunu gonderir. Termux dis uygulama komutu izni kapaliysa uygulama
  Termux'u acip hangi iznin verilmesi gerektigini gosterir.
- `GitHub'dan guncelle`, Termux kurulumundaki `install.sh --update` akisini
  Core API'si uzerinden calistirir. Eski Core API'si bu yolu tanimiyorsa
  uygulama ayni guncellemeyi Termux RunCommandService ile baslatir. Guncelleme
  tamamlaninca Core yeniden baslatilir.
- `Aven Core'u yeniden baslat`, cevap donmeden soket kapansa bile uygulamanin
  yeniden saglik kontrolu yapmasini bekler.
- `Aven Link APK'sini indir`, GitHub'daki guncel Android APK'sini telefonun
  `Downloads` klasorune indirir ve indirme bitince Android paket kurucusunu
  acar. Termux gerekmez; Android, "bu kaynaktan yuklemeye izin ver"
  uyarisi gosterirse bu izni Aven Link icin acman gerekir.
- `Aven kaynak paketini indir`, Python Core kaynak ZIP'ini `Downloads` klasorune
  indirir. Bu ZIP Android'de kendi basina calisan bir APK degildir; Core'u
  telefonda calistirmak icin Termux, bilgisayarda calistirmak icin Python
  gerekir.

`aven serve` komutu acik ama `8765` portu zaten doluysa Python traceback
gostermez. Mevcut Aven Core'un kullanilabilecegini bildirir; baska bir servis
portu kullaniyorsa o servisi kapatip komutu yeniden calistir.

### Verified / Rebuild Mode

Aven 9.0 Flash varsayilan olarak `VERIFIED MODE` ile baslar. Aven Link acikken ses
acma ve ses kisma tuslarina ayni anda veya 1,5 saniye icinde sirayla basildiginda
acik bir uyari gosterilir. Uygulama ekranda acik olmalidir; Android arka planda
kapali uygulamaya donanim tusu olayi gondermez.
Onaydan sonra uygulama Core'daki `/api/link/rebuild` yoluna acik onay gonderir;
Core `REBUILD MODE` durumunu cihazdaki `.aven/mode_state.json` dosyasinda tutar
ve uygulama `rebuild_enter.mp3` uyari sesini calar. Bu gecis tek yonludur.

Rebuild Mode yalnizca yerel deney icindir: GitHub guncellemesi okuyup yeni tabani
deneyebilir ama push yapmaz. Kritik hafiza/profil/egitim/kimlik dosyalari icin
silme oncesi uyarilar vardir. Root, Magisk, keyfi shell veya +18/kufur
guvenlik kalkanini kapatma yetkisi vermez.

### Acil durum Core recovery

Core bozulursa Termux'ta `aven .recovery` yardimini acip onceki veya GitHub'daki
`.avn` paketini kurabilirsin:

```sh
aven core install ./aven-7.0.0-recovery.avn
```

Recovery paketi ZIP gibi dogrulanir, SHA-256 ozeti eslesmezse kurulmaz ve eski
Core'u `~/.aven/recovery/backups/` altina alir. Uzak adres yalnizca HTTPS
GitHub'dir; paket script calistirmaz ve GitHub'a push yapmaz.

## 3. Android APK'sini derle

Android SDK ve Java 17 kurulu olmalidir. Proje Android Studio gerektirmez;
Wrapper Gradle'i kendisi kullanir.

Windows:

```powershell
cd android\aven-link
gradlew.bat test
gradlew.bat :app:assembleDebug
```

Linux, macOS veya Termux:

```sh
cd android/aven-link
chmod +x gradlew
./gradlew test
./gradlew :app:assembleDebug
```

Olusan dosya:

```text
android/aven-link/app/build/outputs/apk/debug/app-debug.apk
```

Depoda hazir bulunan debug APK'si icin GitHub'daki
`downloads/Aven-Link-debug.apk` dosyasini kullanabilirsin. Bu dosya imzasiz
test surumudur; yayin dagitimi icin ayrica guvenilir bir imzalama anahtariyla
release APK uretilmelidir.

Tek komutlu yardimcilar da vardir. Bunlar yalnizca test ve APK derler; telefona
kendiliginden kurulum yapmaz:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_aven_link.ps1
```

```sh
bash scripts/build_aven_link.sh
```

## 4. Telefona kur ve eslestir

USB hata ayiklama acik bir cihaz bagliysa Android platform-tools ile acikca
kurabilirsin:

```sh
adb install -r android/aven-link/app/build/outputs/apk/debug/app-debug.apk
```

Uygulamayi acip su alanlari doldur:

1. `Aven Core adresi`: ayni telefon icin `http://127.0.0.1:8765`.
2. `Cihaz adi`: ornegin `Telefon`; uygulama bunu `Aven Telefon` olarak kaydeder.

Bu yerel Termux ekraninda token alani yoktur; Aven Link dogrudan ayni cihazdaki
Core'a baglanir. LAN baglantisi gerekiyorsa terminal/web istemcisinde token
korumasini kullan.

`Baglan` dugmesine bastiginda uygulama Core saglik kontrolu yapar ve baglanti
servisini baslatir. Android ses dosyalarini gostermek icin istenen muzik iznini
ver. Bildirim izni baglantinin arka planda gorunur kalmasi icin kullanilir.

Baglantidan sonra Core tarafinda:

- pil yuzdesi ve sarj durumu,
- toplam/kullanilabilir RAM,
- MediaStore'daki yerel muzik listesi ve calan parca,
- telefondan gonderilen Aven mesajlari

gorulebilir. Muzik ve cihaz bilgisi icin Termux:API kurulmasi gerekmez. Aven
Link yalnizca kullanicinin verdigi Android izinleriyle calisir.

## 5. Guvenlik sinirlari

- Loopback disinda butun Link isteklerinde `X-Aven-Token` zorunludur; ayni
  telefondaki Termux loopback baglantisinda token gerekmez.
- Core, telefondan gelen metni shell komutu olarak calistirmaz.
- Muzik komutlari yalnizca `play`, `pause`, `resume`, `stop`, `next` ve
  `previous` eylemleriyle sinirlidir.
- Aven Link SMS, WhatsApp, root, Magisk veya sistem bolumu erisimi saglamaz.
- Token'i ekran goruntusunde, GitHub'a veya herkese acik bir dosyaya koyma.

## 6. Guncelleme

### Paylasilan GitHub profili

Bir cihazda Core calisirken `/githubprofil ac` komutu, GitHub'daki
`data/remote_profile.json` dosyasini etkinlestirir. Bu, Aven Link'in baglandigi
Core'un motor adini, asistan etiketini, dili, tonu ve guvenli ozellik bayraklarini
cihazlar arasinda ayni tutar. Aven Link sohbet etiketini ve Core saglik adini bu
profil bilgisinden alir.

Profil yalnizca bildirime dayali veridir; uzaktan shell, token, guncelleme
kaynagi, veri yolu, port, paket bagimliligi veya guvenlik kurali degistiremez.
Manifestteki kritik alanlar yok sayilir ve etkinlik olarak raporlanir. Kapatmak
icin `/githubprofil kapat`, zorla yenilemek icin `/githubprofil yenile` kullan.

Core ve Android kaynaklarini yenile:

```sh
cd Aven
git pull --ff-only
```

Sonra APK'yi yeniden derle ve acikca guncelle:

```sh
cd android/aven-link
./gradlew test :app:assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Windows'ta son iki komutta `./gradlew` yerine `gradlew.bat` kullanabilirsin.
Core Termux paketinden kurulduysa ayrica `pkg upgrade aven` komutu kullanilabilir.

## Sorun giderme

**Baglanti kurulamadi:** Core'un calistigini, telefondan Core IP'sine erisildigini,
iki cihazin ayni aga bagli oldugunu ve Windows Guvenlik Duvari'nin TCP `8765`
portunu engellemedigini kontrol et.

**401 yetkisiz:** Core'u baslatirken kullandigin token ile uygulamadaki token
ayni degil. `link-token --show` ile yeniden kopyala; basinda veya sonunda bosluk
olmadigindan emin ol.

**Muzik listesi bos:** Android uygulamasinda muzik iznini ver, sonra uygulamayi
yeniden ac. Dosyanin MediaStore tarafindan gorulebilen yerel bir ses dosyasi
olmasi gerekir.

**APK derlenmiyor:** Java 17 ve Android SDK API 35 kurulumunu kontrol et. SDK
yolu otomatik bulunmazsa `ANDROID_HOME` degiskenini Android SDK klasorune ayarla.

**Termux:API yok:** Bu, Aven Link'in pil/RAM/muzik baglantisini bozmaz. Yalnizca
Termux icindeki eski `/cihaz` veya `/ses` komutlari icin ayri Termux:API yardimci
uygulamasi gerekir.

**`Address already in use`:** `8765` portunda eski bir `aven serve` sureci
calisiyor olabilir. Yeni Core baslatmak yerine Aven Link'te baglanti kontrolunu
yenile; yeni surum bu durumu hata ekranina dusurmeden bildirir.
