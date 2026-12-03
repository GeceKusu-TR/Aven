#!/data/data/com.termux/files/usr/bin/bash
set -eu

printf '%s\n' "Eski giriş noktası: NetoApps Aven Sihirbazı açılıyor..."
exec bash "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/install.sh" "$@"
