# Project-local adapter (copy into each repo)

```text
.devin/
  ghp.json                        # MANDATORY: {"owner","repo","project"}
  rules/task-tracking.md          # hard gate (can be short; points to canon)
  hooks.v1.json                   # project-level gates only (see hooks template)
  skills/github-projects-workflow/
    SKILL.md                      # identity + policy only, NOT the lifecycle
    references/ids.md             # OPTIONAL: raw IDs for manual GraphQL calls
```

`.devin/ghp.json` is the mandatory machine-readable minimum for every tracked
repo: `{"owner": "OWNER", "repo": "REPO", "project": N}`. `ghp.py` reads it
itself; do not pass board ids by hand.

## SKILL.md skeleton

```markdown
---
name: github-projects-workflow
description: Project-local GitHub Projects adapter for <REPO>. Canon: C:/git/github-projects-workflow
---

# <REPO> — GitHub Projects

**Canon:** `C:/git/github-projects-workflow/skills/github-projects-workflow/SKILL.md`
Read canon first; below is identity + policy only.

## Identity

- Owner/repo: `OWNER/REPO` (same values as `.devin/ghp.json`)
- Project: #<N> `Name` — https://github.com/users/OWNER/projects/N
- Default branch: `main`
- PR required before merge: yes | no

## Policy

- Skeptic: always | experiments-only | never
- Results path: `docs/…`
- WIP limit: 2
- Priority/Size fields: yes/no

Also add `docs/failures/INDEX.md` (empty index is valid) and point
`AGENTS.md` at `agents/ROSTER.md`.

Statuses are set by name; `ghp.py` resolves option IDs live. Do not paste a
second Status table or a second role list into this file.
```

## ids.md skeleton (optional)

Only for manual GraphQL calls. `ghp.py` resolves ids from `.devin/ghp.json`
plus the live board, so this file is not a second required source.

```markdown
REPO = OWNER/REPO
PROJECT_NUM = N
OWNER = OWNER
PROJECT_ID = PVT_…
STATUS_FIELD_ID = PVTSSF_…
# option ids…
```

After creating a new GitHub Project, fill IDs via:

```powershell
gh project field-list <N> --owner <OWNER>
```
