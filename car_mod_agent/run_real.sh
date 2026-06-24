#!/usr/bin/env bash
set -euo pipefail

script_dir="${BASH_SOURCE[0]%/*}"
if [[ "$script_dir" == "${BASH_SOURCE[0]}" ]]; then
  script_dir="."
fi
project_root="$(cd -- "$script_dir" && pwd)"
venv_python="$project_root/.venv/Scripts/python.exe"
bundled_python="/c/Users/Administrator/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"

if [[ -x "$venv_python" ]]; then
  python_bin="$venv_python"
elif [[ -x "$bundled_python" ]]; then
  python_bin="$bundled_python"
else
  python_bin="python"
fi

if [[ -z "${OPENAI_API_KEY:-}" ]]; then
  read -r -s -p "OpenAI API key: " OPENAI_API_KEY
  export OPENAI_API_KEY
  printf '\n'
fi

printf 'API key received for this process. Starting agent...\n' >&2
if [[ "$#" -eq 0 ]]; then
  printf 'No command-line request provided; entering interactive mode.\n' >&2
fi

export PYTHONIOENCODING="${PYTHONIOENCODING:-utf-8}"
export PYTHONUTF8="${PYTHONUTF8:-1}"

"$python_bin" "$project_root/car_mod_agent.py" "$@"
