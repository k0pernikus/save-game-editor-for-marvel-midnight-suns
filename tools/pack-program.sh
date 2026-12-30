#!/usr/bin/env bash
# shellcheck shell=bash
set -euo pipefail

name="$1"
built="$2"
archives="$PWD/dist/release"

mkdir --parents "$archives"
folders=("$built"/*/)
cp LICENSE "${folders[0]}"
program="$(basename "${folders[0]}")"

case "$RUNNER_OS" in
    Windows)
        (cd "$built" && 7z a -tzip -mx=9 "$archives/$name.zip" "$program")
        ;;
    Linux)
        XZ_OPT=-9 tar --create --xz --directory "$built" --file "$archives/$name.tar.xz" "$program"
        ;;
    *)
        echo "no archive is defined for $RUNNER_OS" >&2
        exit 1
        ;;
esac
