---
description: Hard gate — no implementation without GitHub Issue + project board item. Canonical for all C:\git projects.
globs: ["*"]
---

# Task Tracking

Before any implementation (code, configs, multi-step changes):

1. Identify or create the Issue and its board card with one command: `python C:\Git\github-projects-workflow\scripts\ghp.py create "Title" --body-file F --status Todo`. A second `gh issue list` or `item-add` is not required.
2. When work starts — `ghp.py start <N>` (or `ghp.py block <N>` if waiting).

**Do not start implementation without a linked Issue and board entry.**

Canonical lifecycle: `skills/github-projects-workflow/SKILL.md` in this plugin,
plus project-local IDs under the repo's `.devin/skills/`.
Roles: `agents/ROSTER.md`. Failure journal: `skills/failure-journal`.

Status on every board, including a new one, in this order: Todo, Ready,
In Progress, Blocked, In review, Done.

## When work completes

1. Write results `.md` if the project expects it.
2. Commit + **push**, then `ghp.py doc <N> <path>`. That checks the blob and comments the absolute URL. Do not also call `gh api --jq`.
3. Update Issue body checklist.
4. `ghp.py done <N>` after review or skeptic, per project policy. That sets Done and closes the Issue.

## Exemption

- Trivial questions (1–3 sentence answers, no code changes) are exempt.
- Repo-level opt-out: a repo whose `AGENTS.md` (or another rules file)
  declares exemption from GitHub Projects tracking — e.g. a line like
  «Без GitHub Projects», "no GitHub Projects", or
  "exempt from GitHub Projects tracking" — needs no Issue or board item.
  The declaration itself is the marker; honor it instead of creating
  tracking.
