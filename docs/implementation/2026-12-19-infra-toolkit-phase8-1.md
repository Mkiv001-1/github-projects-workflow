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
- Phases 4, 5, 9, 10 are done (sections below). Phases 2, 3, 6, 7 were marked
  superseded by owner decision on 2026-12-19 (see the Issue body).
- Still open: 11 (skeptic pass) and 12 (follow-ups; thin overrides are
  tracked by #31).

## Phases 4, 5, 9, 10 (same session)

### Phase 4 - WSL bridge and runners

| File | Purpose |
|---|---|
| `scripts/ops/wsl_run.ps1` | PowerShell bridge: translate one Windows path to `/mnt/<drive>/...`, args untouched, `-DryRun` |
| `scripts/ops/wsl_run.sh` | same from Git Bash; `cygpath -w` first, then `/mnt/<drive>`, `MSYS_NO_PATHCONV=1` |
| `scripts/ops/wsl_python.sh` | WSL-side: `<venv> [python args]`, falls back to `python3` |
| `scripts/ops/wsl_pytest.sh` | WSL-side: `<venv> [pytest args]`, exit 2 when the venv has no python |

Verification:

```text
non-ascii bytes in wsl_run.ps1: 0

bash -n: ok scripts/wsl-run.sh scripts/ops/wsl_pytest.sh scripts/ops/wsl_python.sh scripts/ops/wsl_run.sh

wsl_run.ps1 -DryRun:   wsl.exe bash /mnt/c/Users/.../hello.sh a b c
wsl_run.ps1 (real):    hello from Linux args=a b c
wsl_python.sh via bridge (fake venv):  python-ok
wsl_pytest.sh via bridge (/nonexistent): wsl_pytest: no python at /nonexistent/bin/python ; exit 2
wsl_run.sh (Git Bash, Windows path):   hello from Linux args=x y z
wsl_run.sh (Git Bash, /tmp path, dry): wsl.exe bash /mnt/c/Users/.../hello.sh a
```

Note (W-003): in this session `bash` on PATH is WSL bash; the `.sh` bridge tests
were run explicitly through `C:\Program Files\Git\bin\bash.exe`.

### Phase 5 - `remote-ops` skill

`skills/remote-ops/SKILL.md`: two-leg model (control node vs read-only worker),
inventory as source of truth, allowed/forbidden worker checks, payload-as-file
quoting (W-001), one-shot `BatchMode` access probe, ansible/tailnet patterns,
evidence discipline, pitfall table. Hosts/users are placeholders; no addresses,
keys or tokens.

### Phase 9 - docs/meta

- `README.md` components table: `templates/new-project/`, `scripts/bootstrap.ps1`,
  `scripts/ops/wsl_*`, `skills/remote-ops/`, `docs/sources.md`.
- `docs/sources.md`: generic provenance, no host data, no project-specific names.
- `.devin-plugin/plugin.json` is already `0.4.0` (from #28).

### Phase 10 - verification

```text
python -m pytest tests -q     -> 92 passed
bash -n (all *.sh)            -> ok
bootstrap.ps1 -DryRun         -> 5 planned files, nothing written
bootstrap.ps1 (temp dir)      -> 5 files, valid ghp.json, no leftover placeholders
leak scan (scripts/ops, skills/remote-ops, templates/new-project, docs/sources.md)
                             -> 11 files, 0 findings
                                (no project names, no IPs, no key/token patterns)
```

