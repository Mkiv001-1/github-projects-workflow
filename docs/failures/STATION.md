# Failure Journal — workstation

Classes that bite on this Windows workstation no matter which repository is open. Project journals keep their own `F-NNN` numbers and their own counts. Cite these as `W-NNN`. Counts below are the counts already recorded in those project journals; this file does not start them over at 1.

Read-side: `python scripts/failure_check.py --diff` from the project root. This file is loaded together with the project's `docs/failures/INDEX.md`.

## Entry format

```text
### W-NNN <short class name>
- kind: code | process | venture
- area: file globs, or "-" when the class is not tied to a file (`--diff` skips "-", `--all` still lists it)
- symptom: what was observed
- root_cause: why it happened
- fix: what closed it
- prevention: what stops the class
- prevention_state: proposed | landed(<where>) | retired
- issues: linked issues
- instances: N (last seen YYYY-MM-DD)
```

## Index

| id | class | kind | count | last seen | issues |
|----|-------|------|-------|-----------|--------|
| W-001 | nested shell quoting corrupts the command | process | 293 | 2026-11-12 | shared_trading_system F-008 |
| W-002 | cp1252 or locale mangling of non-ASCII text | process | 11 | 2026-11-09 | shared_trading_system F-001; crypto_trader_v4 F-017 |
| W-003 | session starts in the wrong shell | process | 68 | 2026-11-12 | shared_trading_system F-026 |
| W-004 | invented tool parameter or blind retry | process | 6 | 2026-09-22 | crypto_trader_v4 F-057 |
| W-005 | GitHub API rate limit stops a bulk board edit | process | 3 | 2026-12-18 | github-projects-workflow #22 |

## Entries

### W-001 nested shell quoting corrupts the command
- kind: process
- area: `*.ps1`, `*.sh`, `*.bat`, `*.cmd`
- symptom: PowerShell wrapping `wsl bash -c` or `bash -lc` eats quotes, `$()`, or backticks, and the command fails or runs a different payload.
- root_cause: the command crosses more than one shell, and each layer parses the same string.
- fix: write the payload to a file outside the repo and run that file; pass `gh` bodies with `--body-file`.
- prevention: do not invent another one-liner after a quoting failure. Use a file on the first retry. The counted history is `shared_trading_system` F-008 (293, last seen 2026-11-12).
- prevention_state: landed(scripts/f008_gate.py; wired globally in %APPDATA%/devin/config.json PreToolUse ^exec$)
- issues: shared_trading_system F-008
- instances: 293 (last seen 2026-11-12)

### W-002 cp1252 or locale mangling of non-ASCII text
- kind: process
- area: `*.ps1`, `*.bat`, `*.cmd`
- symptom: Cyrillic in issue bodies, comments, or script output becomes mojibake or raises UnicodeEncodeError.
- root_cause: a PowerShell variable or a legacy code page round-trips UTF-8 through cp1252.
- fix: write UTF-8 to a file and pass that file. Do not put a non-ASCII issue body into a PowerShell variable.
- prevention: `gh issue edit` and `gh issue create` receive `--body-file` encoded as UTF-8. Counted history: `shared_trading_system` F-001 (11, last seen 2026-11-09) and `crypto_trader_v4` F-017 (5, last seen 2026-11-12).
- prevention_state: landed(scripts/ps1_gate.py; wired globally in %APPDATA%/devin/config.json PreToolUse ^(write|edit)$)
- issues: shared_trading_system F-001, crypto_trader_v4 F-017
- instances: 11 (last seen 2026-11-09)

### W-003 session starts in the wrong shell
- kind: process
- area: `-`
- symptom: a POSIX path is rewritten to `C:/Program Files/Git/...`, or `python` hits the Microsoft Store stub.
- root_cause: the first command of the session runs in Git Bash or Windows PowerShell while the path assumes WSL, or the other way around.
- fix: pick the shell once. SSH from Windows uses native `ssh.exe`. Unix tools on the workstation run in WSL via a script file.
- prevention: after one path-rewrite or Store-stub failure, do not retry the same command in the same shell. Counted history: `shared_trading_system` F-026 (68, last seen 2026-11-12).
- prevention_state: proposed
- issues: shared_trading_system F-026
- instances: 68 (last seen 2026-11-12)

### W-004 invented tool parameter or blind retry
- kind: process
- area: `-`
- symptom: a tool is called with a flag or field it does not have, then the same call is repeated with a small edit.
- root_cause: the parameter was guessed instead of read from the tool's help or schema.
- fix: read the command's help or the error, then call it once with a real parameter.
- prevention: a second attempt uses evidence from the first error. It does not invent a neighboring flag. A call that already returned the answer is not repeated with another spelling (`fields=` / `fields[]=` / a comma list). One card's status is `ghp.py status N`, once. Counted history: `crypto_trader_v4` F-057 (6, last seen 2026-09-22).
- prevention_state: proposed
- issues: crypto_trader_v4 F-057
- instances: 6 (last seen 2026-09-22)

### W-005 GitHub API rate limit stops a bulk board edit
- kind: process
- area: `scripts/ghp.py`, `scripts/migrate_board_status.py`
- symptom: `gh project item-list` or a series of `gh` writes returns "API rate limit exceeded" partway through a migration or comment sweep. Some repos are updated and others are not, with no marker of which.
- root_cause: one session spent the hourly GraphQL budget on full board listings and per-item edits.
- fix: stop. Record which repo failed. Resume that repo only after the limit resets. Do not re-run the successful repos.
- prevention: snapshot the board to a file first; mutate the field with existing option ids; rewrite item statuses only when an id actually changed. Print the repo name before each call so a partial run is visible.
- prevention_state: proposed
- issues: github-projects-workflow #22
- instances: 3 (last seen 2026-12-18)
