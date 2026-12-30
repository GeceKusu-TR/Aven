#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
mkdir -p "$temp/home/.aven" "$temp/fake" "$temp/package"
cp "$root/target/release/aven" "$root/rules.json" "$temp/package/"
tar -czf "$temp/host.tar.gz" -C "$temp/package" aven rules.json
hash="$(sha256sum "$temp/host.tar.gz")"; hash="${hash%% *}"
# Test only: substitute a host-native build and local package into a copy.
sed -e "s|^    url=.*|    url='file://$temp/host.tar.gz'|" \
    -e "s|^    expected=.*|    expected='$hash'|" \
    "$root/install-termux.sh" > "$temp/host-installer.sh"
cat > "$temp/fake/uname" <<'MOCK'
#!/bin/sh
printf '%s\n' aarch64
MOCK
chmod +x "$temp/fake/uname"
export HOME="$temp/home" PATH="$temp/fake:$PATH"
printf 'old-state\n' > "$HOME/.aven/old-model"
printf '# existing bashrc\n' > "$HOME/.bashrc"
printf '# existing profile\n' > "$HOME/.profile"
# First install and actual CLI.
. "$temp/host-installer.sh"
test "$(type -t aven)" = function
test "$(aven --version)" = '{"name":"Aven S","version":"11.5.1"}'
printf '%s\n' durum | aven | grep -q '"version":"11.5.1"'
test "$(cat "$HOME/.aven/old-model")" = old-state
# Previous default rule file updates without deleting saved state.
tar -xOf "$root/dist/aven-s-11.5.0-android-aarch64.tar.gz" rules.json > "$HOME/.aven/s-11/rules.json"
. "$temp/host-installer.sh"
cmp "$root/rules.json" "$HOME/.aven/s-11/rules.json"
test -f "$HOME/.aven/s-11/state.json"
# Customized rules are retained, actual routing is checked.
printf '{"schema":1,"rules":[{"input":"bilgi","command":"/status"}]}\n' > "$HOME/.aven/s-11/rules.json"
. "$temp/host-installer.sh"
test "$(cat "$HOME/.aven/s-11/rules.json")" = '{"schema":1,"rules":[{"input":"bilgi","command":"/status"}]}'
printf '%s\n' bilgi | aven | grep -q '"source":"rule"'
# Invalid rules fails before the current executable is replaced.
before="$(sha256sum "$HOME/.aven/s-11/bin/aven")"
printf '{}\n' > "$HOME/.aven/s-11/rules.json"
if . "$temp/host-installer.sh"; then
    printf 'expected failure\n' >&2
    exit 1
fi
test "$(sha256sum "$HOME/.aven/s-11/bin/aven")" = "$before"
test "$(grep -Fc '. "$HOME/.aven/s-11/activate.sh"' "$HOME/.bashrc")" = 1
test "$(grep -Fc '. "$HOME/.aven/s-11/activate.sh"' "$HOME/.profile")" = 1
test "$(bash --noprofile --norc -c '. "$HOME/.bashrc"; type -t aven')" = function
printf '%s\n' 'INSTALLER_CHECKS_OK'
