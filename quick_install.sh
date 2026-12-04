#!/data/data/com.termux/files/usr/bin/bash
set -eu

# This bootstrap is safe to run from a pipe and does not require a checkout.
RAW_INSTALLER_URL="${AVEN_INSTALLER_URL:-https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/install.sh}"
PACKAGE_REPO="${AVEN_PACKAGE_REPO:-https://raw.githubusercontent.com/GeceKusu-TR/Aven/termux-repo}"

say() { printf '%s\n' "$*"; }
fail() { say "Hata: $*" >&2; exit 1; }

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
        say "Aven paket olarak kuruldu. Başlatmak için: aven"
        return 0
    fi
    return 1
}

if [ "${AVEN_SKIP_PACKAGE:-0}" != "1" ] && install_from_package_repo; then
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
