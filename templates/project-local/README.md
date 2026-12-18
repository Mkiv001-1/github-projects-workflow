# Project-local adapter (copy into each repo)

```
.devin/
  rules/task-tracking.md          # hard gate (can be short; points to canon)
  skills/github-projects-workflow/
    SKILL.md                      # identity + policy + link to canon
    references/ids.md             # PROJECT_NUM, IDs, status name mapping
```

## SKILL.md skeleton

```markdown
---
name: github-projects-workflow
description: Project-local GitHub Projects adapter for <REPO>. Canon: C:/git/github-projects-workflow
---

# <REPO> — GitHub Projects

**Canon:** `C:/git/github-projects-workflow\skills\github-projects-workflow\SKILL.md`
Read canon first; below is identity + policy only.

## Identity

- Owner/repo: `OWNER/REPO`
- Project: #<N> `Name` — https://github.com/users/OWNER/projects/N
- Default branch: `main`
- IDs: `references/ids.md`

## Status name mapping

Names match the canon. Fill option ids after `ghp.py fields`. Do not rename columns.

| Status | Option ID |
|--------|-----------|
| Todo | … |
| Ready | … |
| In Progress | … |
| Blocked | … |
| In review | … |
| Done | … |

Also add `docs/failures/INDEX.md` (empty index is valid) and point `AGENTS.md` at `agents/ROSTER.md`.

## Policy

- Skeptic: always | experiments-only | never
- Results path: `docs/…`
- WIP limit: 2
- Priority/Size fields: yes/no
```

## ids.md skeleton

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
