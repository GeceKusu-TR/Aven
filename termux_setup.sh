#!/data/data/com.termux/files/usr/bin/bash
set -eu

PROJECT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$PROJECT_DIR"

pkg update -y
pkg install -y python git

if [ ! -d .venv ]; then
    python -m venv .venv
fi

. .venv/bin/activate
python -m pip install -r requirements.txt
exec python -m aven
