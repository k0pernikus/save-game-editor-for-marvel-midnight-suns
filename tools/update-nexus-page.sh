#!/usr/bin/env bash
# shellcheck shell=bash
set -euo pipefail

: "${NEXUSMODS_API_KEY:?add the key to the nexus environment}"
mod=21522081120719

if grep --line-number --fixed-strings "[url]" nexus/description.bbcode; then
    echo "Nexus drops links without a target: write [url=https://...]text[/url]" >&2
    exit 1
fi

jq --null-input \
    --rawfile summary nexus/summary.txt \
    --rawfile description nexus/description.bbcode \
    '{summary: ($summary | rtrimstr("\n")), description: ($description | rtrimstr("\n"))}' |
    curl --silent --show-error --fail-with-body \
        --request PATCH \
        --header @<(printf 'apikey: %s\n' "$NEXUSMODS_API_KEY") \
        --header "Content-Type: application/json" \
        --data-binary @- \
        "https://api.nexusmods.com/v3/mods/$mod"
