#!/usr/bin/env bash
_aven_s_install() (
    set -eu
    if [ "$(uname -m)" != aarch64 ]; then
        printf '%s\n' 'ERR_ARCH_UNSUPPORTED: Android ARM64 gerekli' >&2
        return 1
    fi
    for tool in curl tar sha256sum mktemp; do
        if ! command -v "$tool" >/dev/null 2>&1; then
            printf 'ERR_TOOL_MISSING: %s\n' "$tool" >&2
            return 1
        fi
    done
    work="$(mktemp -d)" || return 1
    trap 'rm -rf -- "$work"' EXIT
    package="$work/package.tar.gz"
    url='https://raw.githubusercontent.com/GeceKusu-TR/Aven/aven-s-11.5.1/aven-s/dist/aven-s-11.5.1-android-aarch64.tar.gz'
    expected='7f2c591507b9c1ab4831e4ee737d603db90bb63c8d3db84a487987d9d1eb4b06'
    curl -fLsS "$url" -o "$package" || return 1
    printf '%s  %s\n' "$expected" "$package" | sha256sum -c >/dev/null || return 1
    tar -xzf "$package" -C "$work" || return 1
    test -f "$work/aven" || return 1
    test -f "$work/rules.json" || return 1
    target="$HOME/.aven/s-11"
    chmod 755 "$work/aven" || return 1
    version="$("$work/aven" --version)" || return 1
    case "$version" in
        *'"version":"11.5.1"'*) ;;
        *) printf '%s\n' 'ERR_VERSION_MISMATCH' >&2; return 1 ;;
    esac
    selected_rules="$work/rules.json"
    if [ -e "$target/rules.json" ]; then
        old_digest="$(sha256sum "$target/rules.json")" || return 1
        old_digest="${old_digest%% *}"
        if [ "$old_digest" != 'eb05dfceac966200dd4641acd8b6a5be786fc3210dce5d317da88a413f518abf' ]; then
            selected_rules="$target/rules.json"
        fi
    fi
    "$work/aven" --check --rules "$selected_rules" --state-dir "$target" || return 1
    mkdir -p "$target/bin" || return 1
    cp "$work/aven" "$target/bin/aven.new" || return 1
    chmod 755 "$target/bin/aven.new" || return 1
    mv -f "$target/bin/aven.new" "$target/bin/aven" || return 1
    if [ "$selected_rules" = "$work/rules.json" ]; then
        cp "$work/rules.json" "$target/rules.json.new" || return 1
        mv -f "$target/rules.json.new" "$target/rules.json" || return 1
    fi
    cat > "$target/activate.sh.new" <<'ACTIVATE' || return 1
# Aven S 11.5.1
unalias aven 2>/dev/null || :
aven() {
    local executable="$HOME/.aven/s-11/bin/aven"
    if [ "${1-}" = --version ]; then
        "$executable" --version
    else
        if [ "$#" -eq 0 ] && [ -t 0 ]; then
            "$executable" --rules "$HOME/.aven/s-11/rules.json" --ready
        else
            "$executable" --rules "$HOME/.aven/s-11/rules.json" "$@"
        fi
    fi
}
ACTIVATE
    mv -f "$target/activate.sh.new" "$target/activate.sh" || return 1
    login="$HOME/.bash_profile"
    if [ ! -e "$login" ]; then
        if [ -e "$HOME/.bash_login" ]; then
            login="$HOME/.bash_login"
        elif [ -e "$HOME/.profile" ]; then
            login="$HOME/.profile"
        fi
    fi
    marker='. "$HOME/.aven/s-11/activate.sh"'
    for startup in "$HOME/.bashrc" "$login"; do
        if ! [ -f "$startup" ] || ! grep -Fqx "$marker" "$startup"; then
            printf '\n%s\n' "$marker" >> "$startup" || return 1
        fi
    done
)
if _aven_s_install && . "$HOME/.aven/s-11/activate.sh"; then
    printf '%s\n' 'OK: Aven S 11.5.1 kuruldu. Komut: aven'
    unset -f _aven_s_install
else
    printf '%s\n' 'ERR_INSTALL_FAILED' >&2
    unset -f _aven_s_install
    false
fi
