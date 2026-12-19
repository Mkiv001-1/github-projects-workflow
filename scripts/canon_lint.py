#!/usr/bin/env python3
"""Check that project AGENTS.md files agree with the canon.

    python scripts/canon_lint.py
    python scripts/canon_lint.py --root C:\\Git

Errors (exit 1):
  - a tracked repo is missing the roster stamp;
  - an exempt repo's stamp still requires the six board columns;
  - AGENTS.md still points at D:\\Git;
  - a git repo with AGENTS.md has no docs/failures/INDEX.md;
  - AGENTS.md calls `failure_check.py --diff` in a folder without .git.

Warnings (do not fail):
  - a project adapter still uses the legacy status names Backlog / Review;
  - a local copy of a canon skill is still long (keep a thin adapter).
"""

import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SKIP = {"migration", ".git"}
DUP_LINE_LIMIT = 40
LEGACY_STATUS_RE = re.compile(
    r"(?m)^\s*\|\s*(Backlog|Review)\s*\||\bStatus\b[^\n]*\b(Backlog|Review)\b"
)
CANON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANON_SKILLS = os.path.join(CANON, "skills")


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


def legacy_status_names(text):
    """Legacy canon names in adapter status text: Backlog, Review."""
    names = set()
    for m in LEGACY_STATUS_RE.finditer(text):
        names.add(m.group(1) or m.group(2))
    return sorted(names)


def shared_skills(skills_dir):
    """Canon skills that projects should only reference thinly."""
    if not os.path.isdir(skills_dir):
        return []
    return sorted(
        n for n in os.listdir(skills_dir)
        if os.path.isdir(os.path.join(skills_dir, n))
    )


def uses_diff_outside_git(agents_text, has_git):
    return (not has_git) and "failure_check" in agents_text and "--diff" in agents_text


def has_failure_index(repo):
    return os.path.isfile(os.path.join(repo, "docs", "failures", "INDEX.md"))


def main(argv):
    root = r"C:\Git"
    if len(argv) >= 3 and argv[1] == "--root":
        root = argv[2]
    errors = 0
    warnings = 0
    skills = shared_skills(CANON_SKILLS)
    for name in sorted(os.listdir(root)):
        if name in SKIP or name.startswith("."):
            continue
        repo = os.path.join(root, name)
        agents = os.path.join(repo, "AGENTS.md")
        if not os.path.isdir(repo) or not os.path.isfile(agents):
            continue
        has_git = os.path.exists(os.path.join(repo, ".git"))
        with open(agents, encoding="utf-8", errors="replace") as f:
            text = f.read()
        for issue in stamp_issues(text):
            print(f"error: {name}: {issue}")
            errors += 1
        if has_git and not has_failure_index(repo):
            print(f"error: {name}: missing docs/failures/INDEX.md")
            errors += 1
        if uses_diff_outside_git(text, has_git):
            print(f"error: {name}: failure_check.py --diff outside git; "
                  f"use --all or FILE...")
            errors += 1
        skill_root = os.path.join(repo, ".devin", "skills")
        if not os.path.isdir(skill_root):
            continue
        for skill in skills:
            path = os.path.join(skill_root, skill, "SKILL.md")
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            if len(lines) > DUP_LINE_LIMIT:
                print(f"warning: {name}: {skill} is {len(lines)} lines; "
                      f"keep a thin adapter")
                warnings += 1
        for dirpath, _dirs, files in os.walk(skill_root):
            for fname in files:
                if fname != "SKILL.md":
                    continue
                path = os.path.join(dirpath, fname)
                with open(path, encoding="utf-8", errors="replace") as f:
                    found = legacy_status_names(f.read())
                rel = os.path.relpath(path, repo).replace("\\", "/")
                for legacy in found:
                    print(f"warning: {name}: legacy status name '{legacy}' "
                          f"in {rel}")
                    warnings += 1
    if errors:
        print(f"canon_lint: {errors} error(s)")
        sys.exit(1)
    print("canon_lint: ok")


if __name__ == "__main__":
    main(sys.argv)
