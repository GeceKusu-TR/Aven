# Android Termux

Aven, Android'de ilk aşamada native APK değil, Termux üzerinde çalışan terminal
uygulaması olarak kullanılabilir. Bu yaklaşım aynı Python çekirdeğini korur ve
ek bir sunucu ya da ücretli yapay zeka servisi gerektirmez.

## Kurulum

Termux'u resmi F-Droid kaynağından kurduktan sonra:

```sh
pkg update
pkg upgrade
pkg install python python-pip git libexpat
```

GitHub deposunu telefona indir:

```sh
git clone https://github.com/GeceKusu-TR/Aven.git
cd Aven
bash termux_setup.sh
```

`KULLANICI_ADIN` bölümünü kendi GitHub kullanıcı adınla değiştir.

Kurulum tamamlandıktan sonra Aven’i yeniden başlatmak için:

```sh
bash termux_setup.sh
```

GitHub’a yeni sürüm gönderildiğinde telefonda güncellemek için:

```sh
bash termux_update.sh
```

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
