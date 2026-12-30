#!/usr/bin/env bash
# shellcheck shell=bash
set -euo pipefail

version="$1"
notes="$2"

git tag "$version"
cp .github/release-notes.md "$notes"
uv run --python 3.15 --only-group dev cz changelog "${version#v}" --dry-run >>"$notes"
