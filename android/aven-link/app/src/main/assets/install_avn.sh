set -eu

SOURCE_URL="${1:-https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/downloads/install.avn}"
command -v pkg >/dev/null 2>&1 || {
    printf '%s\n' "Hata: Bu kurulum Termux'ta çalıştırılmalıdır." >&2
    exit 2
}

pkg install -y python
python -c "import base64; exec(base64.b64decode('${AVEN_INSTALLER_B64}'))" \
    "$SOURCE_URL" "$HOME/.aven/app" "$PREFIX"

nohup "$PREFIX/bin/aven" serve >/dev/null 2>&1 </dev/null &
sleep 1
if command -v am >/dev/null 2>&1; then
    am start -n tr.netoapps.avenlink/.MainActivity >/dev/null 2>&1 || true
fi
