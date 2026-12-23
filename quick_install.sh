#!/data/data/com.termux/files/usr/bin/bash
set -eu

# This bootstrap is safe to run from a pipe and does not require a checkout.
RAW_INSTALLER_URL="${AVEN_INSTALLER_URL:-https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/install.sh}"
PACKAGE_REPO="${AVEN_PACKAGE_REPO:-https://raw.githubusercontent.com/GeceKusu-TR/Aven/termux-repo}"

say() { printf '%s\n' "$*"; }
fail() { say "Hata: $*" >&2; exit 1; }

INTERACTIVE=0
if [[ "${AVEN_NONINTERACTIVE:-0}" != "1" && -r /dev/tty ]]; then
    exec 3</dev/tty
    INTERACTIVE=1
fi

ask_yes_no() {
    label="$1"
    default="$2"
    if [[ "$INTERACTIVE" -eq 0 ]]; then
        [[ "$default" = "y" ]]
        return
    fi
    if [[ "$default" = "y" ]]; then suffix="Y/n"; else suffix="y/N"; fi
    printf '%s [%s]: ' "$label" "$suffix"
    answer=""
    IFS= read -r answer <&3 || answer=""
    answer="${answer:-$default}"
    case "$answer" in
        y|Y|evet|EVET) return 0 ;;
        *) return 1 ;;
    esac
}

[[ -n "${PREFIX:-}" ]] || fail "Bu kurulum Termux içinde çalıştırılmalıdır."
command -v pkg >/dev/null 2>&1 || fail "Termux pkg komutu bulunamadı."

say "NetoApps Aven Sihirbazı hazırlanıyor..."

select_components() {
    web_selected=1
    dev_selected=0
    api_selected=1
    model_selected=0

    say ""
    say "Aven bileşenleri"
    say "Bu seçimler kurulum başlamadan alınır; kurulumdan sonra tekrar sorulmaz."
    if ask_yes_no "Web araştırması (requests + BeautifulSoup)" "y"; then
        web_selected=1
    else
        web_selected=0
    fi
    api_selected=1
    say "Aven 9.0 Flash ses ve cihaz özellikleri için Termux:API zorunlu bileşen olarak kurulacak."
    if ask_yes_no "Aven 9.0 Flash sohbet modeli (GitHub'dan yaklaşık 484 MB indirir)" "n"; then
        model_selected=1
    fi
    if ask_yes_no "Geliştirici araçları (pytest)" "n"; then
        dev_selected=1
    fi
}

restart_termux_session() {
    [[ "${AVEN_NO_RESTART:-0}" = "1" ]] && return 0
    prepare_termux_restart || true
    if command -v am >/dev/null 2>&1 && am startservice --user 0 \
        -n com.termux/com.termux.app.RunCommandService \
        -a com.termux.RUN_COMMAND \
        --es com.termux.RUN_COMMAND_PATH "${PREFIX}/bin/aven" \
        --es com.termux.RUN_COMMAND_WORKDIR "$HOME" \
        --ez com.termux.RUN_COMMAND_BACKGROUND false \
        --es com.termux.RUN_COMMAND_SESSION_ACTION 0 >/dev/null 2>&1; then
        say "Kurulum tamamlandı. Termux yeni oturumla Aven'i açıyor..."
        return 0
    fi
    if command -v am >/dev/null 2>&1 && am start -n com.termux/.app.TermuxActivity >/dev/null 2>&1; then
        say "Termux yeniden açıldı. Aven mevcut oturumda başlatılıyor..."
        return 1
    fi
    say "Yeni oturum açılamadı. Aven mevcut oturumda başlatılıyor..."
    return 1
}

prepare_termux_restart() {
    termux_dir="$HOME/.termux"
    properties_file="$termux_dir/termux.properties"
    mkdir -p "$termux_dir"
    if [[ -f "$properties_file" ]] && grep -Eq '^[[:space:]]*allow-external-apps[[:space:]]*=' "$properties_file"; then
        sed -i -E 's/^[[:space:]]*allow-external-apps[[:space:]]*=.*/allow-external-apps = true/' "$properties_file"
    else
        printf '%s\n' 'allow-external-apps = true' >> "$properties_file"
    fi
}

select_components

if ! command -v curl >/dev/null 2>&1; then
    say "Gerekli indirme aracı kuruluyor: curl"
    pkg update -y
    pkg install -y curl
fi

package_has_link_api() {
    link_module="${PREFIX}/share/aven/aven/web_server.py"
    [[ -f "$link_module" ]] || return 1
    grep -Fq "/api/link/health" "$link_module"
}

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
        if package_has_link_api; then
            say "Aven çekirdeği paket olarak kuruldu."
            return 0
        fi
        say "Aven paket deposundaki paket eski; güncel kaynak kurulumuna geçiliyor."
    fi
    return 1
}

install_optional_components() {
    optional_packages=""
    if [[ "$web_selected" -eq 1 || "$dev_selected" -eq 1 ]]; then
        optional_packages="$optional_packages python-pip"
    fi
    if [[ "$api_selected" -eq 1 ]]; then
        optional_packages="$optional_packages termux-api"
    fi
    if [[ -n "$optional_packages" ]]; then
        pkg install -y $optional_packages
    fi
    if [[ "$web_selected" -eq 1 ]]; then
        python -m pip install --progress-bar off \
            --require-hashes --only-binary :all: -r "$PREFIX/share/aven/requirements.txt"
    fi
    if [[ "$dev_selected" -eq 1 ]]; then
        python -m pip install --progress-bar off \
            --require-hashes --only-binary :all: -r "$PREFIX/share/aven/requirements-dev.txt"
    fi
    if [[ "$model_selected" -eq 1 ]]; then
        say "Aven Flash modeli GitHub'dan indiriliyor ve SHA-256 ile doğrulanıyor..."
        (cd "$PREFIX/share/aven" && python -m aven.model_download)
    fi
}

if [[ "${AVEN_SKIP_PACKAGE:-0}" != "1" ]] && install_from_package_repo; then
    install_optional_components
    if restart_termux_session; then
        exit 0
    fi
    exec "${PREFIX}/bin/aven"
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
AVEN_SELECTIONS_PRESET=1 \
AVEN_WEB_SELECTED="$web_selected" \
AVEN_GIT_SELECTED=1 \
AVEN_DEV_SELECTED="$dev_selected" \
AVEN_API_SELECTED="$api_selected" \
AVEN_MODEL_SELECTED="$model_selected" \
bash "$installer_file" "$@"
