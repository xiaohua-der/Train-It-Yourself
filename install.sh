#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source_dir="$repo_root/skills/train-it-yourself"
codex_home="${CODEX_HOME:-$HOME/.codex}"
destination="${1:-$codex_home/skills/train-it-yourself}"

mkdir -p "$(dirname "$destination")"
rm -rf "$destination"
mkdir -p "$destination"
cp -R "$source_dir"/. "$destination"/
echo "Installed Train It Yourself to $destination"
