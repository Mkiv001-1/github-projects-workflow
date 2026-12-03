# Agent test lock — evaluation and runbook

`scripts/tests-lock.ps1` is an opt-in Windows coordination wrapper for agent-run
test suites. It serializes cooperating test runs through atomic lock directories
with owner metadata, heartbeat, stale-lock recovery, slots, timeout enforcement,
and descendant-process cleanup through a Windows Job Object.

## Evaluation of the Prorab source

Source evaluated: `https://github.com/gorodchikov/prorab/blob/f1419cb242b2d10c61ccfdeb63ecd29b4607e513/tools/tests-lock.ps1`.

The source implementation was **not adopted blindly**. The useful mechanisms
retained are:

- atomic directory creation through `CreateDirectoryW` instead of check-then-create;
- `owner.txt` metadata plus heartbeat, so a killed wrapper leaves recoverable evidence;
- waiter-side stale detection based on unchanged owner content, not only file timestamps;
- guarded stale removal through a separate reaper lock and a second owner-content check;
- optional slots for already isolated suites;
- Windows Job Object cleanup so a killed wrapper does not leave the inner command running;
- fixed exit-code mapping, including timeout `124` and lock loss `75`.

Local adaptations made for this workstation:

- default base root is `%LOCALAPPDATA%\agent-test-locks`, not a repository path;
- `AGENT_TEST_LOCKDIR` overrides that base root;
- a project subdirectory is appended by default (`-Project`, current git repo directory name, or `unmanaged`);
- the effective lock root is resolved through existing junctions/reparse points before validation;
- lock roots physically inside any git repository are refused with exit code `2` before creation; repository detection is filesystem-based (`.git` markers plus bare-gitdir layout) and does not depend on the optional `git` executable;
- project component names must contain an alphanumeric character and cannot be dot-only traversal aliases such as `.`/`..` or Windows-normalized trailing-dot names;
- the wrapper prints `LOCKROOT=<absolute-path>` before running the inner command;
- rollout is opt-in for agent-run test suites only.

Attribution: substantial structure is adapted from Prorab. Copyright and MIT
permission notice are retained in `licenses/prorab-MIT.txt`; the script header
names the source repository and pinned commit.

## Boundary and kill switch

This lock is a coordination aid for cooperating agent sessions. It is not
enforcement against humans or processes that run tests outside the wrapper.
If a bypass causes a real collision, stop the rollout and reconsider the process;
do not treat the green wrapper output as proof that non-participating runners
were isolated.

Normal human test runs must not require this script. Kill switch: remove wrapper
references from prompts/docs. No production deploy path may depend on the lock.

## Usage

PowerShell:

```powershell
$env:AGENT_TEST_LOCKDIR = Join-Path $env:LOCALAPPDATA 'agent-test-locks\smoke'
powershell -NoProfile -ExecutionPolicy Bypass -File C:/git/github-projects-workflow/scripts/tests-lock.ps1 -Who smoke -- python -c "print('lock-ok')"
```

Git Bash inner `cmd` invocation uses `cmd //c`, not `cmd /c`:

```bash
powershell -NoProfile -ExecutionPolicy Bypass -File /c/git/github-projects-workflow/scripts/tests-lock.ps1 -Who smoke -- cmd //c "echo lock-ok"
```

Expected smoke evidence:

- exit code `0`;
- inner output contains `lock-ok`;
- wrapper output contains `LOCKROOT=<absolute-path>`;
- that path is under the configured outside-repo base and is not inside the repository.

Use `-Project <name>` in automation when the caller is not necessarily inside
the intended repository. Use `-Slots 2` or higher only for suites that are
already isolated (separate temp roots, dynamic ports, no shared mutable fixture).

## Exit-code contract

| code | meaning |
|---:|---|
| inner command code | normal inner-command result |
| `2` | bad parameters or lock-folder setup failure |
| `124` | `-MaxMin` timeout; command stopped and lock released |
| `127` | command not found |
| `130` | Ctrl+C/interrupt in `-File` mode |
| `75` | lock was lost mid-run; rerun required |

Controlled Ctrl+C returns `130`. Forcibly killing the wrapper may not run
PowerShell cleanup; in that shape recovery happens through heartbeat expiry
instead of an immediate exit-code contract.

## Executable verification matrix

The matrix is implemented in `tests/test_tests_lock.py`:

- `test_concurrent_acquisition` — two concurrent wrappers serialize; timestamp intervals do not overlap;
- `test_stale_lock_recovery` — old heartbeat/dead-PID fixture is reaped and inner command exits 0;
- `test_timeout_releases_lock` — `-MaxMin` returns 124 and removes the lock;
- `test_git_bash_invocation` — Git Bash `cmd //c` shape produces real inner output, not a false-green empty `cmd`;
- `test_interrupt_recovery` — terminated wrapper leaves no permanent blocker; next wrapper recovers;
- `test_slots_two` — two isolated commands may overlap, while the third starts only after a slot release;
- `test_lock_root_proof` — `LOCKROOT=` is the configured outside-repo project subdirectory;
- `test_repo_lock_root_rejected` — an override inside a git repository exits `2` before creating the lock root;
- `test_junction_lock_root_rejected` — a junction/reparse-point path cannot bypass the repository check;
- `test_bare_repo_lock_root_rejected` — bare repository directories are rejected as well as worktrees;
- `test_bare_repo_lock_root_rejected_without_git_on_path` — the same bare-repository rejection holds when `git` is absent from `PATH`;
- `test_project_dot_names_rejected` — `.`/`..`/dot-only project names exit `2` instead of weakening project isolation;
- `test_lock_loss_nonzero_inner_returns_75` — lock loss returns `75` even when the inner command exits non-zero.

Run:

```bash
python -m pytest tests/test_tests_lock.py -q
```

## Stale-lock operator runbook

1. Do **not** delete the lock immediately.
2. Read `<lock>/owner.txt`: `who`, `host`, `pid`, `token`, `started`, `cmd`, `beat`, first-line local timestamp.
3. On the named host, check the exact PID and start time, for example:

   ```powershell
   Get-CimInstance Win32_Process -Filter "ProcessId=<pid>" |
     Select-Object ProcessId, CreationDate, CommandLine
   ```

   Compare the process identity, command line, and creation time with
   `owner.txt`. `started=` is UTC; `CreationDate` is normally local time.
4. If the exact process is alive, stop and escalate. Do not kill another
   session's process merely by image name (`python`, `powershell`, etc.).
5. If the exact process is dead or the owner evidence is stale beyond the
   configured threshold, let the wrapper recovery path reap the lock.
6. Manual deletion is only an operator action after the exact PID/start-time
   check. Record manual deletion in the relevant issue with the owner metadata
   that justified it.

## Rollout boundary

Initial rollout: opt-in agent-run test suites in `opencart3` only. Other repos
may reference the script only after a separate local evaluation. The wrapper is
not required for normal human test runs and must not become a deploy dependency.
