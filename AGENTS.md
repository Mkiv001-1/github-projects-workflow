# GitHub Projects Workflow — Mandatory Task Tracking

EVERY non-trivial session MUST track work via GitHub Projects.

**Canon:** `skills/github-projects-workflow/SKILL.md`  
**Tooling:** `gh` CLI is PRIMARY. MCP github is optional fallback only.

## Lifecycle

1. **CREATE/IDENTIFY** — Issue + board item before implementation.
2. **WORK** — Status = In Progress (or Blocked). Update body checklist.
3. **DOCUMENT** — Push `.md` first, then absolute URL in comment.
4. **REVIEW** — Skeptic / self-review per project policy. Status = In review.
5. **VERDICT** — Status = Done + close Issue with evidence.

## Roles and journal

Roster: `agents/ROSTER.md`. One session, one role; the first line of every reply is `Роль: <имя>.`. Failure classes: `skills/failure-journal`. Workstation classes are `docs/failures/STATION.md` (`W-NNN`); each project keeps `docs/failures/INDEX.md` (`F-NNN`).

## Hard Rules

- No implementation without linked Issue **and** project board item.
- Status columns, in order: Todo, Ready, In Progress, Blocked, In review, Done.
- Board Status is the WIP signal; keep ≤2 In Progress.
- Ready = can start; Done = finished (not the same).
- Absolute blob URLs only; verify remote file before commenting.
- Body checklist is status; comments are history.
- No `git add -A` / `git add .`.

## Exemptions

- Trivial Q&A (1–3 sentences, no code/config changes).
- Repo-level opt-out: repos whose own AGENTS.md/rules declare exemption
  from GitHub Projects tracking (e.g. «Без GitHub Projects» /
  "exempt from GitHub Projects tracking") — no Issue or board item
  required; the declaration is the marker.

## Skills

- `/github-projects-workflow` — main lifecycle
- `/create-task` — create Issue + board
- `/document-progress` — verified comment with .md link
- `/pass-to-skeptic` — adversarial review (when required)
