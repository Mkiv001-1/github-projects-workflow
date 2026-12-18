#!/usr/bin/env python3
"""Check that project AGENTS.md files agree with the canon.

    python scripts/canon_lint.py
    python scripts/canon_lint.py --root C:\\Git

Errors (exit 1): a tracked repo is missing the roster stamp, an exempt
repo's stamp still requires the six board columns, or AGENTS.md still
points at D:\\Git.

Warnings (do not fail): a project skill copy of wsl-shell,
subagent-handoff, idea-capture, or task-scope-control is still long.
"""

import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SKIP = {"migration", ".git"}
DUP_SKILLS = ("wsl-shell", "subagent-handoff", "idea-capture", "task-scope-control")
DUP_LINE_LIMIT = 40


def stamp_issues(text):
    exempt = (
        "Без GitHub Projects" in text
        or "exempt from GitHub Projects" in text
    )
    issues = []
    if exempt and "шесть колонок" in text:
        issues.append("exempt repo stamp still requires the six board columns")
    roster = "agents/ROSTER.md" in text or "agents\\ROSTER.md" in text
    if not exempt and not roster:
        issues.append("missing roster stamp")
    if "D:\\Git" in text or "D:/Git" in text:
        issues.append("stale D:\\Git path")
    return issues


def main(argv):
    root = r"C:\Git"
    if len(argv) >= 3 and argv[1] == "--root":
        root = argv[2]
    errors = 0
    for name in sorted(os.listdir(root)):
        if name in SKIP or name.startswith("."):
            continue
        repo = os.path.join(root, name)
        agents = os.path.join(repo, "AGENTS.md")
        if not os.path.isdir(repo) or not os.path.isfile(agents):
            continue
        with open(agents, encoding="utf-8", errors="replace") as f:
            text = f.read()
        for issue in stamp_issues(text):
            print(f"error: {name}: {issue}")
            errors += 1
        skill_root = os.path.join(repo, ".devin", "skills")
        if not os.path.isdir(skill_root):
            continue
        for skill in DUP_SKILLS:
            path = os.path.join(skill_root, skill, "SKILL.md")
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            if len(lines) > DUP_LINE_LIMIT:
                print(f"warning: {name}: {skill} is {len(lines)} lines; canon copy not extracted")
    if errors:
        print(f"canon_lint: {errors} error(s)")
        sys.exit(1)
    print("canon_lint: ok")


if __name__ == "__main__":
    main(sys.argv)
