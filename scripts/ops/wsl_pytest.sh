#!/usr/bin/env bash
# wsl_pytest.sh - run pytest from a WSL virtualenv (runs INSIDE WSL).
#
# Usage (from Windows, through the bridge, from the repo root):
#   scripts/ops/wsl_run.sh scripts/ops/wsl_pytest.sh /home/wsl/<repo>/.venv -q tests/
#
# The venv path is the first argument; everything after it goes to pytest.
set -euo pipefail

venv=${1:?usage: wsl_pytest.sh <venv> [pytest args...]}
shift

if [ ! -x "$venv/bin/python" ]; then
    echo "wsl_pytest: no python at $venv/bin/python" >&2
    exit 2
fi
exec "$venv/bin/python" -m pytest "$@"
