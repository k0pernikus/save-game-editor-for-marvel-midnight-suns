#!/usr/bin/env bash
# shellcheck shell=bash
set -euo pipefail
export LC_ALL=C

mod=21522081120719
work="$(mktemp --directory)"
trap 'rm --recursive "$work"' EXIT

sort nexus/tags.txt >"$work/wanted"
curl --silent --show-error --fail-with-body --output "$work/mod.json" \
    "https://api.nexusmods.com/v3/mods/$mod"
jq --raw-output '.data.tags[].name' "$work/mod.json" | sort >"$work/shown"

if ! diff --unified --label nexus/tags.txt --label "Nexus Mods" "$work/wanted" "$work/shown"; then
    echo "the tags differ: change them on the mod page or in nexus/tags.txt" >&2
    exit 1
fi
