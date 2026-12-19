# github-projects-workflow

Devin / Cursor plugin: единый GitHub Projects lifecycle для всех репозиториев под `C:\Git`.

## What It Does

- Mandatory Issue + board tracking before implementation
- Board Status, fixed order: Todo → Ready → In Progress → Blocked → In review → Done
- Progress docs with **absolute** URLs after push+verify
- Body checklist = status; comments = history
- Skeptic review when project policy requires it
- **`gh` CLI is PRIMARY** (MCP optional)

## Lifecycle

```
1. CREATE/IDENTIFY → 2. WORK → 3. DOCUMENT → 4. REVIEW → 5. VERDICT
     ↑                                              ↓
     └──── NEEDS REWORK / FAIL → fix ───────────────┘
```

## Installation (Devin)

```bash
devin plugins install Mkiv001-1/github-projects-workflow
```

## For every C:\Git project

1. Keep this repo as **canon** (`C:\git\github-projects-workflow`).
2. Add `.devin/ghp.json` — the mandatory machine-readable minimum:
   `{"owner","repo","project"}`. `ghp.py` reads it itself.
3. Add a **thin** local skill with identity + policy only:
   - `.devin/skills/github-projects-workflow/SKILL.md` (or `github-project/`) —
     skeptic policy, artifact paths, WIP, PR branches;
   - `references/ids.md` — optional raw IDs for manual GraphQL calls, not a
     second required source when using `ghp.py`.
4. Copy or symlink rule: `.devin/rules/task-tracking.md` → point at this lifecycle.
5. Reference from project `AGENTS.md` (do not fork the full lifecycle text).

See `templates/project-local/` for a starter.

## Prerequisites

```powershell
gh auth login
gh auth refresh -s project,read:project
```

MCP github optional; do not depend on it.

## Status semantics

| # | Status | Meaning |
|---|--------|---------|
| 1 | Todo | On board, acceptance criteria still open |
| 2 | Ready | Spec clear — can start |
| 3 | In Progress | Actively working |
| 4 | Blocked | Waiting on a person or an external gate |
| 5 | In review | Self-review or skeptic |
| 6 | Done | Finished, and the issue is closed with evidence |

**Ready ≠ Done.**

## Components

| Component | Path |
|-----------|------|
| Canon skill | `skills/github-projects-workflow/SKILL.md` |
| Create task | `skills/create-task/` |
| Document | `skills/document-progress/` |
| Skeptic pass | `skills/pass-to-skeptic/` |
| Idea capture | `skills/idea-capture/` |
| Subagent handoff | `skills/subagent-handoff/` |
| Task scope rule | `rules/task-scope-control.md` |
| Rule | `rules/task-tracking.md` |
| Project starter | `templates/project-local/` |
| New-project skeleton | `templates/new-project/` |
| Project bootstrap | `scripts/bootstrap.ps1` |
| Lifecycle CLI | `scripts/ghp.py` |
| Evidence fingerprint helper | `scripts/review_fingerprint.py` |
| Windows agent test lock | `scripts/tests-lock.ps1` + `docs/agent-test-lock.md` |
| F-008 exec gate | `scripts/f008_gate.py` (PreToolUse hook) |
| ps1-encoding gate | `scripts/ps1_gate.py` (PreToolUse hook) |
| RSI safe gate | `scripts/rsi_safe_gate.py` (project PreToolUse hook) |
| WSL payload runner | `scripts/wsl-run.sh` |
| WSL bridge and runners | `scripts/ops/wsl_run.{ps1,sh}`, `scripts/ops/wsl_python.sh`, `scripts/ops/wsl_pytest.sh` |
| Remote ops skill | `skills/remote-ops/` |
| Provenance | `docs/sources.md` |
| Hooks template | `templates/project-local/hooks.v1.json` |

## Toolkit — `scripts/ghp.py`

Single Python CLI wrapping `gh`; per-repo config via `ghp.json` or `.devin/ghp.json`
(`{"owner","repo","project"}`), flags, or `GHP_*` env. Statuses set **by name**
(option IDs resolved live — no hardcoding); item-add→list race retried;
epic↔task via `## Sub-tasks` tasklists; `doc` enforces push→verify→comment.

```bash
python scripts/ghp.py board                    # items with Status
python scripts/ghp.py create "Title" --body-file f.md --status Todo --epic 2
                                               # idempotent: same-title open issue is reused
python scripts/ghp.py start 12                 # In Progress
python scripts/ghp.py status 12                # read current Status
python scripts/ghp.py status 12 "In review"    # or: --set "In review"
python scripts/ghp.py check 12 "pattern"       # tick first unchecked body item
python scripts/ghp.py link 2 12                # epic tasklist
python scripts/ghp.py doc 12 docs/x.md         # verify blob on origin, comment URL
python scripts/ghp.py review 12 / block 12
python scripts/ghp.py done 12 --comment-file evidence.md   # Done + close
python scripts/ghp.py fields                   # dump field/option IDs
```

## Evidence-bound review fingerprints

`scripts/review_fingerprint.py` emits deterministic input manifests for
uncommitted/text-artifact review. Paths are normalized to sorted repo-relative
POSIX form; missing required inputs fail; conditional inputs use exact
`ABSENT`/`NOT_REQUIRED` and sentinel grammar. Manifest output is UTF-8 with
LF line endings for exact cross-shell comparison.

```bash
python scripts/review_fingerprint.py --repo . \
  --file chapters/01.md \
  --file chapters/STATE.md \
  --optional chapters/audits/01_sources.md \
  --previous-review-none \
  --references-none \
  --glossary-none
```

For committed code review use the `VALID FOR` packet documented in
`skills/github-projects-workflow/SKILL.md`; no separate normalized diff hash is
required for a clean commit range.

## Windows agent test lock (opt-in)

`scripts/tests-lock.ps1` serializes cooperating agent-run test suites through
an outside-repository lock root (`%LOCALAPPDATA%\agent-test-locks` or
`AGENT_TEST_LOCKDIR`) plus a project subdirectory. It prints `LOCKROOT=<path>`,
implements the fixed exit-code contract, heartbeat/stale recovery, slots, and
Job Object cleanup; repository-local lock roots are refused. It is a coordination
aid only, not enforcement against non-participating processes and never a
production deploy dependency. Evaluation,
smoke command, exit codes, test matrix, and stale-lock runbook:
`docs/agent-test-lock.md`.

## PreToolUse gates (payload corruption classes)

Two levels:

- **Station-global** (`%APPDATA%\devin\config.json`, wired once): `f008_gate.py`
  blocks `wsl ... -c` / nested `-c` commands carrying shell metacharacters
  outside single quotes (outer-shell expansion corrupts the payload — F-008,
  90+ recorded instances); `ps1_gate.py` blocks non-ASCII writes to
  `.ps1/.bat/.cmd/.vbs` (PS 5.1 ANSI-parse breaks them — F-005).
- **Project-level** (`.devin/hooks.v1.json`): only `rsi_safe_gate.py` from the
  canon path `C:/git/github-projects-workflow/scripts/`; it guards
  `autoresearch/eval|holdout`. Do not vendor the global gates into every repo.

See `templates/project-local/hooks.v1.json`. Autonomous clones without the
canon path may vendor a copy under `.devin/scripts/`. Remedy pattern is always
payload-as-file (`--body-file`, `-F body=@file`, `wsl-run.sh`).

## Version

0.4.0 — reconciled canon: six fixed board columns + role roster
(`agents/ROSTER.md`), failure journal, canon shared skills (`idea-capture`,
`subagent-handoff`, `task-scope-control` rule), UTF-8 no-BOM body templates,
two-level PreToolUse gates (`f008_gate`/`ps1_gate` station-global +
project `rsi_safe_gate`), `ghp.py doc --ref`, legacy-status warnings,
`failure_check` git guard, fuller `canon_lint`.
