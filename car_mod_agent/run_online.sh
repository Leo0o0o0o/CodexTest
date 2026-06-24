#!/usr/bin/env bash
set -euo pipefail

script_dir="${BASH_SOURCE[0]%/*}"
if [[ "$script_dir" == "${BASH_SOURCE[0]}" ]]; then
  script_dir="."
fi
project_root="$(cd -- "$script_dir" && pwd)"

exec "${BASH:-bash}" "$project_root/run_real.sh" \
  --search-context-size medium \
  --max-output-tokens 3000 \
  --reasoning-effort none \
  --timeout 180 \
  "$@"
