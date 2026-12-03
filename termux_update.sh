#!/data/data/com.termux/files/usr/bin/bash
set -eu

printf '%s\n' "Eski giriş noktası: Aven güncellemesi başlatılıyor..."
exec bash "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/install.sh" --update "$@"
