#!/usr/bin/env bash
# shellcheck shell=bash
set -euo pipefail

version="$1"
release="$(realpath "$2")"
mkdir --parents "$3"
packed="$(realpath "$3")"

name=totally-legit-savegame-editor
unpacked="$(mktemp --directory)"
trap 'rm --recursive "$unpacked"' EXIT

mkdir --parents "$unpacked/gui" "$unpacked/cli/windows" "$unpacked/cli/linux"
tar --extract --xz --file "$release/$name-gui-linux.tar.xz" --directory "$unpacked/gui"
tar --extract --xz --file "$release/$name-cli-linux.tar.xz" --directory "$unpacked/cli/linux"
unzip -q "$release/$name-cli-windows.zip" -d "$unpacked/cli/windows"

cp "$release/$name-gui-windows.zip" "$packed/$name-$version-Windows.zip"
(cd "$unpacked/gui" && zip --quiet --recurse-paths --symlinks -9 "$packed/$name-$version-Linux.zip" .)
(cd "$unpacked/cli" && zip --quiet --recurse-paths --symlinks -9 "$packed/$name-$version-command-line.zip" .)
