#!/usr/bin/env bash
# shellcheck shell=bash
set -euo pipefail

title="Totally Legit Savegame Editor for Marvel's Midnight Suns"
folder="$(dirname "${BASH_SOURCE[0]}")/../dist/window"

"$folder/$title/$title" &
program=$!
trap 'kill "$program"' EXIT

deadline=$((SECONDS + 60))
until xdotool search --onlyvisible --name "^${title} \(.*\)\$"; do
    kill -0 "$program"
    if ((SECONDS > deadline)); then
        printf 'no window called %s opened\n' "$title" >&2
        exit 1
    fi
    sleep 0.2
done

kill -0 "$program"
