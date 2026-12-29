#!/usr/bin/env bash
set -euo pipefail
script="$(cd "$(dirname "$0")" && pwd)/install-termux.sh"
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
mkdir -p "$temp/home/.aven" "$temp/fake"
printf 'old-state\n' > "$temp/home/.aven/old-model"
printf '# existing bashrc\n' > "$temp/home/.bashrc"
printf '# existing profile\n' > "$temp/home/.profile"
cat > "$temp/fake/uname" <<'MOCK'
#!/bin/sh
printf '%s\n' aarch64
MOCK
chmod +x "$temp/fake/uname"
export HOME="$temp/home" PATH="$temp/fake:$PATH"
. "$script"
test "$(type -t aven)" = function
test -x "$HOME/.aven/s-11/bin/aven"
test -f "$HOME/.aven/s-11/rules.json"
test "$(cat "$HOME/.aven/old-model")" = "old-state"
printf '{"schema":1,"rules":[]}\n' > "$HOME/.aven/s-11/rules.json"
. "$script"
test "$(cat "$HOME/.aven/s-11/rules.json")" = '{"schema":1,"rules":[]}'
test "$(grep -Fc '. "$HOME/.aven/s-11/activate.sh"' "$HOME/.bashrc")" = 1
test "$(grep -Fc '. "$HOME/.aven/s-11/activate.sh"' "$HOME/.profile")" = 1
test "$(bash --noprofile --norc -c '. "$HOME/.bashrc"; type -t aven')" = function
# A non-ARM64 host cannot execute the native binary. Replace only the
# isolated test copy with a harmless fixture to verify argument wiring.
cat > "$HOME/.aven/s-11/bin/aven" <<'MOCK'
#!/bin/sh
printf '%s\n' "$@"
MOCK
chmod +x "$HOME/.aven/s-11/bin/aven"
test "$(aven --version)" = "--version"
test "$(aven --state-dir sample)" = "$(printf '%s\n' --rules "$HOME/.aven/s-11/rules.json" --state-dir sample)"
printf '%s\n' 'INSTALLER_CHECKS_OK'
