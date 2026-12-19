#!/usr/bin/env bash
set -eu

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT="$ROOT/android/aven-link"

if [[ ! -x "$PROJECT/gradlew" ]]; then
    echo "Aven Link Gradle Wrapper bulunamadi: $PROJECT/gradlew" >&2
    exit 1
fi

cd "$PROJECT"
./gradlew test :app:assembleDebug
echo "APK hazir: $PROJECT/app/build/outputs/apk/debug/app-debug.apk"
echo "Kurulum otomatik yapilmadi; gerekirse adb install -r ile acikca kur."
