#!/usr/bin/env bash
# wsl_python.sh - run python from a WSL virtualenv (runs INSIDE WSL).
#
# Usage (from Windows, through the bridge):
#   scripts/ops/wsl_run.sh scripts/ops/wsl_python.sh /home/wsl/<repo>/.venv -c "print(1)"
#
# The venv path is the first argument; everything after it goes to python.
set -euo pipefail

venv=${1:?usage: wsl_python.sh <venv> [python args...]}
shift

if [ -x "$venv/bin/python" ]; then
    exec "$venv/bin/python" "$@"
fi
exec python3 "$@"
