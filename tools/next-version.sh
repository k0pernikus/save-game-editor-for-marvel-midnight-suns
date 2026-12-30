#!/usr/bin/env bash
# shellcheck shell=bash
set -euo pipefail

if [[ "$GITHUB_REF" != "refs/heads/main" ]]; then
    echo "releases are made from main, not from $GITHUB_REF" >&2
    exit 1
fi

version="$(uv run --python 3.15 --only-group dev cz bump --get-next --yes)"
echo "version=v$version" >>"$GITHUB_OUTPUT"
