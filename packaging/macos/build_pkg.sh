#!/bin/sh
# Package a built install tree as a macOS installer. The tree is already native.
set -eu
TREE=${1:?tree}
OUT=${2:?pkg}
STAGE=$(mktemp -d)
ROOT="$STAGE/root"
mkdir -p "$ROOT/usr/local/adlife" "$ROOT/usr/local/bin"
cp -R "$TREE"/. "$ROOT/usr/local/adlife/"
ln -s ../adlife/bin/adlife "$ROOT/usr/local/bin/adlife"
pkgbuild --root "$ROOT" --identifier org.adlife.lab --version "$(tr -d '[:space:]' < "$TREE/VERSION")" --install-location / "$OUT"
rm -rf "$STAGE"
