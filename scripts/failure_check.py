#!/usr/bin/env python3
"""Read project F-NNN classes and station W-NNN classes before editing.

Usage (from the project root):
    python <canon>/scripts/failure_check.py --diff [FILE...]
    python <canon>/scripts/failure_check.py --all
    python <canon>/scripts/failure_check.py FILE [FILE...]

Exit 2 when the project journal docs/failures/INDEX.md is missing, or when
--diff runs outside a git worktree (use --all or FILE... there).
Matches are printed and do not fail the process.
"""

import fnmatch
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
CANON = os.path.normpath(os.path.join(HERE, ".."))
STATION = os.path.join(CANON, "docs", "failures", "STATION.md")
ENTRY_RE = re.compile(r"^### ((?:F|W)-\d+) (.+?)\n(.*?)(?=^### |\Z)", re.M | re.S)


def die(msg, code=2):
    print(f"failure_check: {msg}", file=sys.stderr)
    sys.exit(code)


def parse_entries(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    entries = []
    for m in ENTRY_RE.finditer(text):
        eid, name, body = m.group(1), m.group(2).strip(), m.group(3)
        area_m = re.search(r"^- area:\s*(.+)$", body, re.M)
        raw = area_m.group(1).strip() if area_m else "-"
        areas = parse_areas(raw)
        prev = re.search(r"^- prevention:\s*(.+)$", body, re.M)
        state = re.search(r"^- prevention_state:\s*(.+)$", body, re.M)
        entries.append({
            "id": eid,
            "name": name,
            "areas": areas,
            "prevention": prev.group(1).strip() if prev else "",
            "state": state.group(1).strip() if state else "",
            "source": path,
        })
    return entries


def parse_areas(raw):
    """Globs in backticks. A bare '-' is not a file match.

    `--diff` then skips that class. `--all` still lists it. Matching every
    changed file is how five station classes were reprinted on each edit.
    """
    bare = raw.strip().strip("`").strip()
    if bare == "-" or bare == "":
        return []
    found = [part.strip() for part in re.findall(r"`([^`]+)`", raw)]
    found = [part for part in found if part and part != "-"]
    if found:
        return found
    return [raw]


def matches(path, pattern):
    path = path.replace("\\", "/")
    pattern = pattern.replace("\\", "/")
    if pattern in ("**", "*"):
        return True
    if fnmatch.fnmatch(path, pattern):
        return True
    if pattern.startswith("**/"):
        return fnmatch.fnmatch(path, pattern[3:])
    return False


def is_git_worktree(root):
    out = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        capture_output=True, text=True, cwd=root,
    )
    return out.returncode == 0 and out.stdout.strip() == "true"


def diff_files(root):
    files = []
    for argv in (
        ["git", "diff", "--name-only", "HEAD"],
        ["git", "ls-files", "--others", "--exclude-standard"],
    ):
        out = subprocess.run(
            argv, capture_output=True, text=True,
            encoding="utf-8", errors="replace", cwd=root,
        )
        files += [line.strip() for line in out.stdout.splitlines() if line.strip()]
    return files


def hits(entries, files):
    found = []
    for entry in entries:
        if any(matches(f, pat) for f in files for pat in entry["areas"]):
            found.append(entry)
    return found


def emit(entries):
    if not entries:
        print("failure_check: no matching classes")
        return
    for entry in entries:
        print(f"{entry['id']} {entry['name']}")
        if entry["state"]:
            print(f"  prevention_state: {entry['state']}")
        if entry["prevention"]:
            print(f"  prevention: {entry['prevention']}")


def load(root):
    project = os.path.join(root, "docs", "failures", "INDEX.md")
    if not os.path.isfile(project):
        die(f"missing {project}")
    entries = parse_entries(project)
    if os.path.isfile(STATION) and os.path.normcase(project) != os.path.normcase(STATION):
        entries.extend(parse_entries(STATION))
    return entries


def main(argv):
    root = os.getcwd()
    args = argv[1:]
    if args and args[0] == "--root":
        root = args[1]
        args = args[2:]
    if args and args[0] == "--diff" and not is_git_worktree(root):
        die(f"{root} is not inside a git worktree: use --all or pass FILE... "
            f"instead of --diff")
    entries = load(root)
    if not args or args[0] == "--all":
        for entry in entries:
            print(f"{entry['id']} {entry['name']}")
        return
    if args[0] == "--diff":
        files = diff_files(root) + [a.replace("\\", "/") for a in args[1:]]
    else:
        files = [a.replace("\\", "/") for a in args]
    emit(hits(entries, files))


if __name__ == "__main__":
    main(sys.argv)
