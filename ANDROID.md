# Android Termux

Aven, Android'de ilk aşamada native APK değil, Termux üzerinde çalışan terminal
uygulaması olarak kullanılabilir. Bu yaklaşım aynı Python çekirdeğini korur ve
ek bir sunucu ya da ücretli yapay zeka servisi gerektirmez.

## Kurulum

Termux'u resmi F-Droid kaynağından kurduktan sonra tek komutluk sihirbazı çalıştır:

```sh
pkg update -y
pkg install -y curl
curl -fsSL https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/install.sh | bash
```

Sihirbaz `NetoApps Aven Sihirbazı` başlığını gösterir ve şu bileşenleri seçtirir:

- Temel Python motoru (zorunlu)
- Web araştırması (`requests` ve `beautifulsoup4`)
- Güncelleme desteği (`git`)
- Geliştirici araçları (`pytest`)

Kurulum tamamlanınca Aven'i her yerden şu komutla başlat:

```sh
aven
```

Aven içinde `/ayarlar` yazınca güncelleme, kurulum durumu ve çıkış menüsü açılır.
Güncelleme seçeneği, yalnızca ilk kurulumda Git desteği seçildiyse kullanılabilir.
`termux_setup.sh` ve `termux_update.sh` eski kurulumlar için geriye dönük
uyumluluk kısayollarıdır.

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

Native APK ve dokunmatik arayüz bu terminal sürümüne dahil değildir; UI
istenmediği için sonraki aşamada ayrı bir Android ön yüzü olarak eklenebilir.
