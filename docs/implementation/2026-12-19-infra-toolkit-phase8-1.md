# Infra toolkit #1 — phase 8: new-project skeleton + bootstrap

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/1
- **Date:** 2026-12-19
- **Role:** implementer

## What landed

`templates/new-project/` (thin skeleton, copied by the bootstrap):

| File | Purpose |
|---|---|
| `AGENTS.md` | canon pointer, board number, failure-journal pointer, env rules |
| `.devin/ghp.json` | `owner`, `owner/repo`, project number for `ghp.py` |
| `.devin/skills/github-projects-workflow/SKILL.md` | thin adapter: identity + policy only, canon link |
| `docs/failures/INDEX.md` | valid empty project journal |
| `.gitignore` | secrets, databases, logs, tool caches |

`scripts/bootstrap.ps1`:

- parameters `-Path`, `-Owner`, `-Repo`, `-Project`, `-DefaultBranch` (default `main`), `-DryRun`, `-Force`;
- validates owner/repo/branch patterns and a positive project number;
- refuses a non-empty target without `-Force`;
- substitutes `{{OWNER}}`, `{{REPO}}`, `{{PROJECT}}`, `{{BRANCH}}` and warns on any leftover placeholder;
- writes UTF-8 without BOM via `UTF8Encoding($false)`;
- prints next steps (`git init`, board check, first `ghp.py create`);
- English/ASCII only, per `ps1-encoding` (PS 5.1 parses BOM-less scripts as ANSI).

## Verification

```text
non-ascii bytes in bootstrap.ps1: 0

bootstrap.ps1 ... -DryRun
would write .gitignore
would write AGENTS.md
would write .devin\ghp.json
would write .devin\skills\github-projects-workflow\SKILL.md
would write docs\failures\INDEX.md
bootstrap: dry-run 5 file(s)

bootstrap.ps1 ... (real run into %TEMP%\boot-test)
wrote .gitignore / AGENTS.md / .devin\ghp.json / .devin\skills\... / docs\failures\INDEX.md
bootstrap: created 5 file(s)

ghp.json after substitution: {'owner': 'Mkiv001-1', 'repo': 'Mkiv001-1/demo', 'project': '99'}
unresolved placeholders: none
temp target removed after the test
```

## Checklist reconciliation (owner decision needed)

- Phase 8 is ticked in the Issue body.
- Phases 2, 3 and 7 look superseded by later decisions and were **left unchecked**
  for an explicit owner call:
  - 2: workstation rules now live in `%APPDATA%\devin\AGENTS.md` and the personal
    skills; the canon keeps `rules/task-tracking.md` and `task-scope-control.md`;
  - 3: `failure-journal` and `idea-capture` are in the canon; `wsl-shell` and
    `windows-utf8` (= `ps1-encoding`) exist as personal skills under
    `~/.agents/skills`;
  - 7: the trading pack skills (`skeptic-review`, `experiment-protocol`,
    `backtest-honesty`, `data-integrity`) live in `~/.agents/skills`.
- Still open: 4 (wsl helper scripts), 5 (`remote-ops` skill), 6 (`agents/qse`),
  9 (`docs/sources.md`), 10 (full verify), 11 (skeptic pass), 12 (follow-ups;
  thin overrides are tracked by #31).
