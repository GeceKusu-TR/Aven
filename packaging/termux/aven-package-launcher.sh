#!/data/data/com.termux/files/usr/bin/bash
set -eu

PREFIX="${PREFIX:-/data/data/com.termux/files/usr}"
APP_DIR="$PREFIX/share/aven"

export AVEN_PACKAGE_MODE=1
export AVEN_INSTALL_DIR="$APP_DIR"
export AVEN_LAUNCHER="$PREFIX/bin/aven"

cd "$APP_DIR"
export AVEN_INSTALL_DIR="$APP_DIR"
exec python -m aven "$@"
