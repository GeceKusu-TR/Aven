#!/data/data/com.termux/files/usr/bin/bash
set -eu

REPO_URL="${AVEN_REPO_URL:-https://github.com/GeceKusu-TR/Aven.git}"
ARCHIVE_URL="${AVEN_ARCHIVE_URL:-https://github.com/GeceKusu-TR/Aven/archive/refs/heads/main.tar.gz}"
AVEN_ROOT="${AVEN_HOME:-$HOME/.aven}"
INSTALL_DIR="${AVEN_INSTALL_DIR:-$AVEN_ROOT/app}"
CONFIG_FILE="$AVEN_ROOT/install.conf"
PREFIX_BIN="${PREFIX:-$HOME/.local}/bin"
LAUNCHER_PATH="$PREFIX_BIN/aven"
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
MODE="install"
LAUNCH=1

for arg in "$@"; do
    case "$arg" in
        --update) MODE="update" ;;
        --no-launch) LAUNCH=0 ;;
        --help)
            printf '%s\n' "NetoApps Aven Sihirbazı" "Kullanım: bash install.sh [--update] [--no-launch]"
            exit 0
            ;;
        *) printf '%s\n' "Bilinmeyen seçenek: $arg" >&2; exit 2 ;;
    esac
done

say() { printf '%s\n' "$*"; }
fail() { say "Hata: $*" >&2; exit 1; }

[[ -n "${PREFIX:-}" ]] || fail "Bu paket Termux için hazırlanmıştır."
command -v pkg >/dev/null 2>&1 || fail "Termux pkg komutu bulunamadı."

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
    if [[ "$default" = "y" ]]; then
        suffix="Y/n"
    else
        suffix="y/N"
    fi
    printf '%s [%s]: ' "$label" "$suffix"
    answer=""
    IFS= read -r answer <&3 || answer=""
    answer="${answer:-$default}"
    case "$answer" in
        y|Y|evet|EVET) return 0 ;;
        *) return 1 ;;
    esac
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

restart_termux_session() {
    [[ "${AVEN_NO_RESTART:-0}" = "1" ]] && return 1
    prepare_termux_restart || true
    if command -v am >/dev/null 2>&1 && am startservice --user 0 \
        -n com.termux/com.termux.app.RunCommandService \
        -a com.termux.RUN_COMMAND \
        --es com.termux.RUN_COMMAND_PATH "$LAUNCHER_PATH" \
        --es com.termux.RUN_COMMAND_WORKDIR "$INSTALL_DIR" \
        --ez com.termux.RUN_COMMAND_BACKGROUND false \
        --es com.termux.RUN_COMMAND_SESSION_ACTION 0 >/dev/null 2>&1; then
        say "Termux yeni oturumla Aven'i açıyor..."
        return 0
    fi
    if command -v am >/dev/null 2>&1 && am start -n com.termux/.app.TermuxActivity >/dev/null 2>&1; then
        say "Termux yeniden açıldı; Aven mevcut oturumda başlatılıyor..."
        return 1
    fi
    return 1
}

copy_project() {
    source_dir="$1"
    include_git="$2"
    if [[ "$(CDPATH= cd -- "$source_dir" && pwd)" = "$(CDPATH= cd -- "$INSTALL_DIR" && pwd)" ]]; then
        return
    fi
    mkdir -p "$INSTALL_DIR"
    for item in "$source_dir"/* "$source_dir"/.[!.]* "$source_dir"/..?*; do
        [[ -e "$item" ]] || continue
        name="${item##*/}"
        case "$name" in
            .venv|.pytest_cache|__pycache__) continue ;;
            .git)
                [[ "$include_git" -eq 1 ]] || continue
                ;;
        esac
        cp -R "$item" "$INSTALL_DIR/"
    done
}

download_project() {
    temp_dir="$(mktemp -d)"
    trap 'rm -rf "$temp_dir"' EXIT
    mkdir -p "$temp_dir/repo"
    if [[ "$GIT_SELECTED" -eq 1 ]] && command -v git >/dev/null 2>&1; then
        git clone --depth 1 "$REPO_URL" "$temp_dir/repo" >/dev/null
        copy_project "$temp_dir/repo" 1
    else
        curl -fsSL "$ARCHIVE_URL" | tar -xz -C "$temp_dir/repo" --strip-components=1
        copy_project "$temp_dir/repo" 0
    fi
}

acquire_project() {
    if [[ "$MODE" = "update" ]]; then
        if [[ -d "$INSTALL_DIR/.git" ]] && command -v git >/dev/null 2>&1; then
            git -C "$INSTALL_DIR" pull --ff-only
        else
            download_project
        fi
    elif [[ -f "$SCRIPT_DIR/pyproject.toml" && -f "$SCRIPT_DIR/aven/__main__.py" ]]; then
        copy_project "$SCRIPT_DIR" "$GIT_SELECTED"
    else
        download_project
    fi
}

install_packages() {
    packages="python python-pip curl tar"
    if [[ "$GIT_SELECTED" -eq 1 ]]; then packages="$packages git"; fi
    if [[ "$API_SELECTED" -eq 1 ]]; then packages="$packages termux-api"; fi
    pkg install -y $packages
}

install_selected_dependencies() {
    cd "$INSTALL_DIR"
    if [[ "$WEB_SELECTED" -eq 1 ]]; then
        python -m pip install --progress-bar off --require-hashes --only-binary :all: -r requirements.txt
    fi
    if [[ "$DEV_SELECTED" -eq 1 ]]; then
        python -m pip install --progress-bar off --require-hashes --only-binary :all: -r requirements-dev.txt
    fi
}

install_flash_model() {
    [[ "$MODEL_SELECTED" -eq 1 ]] || return 0
    say "Aven 9.0 Flash modeli GitHub'dan indiriliyor (yaklaşık 484 MB)..."
    cd "$INSTALL_DIR"
    python -m aven.model_download
}

write_config() {
    mkdir -p "$AVEN_ROOT"
    {
        printf 'web=%s\n' "$WEB_SELECTED"
        printf 'git=%s\n' "$GIT_SELECTED"
        printf 'dev=%s\n' "$DEV_SELECTED"
        printf 'api=%s\n' "$API_SELECTED"
        printf 'model=%s\n' "$MODEL_SELECTED"
        printf 'install_dir=%s\n' "$INSTALL_DIR"
    } > "$CONFIG_FILE"
}

create_launcher() {
    mkdir -p "$PREFIX_BIN"
    cp "$INSTALL_DIR/aven_launcher.sh" "$LAUNCHER_PATH"
    chmod +x "$LAUNCHER_PATH"
}

if [[ "$MODE" = "update" ]]; then
    [[ -f "$CONFIG_FILE" ]] && . "$CONFIG_FILE" || true
    WEB_SELECTED="${web:-1}"
    GIT_SELECTED="${git:-1}"
    DEV_SELECTED="${dev:-0}"
    API_SELECTED=1
    MODEL_SELECTED="${model:-0}"
else
    say ""
    say "NetoApps Aven Sihirbazı"
    say "──────────────────────"
    say "Aven yerel çalışan, model ve sunucu gerektirmeyen terminal asistanıdır."
    say ""
    say "Temel Python motoru her zaman kurulur."
    if [[ "${AVEN_SELECTIONS_PRESET:-0}" = "1" ]]; then
        WEB_SELECTED="${AVEN_WEB_SELECTED:-1}"
        GIT_SELECTED="${AVEN_GIT_SELECTED:-1}"
        DEV_SELECTED="${AVEN_DEV_SELECTED:-0}"
        API_SELECTED=1
        if [[ -n "${AVEN_MODEL_SELECTED:-}" ]]; then
            MODEL_SELECTED="$AVEN_MODEL_SELECTED"
        elif ask_yes_no "Aven 9.0 Flash sohbet modeli (GitHub'dan yaklaşık 484 MB indirir)" "n"; then
            MODEL_SELECTED=1
        else
            MODEL_SELECTED=0
        fi
    else
        if ask_yes_no "Web araştırması (requests + BeautifulSoup)" "y"; then WEB_SELECTED=1; else WEB_SELECTED=0; fi
        if ask_yes_no "Güncelleme desteği (Git)" "y"; then GIT_SELECTED=1; else GIT_SELECTED=0; fi
        API_SELECTED=1
        if ask_yes_no "Aven 9.0 Flash sohbet modeli (GitHub'dan yaklaşık 484 MB indirir)" "n"; then MODEL_SELECTED=1; else MODEL_SELECTED=0; fi
        say "Aven 9.0 Flash ses ve cihaz özellikleri için Termux:API zorunlu bileşen olarak kurulacak."
        if ask_yes_no "Geliştirici araçları (pytest)" "n"; then DEV_SELECTED=1; else DEV_SELECTED=0; fi
    fi
fi

pkg update -y
install_packages
acquire_project
install_selected_dependencies
install_flash_model
write_config
create_launcher

say ""
say "Kurulum tamamlandı. Artık yalnızca 'aven' yazman yeterli."
say "Ayarlar: /ayarlar | Güncelle: /güncelle | Çıkış: /çık"

if [[ "$LAUNCH" -eq 1 && "$MODE" = "install" ]]; then
    if ! restart_termux_session; then
        exec "$LAUNCHER_PATH"
    fi
fi
