#!/data/data/com.termux/files/usr/bin/bash
set -eu

# This bootstrap is safe to run from a pipe and does not require a checkout.
RAW_INSTALLER_URL="${AVEN_INSTALLER_URL:-https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/install.sh}"
PACKAGE_REPO="${AVEN_PACKAGE_REPO:-https://raw.githubusercontent.com/GeceKusu-TR/Aven/termux-repo}"

say() { printf '%s\n' "$*"; }
fail() { say "Hata: $*" >&2; exit 1; }

INTERACTIVE=0
if [ "${AVEN_NONINTERACTIVE:-0}" != "1" ] && [ -r /dev/tty ]; then
    exec 3</dev/tty
    INTERACTIVE=1
fi

ask_yes_no() {
    label="$1"
    default="$2"
    if [ "$INTERACTIVE" -eq 0 ]; then
        [ "$default" = "y" ]
        return
    fi
    if [ "$default" = "y" ]; then suffix="Y/n"; else suffix="y/N"; fi
    printf '%s [%s]: ' "$label" "$suffix"
    answer=""
    IFS= read -r answer <&3 || answer=""
    answer="${answer:-$default}"
    case "$answer" in
        y|Y|evet|EVET) return 0 ;;
        *) return 1 ;;
    esac
}

[ -n "${PREFIX:-}" ] || fail "Bu kurulum Termux içinde çalıştırılmalıdır."
command -v pkg >/dev/null 2>&1 || fail "Termux pkg komutu bulunamadı."

say "NetoApps Aven Sihirbazı hazırlanıyor..."

if ! command -v curl >/dev/null 2>&1; then
    say "Gerekli indirme aracı kuruluyor: curl"
    pkg update -y
    pkg install -y curl
fi

install_from_package_repo() {
    source_dir="${PREFIX}/etc/apt/sources.list.d"
    source_file="$source_dir/aven.list"

    if ! curl -fsSL "$PACKAGE_REPO/dists/stable/Release" -o /dev/null; then
        return 1
    fi

    mkdir -p "$source_dir"
    printf 'deb [trusted=yes] %s stable main\n' "$PACKAGE_REPO" > "$source_file"

    say "Aven paket deposu denetleniyor..."
    if pkg update -y && pkg install -y aven; then
        say "Aven çekirdeği paket olarak kuruldu."
        return 0
    fi
    return 1
}

install_optional_components() {
    web_selected=1
    dev_selected=0

    say ""
    say "Aven bileşenleri"
    say "Güncelleme desteği paket yöneticisiyle hazır gelir."
    if ask_yes_no "Web araştırması (requests + BeautifulSoup)" "y"; then
        web_selected=1
    else
        web_selected=0
    fi
    if ask_yes_no "Geliştirici araçları (pytest)" "n"; then
        dev_selected=1
    fi

    if [ "$web_selected" -eq 1 ] || [ "$dev_selected" -eq 1 ]; then
        pkg install -y python-pip
    fi
    if [ "$web_selected" -eq 1 ]; then
        python -m pip install --progress-bar off \
            -r "$PREFIX/share/aven/requirements.txt"
    fi
    if [ "$dev_selected" -eq 1 ]; then
        python -m pip install --progress-bar off \
            -r "$PREFIX/share/aven/requirements-dev.txt"
    fi
}

if [ "${AVEN_SKIP_PACKAGE:-0}" != "1" ] && install_from_package_repo; then
    install_optional_components
    say "Kurulum tamamlandı. Başlatmak için: aven"
    exit 0
fi

say "Termux paket deposu kullanılamadı; quick installer kaynak kurulumuna geçiliyor."

installer_file="$(mktemp)"
cleanup() {
    rm -f "$installer_file"
}
trap cleanup EXIT

say "Güncel Aven sihirbazı indiriliyor..."
curl -fsSL "$RAW_INSTALLER_URL" -o "$installer_file"
chmod +x "$installer_file"
bash "$installer_file" "$@"
