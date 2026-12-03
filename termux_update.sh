#!/data/data/com.termux/files/usr/bin/bash
set -eu

PROJECT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$PROJECT_DIR"

git pull --ff-only
pkg install -y python python-pip git libexpat

# Termux Python may be built without ensurepip, so avoid python -m venv here.
python -m pip install --progress-bar off -r requirements.txt
exec python -m aven
