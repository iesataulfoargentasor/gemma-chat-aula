#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"
APP="../Gemma-Aula.app"
if [[ -e "$APP" && ! -f "$APP/Contents/MacOS/GemmaAdmin" ]]; then exit 1; fi
RES="$APP/Contents/Resources"
BUILD="../build"
mkdir -p "$RES" "$APP/Contents/MacOS" "$BUILD/cache"
swiftc -module-cache-path "$PWD/$BUILD/cache" -target arm64-apple-macosx14.0 -parse-as-library Modelo.swift Vistas.swift Editor.swift Gemma.swift -o "$BUILD/GemmaAdmin"
cp "$BUILD/GemmaAdmin" "$APP/Contents/MacOS/GemmaAdmin"
chmod 700 "$APP/Contents/MacOS/GemmaAdmin"
cp panel.py ../motor/gestionar.py ../motor/web/valle.svg Gemma.icns "$RES"
cp Info.plist "$APP/Contents/"
plutil -lint "$APP/Contents/Info.plist"
codesign --force --sign - --timestamp=none "$APP"
codesign --verify --strict --verbose "$APP"
