---
description: Hard gate — no implementation without GitHub Issue + project board item. Canonical for all C:\git projects.
globs: ["*"]
---

# Task Tracking

Before any implementation (code, configs, multi-step changes):

1. Identify or create a GitHub Issue (`gh issue list` / `gh issue create`).
2. Ensure the Issue is on the project's GitHub Project board (`gh project item-add`).
3. When work starts — set board Status to **In Progress** (or **Blocked** if waiting).

**Do not start implementation without a linked Issue and board entry.**

Canonical lifecycle: `skills/github-projects-workflow/SKILL.md` in this plugin,
plus project-local IDs under the repo's `.devin/skills/`.
Roles: `agents/ROSTER.md`. Failure journal: `skills/failure-journal`.

Status on every board, including a new one, in this order: Todo, Ready,
In Progress, Blocked, In review, Done.

## When work completes

1. Write results `.md` if the project expects it.
2. Commit + **push**, verify via `gh api repos/…/contents/…`.
3. Comment with **absolute** GitHub blob URL.
4. Update Issue body checklist.
5. Set Status → Done and close the Issue (after review/skeptic per project policy).

## Exemption

- Trivial questions (1–3 sentence answers, no code changes) are exempt.
- Repo-level opt-out: a repo whose `AGENTS.md` (or another rules file)
  declares exemption from GitHub Projects tracking — e.g. a line like
  «Без GitHub Projects», "no GitHub Projects", or
  "exempt from GitHub Projects tracking" — needs no Issue or board item.
  The declaration itself is the marker; honor it instead of creating
  tracking.
