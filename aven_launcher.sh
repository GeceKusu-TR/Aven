#!/data/data/com.termux/files/usr/bin/bash
set -eu

APP_DIR="${AVEN_INSTALL_DIR:-$HOME/.aven/app}"
if [[ ! -f "$APP_DIR/pyproject.toml" ]]; then
    printf '%s\n' "Aven kurulumu bulunamadı. Önce NetoApps Aven Sihirbazı'nı çalıştır."
    exit 1
fi

cd "$APP_DIR"
export AVEN_INSTALL_DIR="$APP_DIR"
exec python -m aven "$@"
