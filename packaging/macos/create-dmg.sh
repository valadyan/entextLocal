#!/usr/bin/env bash
set -euo pipefail

APP_PATH="dist/EnText.app"
VERSION="${ENTEXT_VERSION:-0.1.0}"
DMG_PATH="dist/EnText-${VERSION}-macOS.dmg"

if [[ ! -d "$APP_PATH" ]]; then
  echo "Missing $APP_PATH; build it with PyInstaller first." >&2
  exit 1
fi

rm -f "$DMG_PATH"
hdiutil create -volname "EnText" -srcfolder "$APP_PATH" -ov -format UDZO "$DMG_PATH"
printf 'Created %s\n' "$DMG_PATH"
