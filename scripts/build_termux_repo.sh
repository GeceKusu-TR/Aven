#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"
OUTPUT="${1:-$ROOT/dist/termux-repo}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
SOURCE_VERSION="$(sed -n 's/^__version__ = "\([^"]*\)"/\1/p' "$ROOT/aven/__init__.py")"
PACKAGE_VERSION="${AVEN_PACKAGE_VERSION:-${SOURCE_VERSION}-1}"
TERMUX_CREATE_PACKAGE_BIN="${TERMUX_CREATE_PACKAGE_BIN:-}"
TERMUX_APT_REPO_BIN="${TERMUX_APT_REPO_BIN:-}"
WORK="$(mktemp -d)"
FILES_DIR="$WORK/files"
DEB_DIR="$WORK/debs"

cleanup() {
    rm -rf "$WORK"
}
trap cleanup EXIT

mkdir -p "$FILES_DIR" "$DEB_DIR"
cp -R "$ROOT/aven" "$FILES_DIR/aven"
find "$FILES_DIR/aven" -type d \( -name __pycache__ -o -name .pytest_cache \) -prune -exec rm -rf {} +
cp "$ROOT/requirements.txt" "$FILES_DIR/requirements.txt"
cp "$ROOT/pyproject.toml" "$FILES_DIR/pyproject.toml"
cp "$ROOT/packaging/termux/aven-package-launcher.sh" "$FILES_DIR/aven-package-launcher"

if [ -z "$TERMUX_CREATE_PACKAGE_BIN" ] || [ -z "$TERMUX_APT_REPO_BIN" ]; then
    "$PYTHON_BIN" -m pip install --disable-pip-version-check --quiet \
        termux-create-package termux-apt-repo
fi

if [ -z "$TERMUX_CREATE_PACKAGE_BIN" ]; then
    TERMUX_CREATE_PACKAGE_BIN="$(command -v termux-create-package || true)"
fi
if [ -z "$TERMUX_APT_REPO_BIN" ]; then
    TERMUX_APT_REPO_BIN="$(command -v termux-apt-repo || true)"
fi

[ -n "$TERMUX_CREATE_PACKAGE_BIN" ] || {
    echo "termux-create-package komutu bulunamadı." >&2
    exit 1
}
[ -n "$TERMUX_APT_REPO_BIN" ] || {
    echo "termux-apt-repo komutu bulunamadı." >&2
    exit 1
}

"$PYTHON_BIN" "$TERMUX_CREATE_PACKAGE_BIN" \
    --files-dir "$FILES_DIR" \
    --control-files-dir "$ROOT/packaging/termux/control" \
    --deb-dir "$DEB_DIR" \
    --pkg-version "$PACKAGE_VERSION" \
    "$ROOT/packaging/termux/manifest.json"

rm -rf "$OUTPUT"
mkdir -p "$OUTPUT"
"$PYTHON_BIN" "$TERMUX_APT_REPO_BIN" "$DEB_DIR" "$OUTPUT" stable main
printf '%s\n' "Termux deposu hazır: $OUTPUT"
