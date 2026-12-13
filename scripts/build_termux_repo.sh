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
MANIFEST="$WORK/manifest.json"

cleanup() {
    rm -rf "$WORK"
}
trap cleanup EXIT

mkdir -p "$FILES_DIR" "$DEB_DIR"
cp -R "$ROOT/aven" "$FILES_DIR/aven"
find "$FILES_DIR/aven" -type d \( -name __pycache__ -o -name .pytest_cache \) -prune -exec rm -rf {} +
cp "$ROOT/requirements.txt" "$FILES_DIR/requirements.txt"
cp "$ROOT/requirements-dev.txt" "$FILES_DIR/requirements-dev.txt"
cp "$ROOT/pyproject.toml" "$FILES_DIR/pyproject.toml"
cp -R "$ROOT/data" "$FILES_DIR/data"
cp -R "$ROOT/web" "$FILES_DIR/web"
cp "$ROOT/packaging/termux/aven-package-launcher.sh" "$FILES_DIR/aven-package-launcher"

if { [[ -z "$TERMUX_CREATE_PACKAGE_BIN" ]] && ! command -v termux-create-package >/dev/null 2>&1; } \
    || { [[ -z "$TERMUX_APT_REPO_BIN" ]] && ! command -v termux-apt-repo >/dev/null 2>&1; }; then
    # termux-apt-repo 0.5 is source-only on PyPI; requirements are SHA-256 pinned.
    "$PYTHON_BIN" -m pip install --disable-pip-version-check --quiet \
        --require-hashes -r "$ROOT/packaging/termux-repo-requirements.txt"
fi

if [[ -z "$TERMUX_CREATE_PACKAGE_BIN" ]]; then
    TERMUX_CREATE_PACKAGE_BIN="$(command -v termux-create-package || true)"
fi
if [[ -z "$TERMUX_APT_REPO_BIN" ]]; then
    TERMUX_APT_REPO_BIN="$(command -v termux-apt-repo || true)"
fi

[[ -n "$TERMUX_CREATE_PACKAGE_BIN" ]] || {
    echo "termux-create-package komutu bulunamadı." >&2
    exit 1
}
[[ -n "$TERMUX_APT_REPO_BIN" ]] || {
    echo "termux-apt-repo komutu bulunamadı." >&2
    exit 1
}

sed \
    -e "s/\"Version\": \"[^\"]*\"/\"Version\": \"$PACKAGE_VERSION\"/" \
    -e "s|  \"installation_prefix\"|  \"files_dir\": \"$FILES_DIR\",\n  \"control_files_dir\": \"$ROOT/packaging/termux/control\",\n  \"deb_dir\": \"$DEB_DIR\",\n  \"installation_prefix\"|" \
    "$ROOT/packaging/termux/manifest.json" > "$MANIFEST"

"$PYTHON_BIN" "$TERMUX_CREATE_PACKAGE_BIN" "$MANIFEST"

rm -rf "$OUTPUT"
mkdir -p "$OUTPUT"
"$PYTHON_BIN" "$TERMUX_APT_REPO_BIN" "$DEB_DIR" "$OUTPUT" stable main
printf '%s\n' "Termux deposu hazır: $OUTPUT"
