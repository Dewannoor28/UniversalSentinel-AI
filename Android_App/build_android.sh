#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v gradle >/dev/null || { echo 'Install Gradle 8.9, JDK 17 and Android SDK 35 first. See README.' >&2; exit 1; }
gradle --no-daemon assembleDebug
printf 'APK: %s/app/build/outputs/apk/debug/app-debug.apk\n' "$PWD"
