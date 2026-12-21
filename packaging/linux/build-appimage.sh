#!/usr/bin/env bash
set -euo pipefail

VERSION="${ENTEXT_VERSION:-0.1.0}"
ARCH="$(uname -m)"
APPDIR="dist/EnText.AppDir"
APPIMAGE_TOOL="${APPIMAGETOOL:-appimagetool}"

if [[ ! -d dist/EnText ]]; then
  echo "Missing dist/EnText; build it with PyInstaller first." >&2
  exit 1
fi
command -v "$APPIMAGE_TOOL" >/dev/null || { echo "appimagetool not found" >&2; exit 1; }

rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin"
cp -a dist/EnText/. "$APPDIR/usr/bin/"
cp packaging/linux/AppRun "$APPDIR/AppRun"
cp packaging/linux/entext.desktop "$APPDIR/entext.desktop"
cp packaging/linux/entext.svg "$APPDIR/entext.svg"
ln -s usr/bin/EnText "$APPDIR/EnText"
chmod +x "$APPDIR/AppRun" "$APPDIR/usr/bin/EnText"
ARCH="$ARCH" "$APPIMAGE_TOOL" "$APPDIR" "dist/EnText-${VERSION}-Linux-${ARCH}.AppImage"
