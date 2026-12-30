#!/usr/bin/env bash
# shellcheck shell=bash
set -euo pipefail

builds="$1"
release="$2"
editor="totally-legit-savegame-editor"

mkdir "$release"
for kind in gui cli; do
    mv "$builds/$editor-$kind-windows/"*.exe "$release/$editor-$kind-windows.exe"
    mv "$builds/$editor-$kind-linux/"* "$release/$editor-$kind-linux"
done
