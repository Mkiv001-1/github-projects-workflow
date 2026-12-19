#!/usr/bin/env bash
# wsl_run.sh - run a bash script inside WSL from Git Bash / MSYS.
#
# Translates one Windows-side path (/c/git/..., /tmp/... or C:\git\...)
# to its /mnt/<drive>/... form and passes the remaining arguments
# untouched. MSYS path conversion is disabled for those arguments.
#
# Usage:
#   scripts/ops/wsl_run.sh scripts/ops/wsl_pytest.sh /home/wsl/.venv -q
#   scripts/ops/wsl_run.sh 'C:\git\repo\probe.sh' a b
#
# WSL_RUN_DRY=1 prints the translated command instead of running it.
set -euo pipefail

file=${1:?usage: wsl_run.sh <file> [args...]}
shift

if [ -z "${file##[A-Za-z]:*}" ]; then
    win=$file
elif command -v cygpath >/dev/null 2>&1; then
    case "$file" in
        /*) win=$(cygpath -w "$file") ;;
        *)  win=$(cygpath -w "$(pwd)/$file") ;;
    esac
else
    echo "wsl_run: need a Windows path or cygpath: $file" >&2
    exit 2
fi

if [[ ! $win =~ ^([A-Za-z]):(.*)$ ]]; then
    echo "wsl_run: cannot map to a drive: $win" >&2
    exit 2
fi
drive=${BASH_REMATCH[1],,}
rest=${BASH_REMATCH[2]//\\//}
wsl_path="/mnt/$drive$rest"

if [ "${WSL_RUN_DRY:-0}" = "1" ]; then
    echo "wsl.exe bash $wsl_path $*"
    exit 0
fi

MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' wsl.exe bash "$wsl_path" "$@"
