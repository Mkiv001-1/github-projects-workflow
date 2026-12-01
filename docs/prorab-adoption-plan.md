# Prorab adoption plan — staged cross-repo implementation

Coordination issue: https://github.com/Mkiv001-1/github-projects-workflow/issues/19
Source reviewed: https://github.com/gorodchikov/prorab at `f1419cb242b2d10c61ccfdeb63ecd29b4607e513` (`0.3.1`, MIT)
Date: 2026-12-01
Current revision: r5, after skeptic r4 (`NEEDS REWORK`) and owner decision to use revision-aware prior-review hashing

## Decision

Adopt selected Prorab enforcement mechanisms into the existing GitHub/repo-centric workflow. Do **not** replace the current system with Prorab's parallel file workspace, dashboard, AUTO mode, or owner-relay coordination model.

The useful increment is narrower than the full Prorab method: stronger evidence binding, explicit decision gates, deterministic round escalation, and carefully evaluated safety tooling. Anything that duplicates GitHub Issues/Projects, contaminates product artifacts with process state, or creates a second drifting status channel is rejected or deferred.

## Skeptic r2 disposition

Skeptic r2 showed that the r2 draft still contained unenforceable or harmful mechanisms. This revision makes these structural corrections:

1. **No missing-status emulation.** Instead of a weak fallback, full project Status support becomes a precondition. A board that lacks required statuses must be migrated explicitly or the workflow command fails loudly.
2. **No process footer in publishable prose.** `chapters/<slug>.md` remains a book artifact. Operational state stays in the existing ledger/review/audit headers and GitHub Issue/card state.
3. **Review fingerprints cover the real input closure**, including canon inputs, conditional audits, prior review, and exact reference files used for quote checking.
4. **Finding IDs are part of the review format**, so repeated unresolved findings can be counted without prose guessing.
5. **Test-lock verification becomes executable**, with an explicit outside-repo lock root and a stale-lock runbook.
6. **Versioning defaults are fixed**: reference canonical shared scripts by default; vendor only for explicit self-contained/pinning needs.

## What is already covered locally and must not be duplicated

- GitHub Issue + Project board lifecycle, WIP limits, body checklist, absolute verified evidence URLs.
- `ghp.py` automation for board/status/documentation flow.
- Failure journal classes with pre-implementation lookup (`docs/failures/check.py` where present).
- Session-boundary prompts in `opencart3` and conveyor card types in `book_global`.
- Domain gates: trading experiment protocol, book source hierarchy and chapter lint, OpenCart deploy checks.
- Existing skeptic round cap and self-heal cap.

## Ownership and versioning matrix

| Surface | Owner | Versioned in git? | Change mechanism |
|---|---|---:|---|
| Canonical workflow skills and `ghp.py` | `C:\git\github-projects-workflow` | yes | normal Issue + review |
| Project-local prompts/rules | each product repo | yes | project Issue + local policy |
| Shared reusable scripts | `C:\git\github-projects-workflow\scripts` | yes | canonical Issue; projects reference canonical scripts by default |
| User-level `%APPDATA%\devin\AGENTS.md` | operator/user config | no | separate operator decision; never edited as a side effect of a repo task |
| Imported Prorab code/text | destination repo | yes | MIT copyright + permission notice retained, source URL and commit recorded |

Default versioning rule: projects **reference** canonical shared scripts on this workstation. Vendoring a copy into a product repo is allowed only when that repo must be self-contained or must pin a specific implementation; the vendored copy records source repo, source commit, and reason.

## Adoption principles

1. **Small stages, separate issues.** No cross-repo mega-change.
2. **No duplicate source of truth.** Board Status remains the WIP signal; the Issue body checklist remains the phase checklist; comments remain history.
3. **Evidence must be bound to a concrete input.** A review or acceptance names the exact commit or deterministic input fingerprint it covers; later edits invalidate it by rule, not by judgment.
4. **Decision points are explicit.** Agents stop at `NEEDS DECISION` instead of improvising outside scope.
5. **Round limits force escalation.** Repeated unresolved findings become a human decision, not endless polishing.
6. **Tools are coordination aids, not security boundaries.** A lock or prompt that can be bypassed must not be described as enforcement against non-participating processes.
7. **Product artifacts stay clean.** Publishable text, application code, and user-facing docs do not carry operational process footers unless that metadata is already part of the artifact's defined format.

## Stage 1 — canonical workflow hardening

Target repo: `C:\git\github-projects-workflow`
Proposed issue: `workflow: evidence-bound review, decision gates, and status precondition`
Likely files: `skills/github-projects-workflow/SKILL.md`, `skills/pass-to-skeptic/SKILL.md`, `scripts/ghp.py` only for diagnostics/error clarity, `scripts/review_fingerprint.py`, focused tests in `tests/`, possibly a short `README.md` summary.

### 1.1 Status precondition, not fallback

Observed fact: project #7 currently exposes only `Todo`, `In Progress`, and `Done`; `ghp review 19` fails because no `In review`/`Review` option exists.

Do **not** emulate missing board statuses through comments, labels, or loosely defined fallbacks. Such emulation creates a second state channel and still leaves the board misleading. Instead:

- `In Progress`, `In review`/`Review`, `Blocked`, and `Done` are required for the full canonical workflow;
- `ghp review`/`ghp block` continue to fail loudly if the target status is absent;
- `ghp rounds --escalate` may keep its current best-effort warning path, but the warning must say explicitly that board escalation failed and only the comment/evidence part succeeded;
- implementation in a repo starts with a board preflight: inspect the project Status options and reconcile them before relying on the full lifecycle.

Board migration runbook when a project lacks required options:

1. Query current Status options and preserve the exact existing set/order.
2. Prepare the merged target set by appending only missing canonical options; never overwrite with a partial list.
3. Show the operator the before/after option list and get explicit approval, because `updateProjectV2Field` replaces the full single-select option list.
4. Apply the migration through the GitHub API or manually in the UI.
5. Verify with `gh project field-list` / `ghp fields` before continuing.
6. Record the migration in the implementation issue.

This precondition is deliberately stricter than r2's fallback proposal: it avoids false confidence and does not require `ghp.py` to maintain a parallel state machine.

### 1.2 Evidence-bound review packet

Implement a canonical review packet format. For committed code review it must contain:

```text
VALID FOR:
base_sha: <full sha>
head_sha: <full sha>
branch: <branch>
touched_files:
- <repo-relative-posix-path>
clean_check: git status --porcelain -- <touched_files> => EMPTY
```

Rules:

- the reviewer covers exactly `git diff <base>...<head>`;
- `touched_files` is sorted lexicographically;
- paths are repo-relative and use `/` regardless of Windows, Git Bash, or WSL spelling;
- no separate `diff_sha256` is required for a clean committed range: the exact base/head pair plus sorted touched-file list is deterministic and avoids underspecified diff serialization;
- any new commit, rebase, or working-tree edit to a touched path invalidates the verdict;
- a verdict without `VALID FOR` is incomplete.

For uncommitted or text-artifact review, the packet uses deterministic per-file hashes instead of a commit range:

```text
INPUT FINGERPRINTS:
sha256       <hex>  <repo-relative-posix-path>
sha256       <hex>  <repo-relative-posix-path>
ABSENT       <repo-relative-posix-path>
NOT_REQUIRED <repo-relative-posix-path>
PREVIOUS_REVIEW commit=<full-sha> sha256=<hex>
PREVIOUS_REVIEW_NONE
REFERENCES_NONE
GLOSSARY_NONE
```

`REFERENCES_NONE`, `GLOSSARY_NONE`, `PREVIOUS_REVIEW`, and `PREVIOUS_REVIEW_NONE` are machine-compared sentinel/input lines, not prose. At most one line from each sentinel family may appear; if the corresponding input set is non-empty, use normal `sha256` lines (or `PREVIOUS_REVIEW` for the prior review input) instead of the `*_NONE` sentinel. Manifest output is UTF-8 with LF line endings. Whitespace in emitted lines is significant because comparison is exact line comparison of helper-generated output; do not hand-align or reformat the manifest.

Required normalization rules:

- paths are resolved against the repo root and emitted as sorted repo-relative POSIX paths;
- normal `sha256` lines are sorted by path, followed by `ABSENT`/`NOT_REQUIRED` lines sorted by path, followed by sentinel/input lines in this fixed order when present: `PREVIOUS_REVIEW` or `PREVIOUS_REVIEW_NONE`, `REFERENCES_NONE`, `GLOSSARY_NONE`;
- file bytes are hashed exactly as stored;
- missing required files are an error, not an `ABSENT` line;
- `ABSENT` and `NOT_REQUIRED` are allowed only for inputs declared conditional by the workflow;
- if a conditionally not-required file exists on disk, it is treated as an input and hashed; `NOT_REQUIRED` may be recorded only when the file does not exist;
- “equivalent command” is not acceptable once a helper exists; use `scripts/review_fingerprint.py` so output is stable across Windows/Git Bash/WSL.

### 1.3 `NEEDS DECISION` outcome

Add a canonical outcome mapping:

```text
NEEDS DECISION:
- blocking question
- options
- recommendation
- what work is frozen until decision
```

Workflow mapping:

- use `ghp block` where the board precondition is satisfied;
- record the decision request in the Issue body checklist and/or comment;
- do not continue in the ambiguous direction;
- do not create a new board status just for this outcome.

### 1.4 Finding IDs and round-cap semantics

Every adversarial review verdict that can cause rework must contain a finding table:

```markdown
| finding_id | status | severity | summary |
|---|---|---|---|
| r2-F01 | new | blocker | <one line> |
```

Rules:

- finding IDs are assigned by the reviewer as `r<review-round>-F<serial>`;
- the closed status enum is exactly `new`, `resolved`, `unresolved`, `regressed`; no aliases such as `open`;
- the next reviewer carries forward every prior finding and marks it `resolved`, `unresolved`, or `regressed`;
- newly discovered findings are `new` and receive new IDs in the current round;
- for repeat counting, `unresolved` and `regressed` both count as unresolved; `new` begins counting only after the next rework pass;
- if the same finding ID remains unresolved after **2 rework attempts**, the next state is `NEEDS DECISION` rather than another silent retry;
- genuinely new findings do not count as repeats of an old finding;
- the raw `ghp rounds` count is an outer cap of **6 recorded `NEEDS REWORK` verdicts** under the current tool semantics; it is not the semantic repeated-finding counter and does not count a `PASS` verdict that terminates the loop;
- owner extension is manual, not machine-readable in current `ghp`: the owner must write a dated Issue comment explicitly overriding the cap, and the implementing session must quote that comment in the next review request; `ghp rounds --escalate` may still report cap reached, so the extension is a human decision recorded outside the tool rather than a silent bypass.

### 1.5 Protected process files

Clarify that canonical skills, hooks, gates, reviewer prompts, and project role definitions are changed only through their own tracked task, not as incidental edits inside feature work.

### 1.6 Canonical completion signal — rejected for now

Do **not** adopt a generic Prorab-style completion signal in the canonical workflow. It currently has no distinct consumer beyond the Issue body checklist, board Status, and verification comments, so it would create duplication and drift.

Reconsider only if a concrete consumer is implemented, such as `ghp` validating a machine-readable final comment. The `book_global` stage below also does not put such signals into publishable prose.

### Stage 1 verification

Exact checks:

```bash
python -m pytest tests -q
python -m pytest tests/test_ghp_status.py -q
python scripts/ghp.py --help >/dev/null
python scripts/review_fingerprint.py --help >/dev/null
git diff --check
```

Pass conditions:

- all tests pass;
- missing statuses still fail loudly rather than silently emulating a gate;
- fingerprint helper tests cover path normalization, sorted output, missing required files, and conditional `ABSENT` inputs;
- docs do not claim that comments/labels are a substitute for missing board statuses.

## Stage 2 — `book_global` conveyor hardening

Target repo: `C:\git\book_global`
Proposed issue: `conveyor: deterministic review fingerprints and finding IDs`
Likely files: `prompts/write_chapter.md`, `prompts/roles/roster.md`, `prompts/roles/reviewer.md`, `prompts/roles/canon_keeper.md`, possibly `system_prompt.md` where it duplicates the same operational instructions. A hash helper may be referenced from `github-projects-workflow` or vendored with source/version noted.

### 2.1 No footer in publishable chapter prose

Do not add operational footers or process metadata to `chapters/<slug>.md`.

Instead:

- ledger status remains in `chapters/ledgers/<slug>.md` header;
- review status and verdict remain in `chapters/reviews/<slug>.md` header;
- audit verdicts remain in `chapters/audits/*.md`;
- card/board state remains in GitHub;
- an author's session response or Issue comment may summarize handoff, but it is not authoritative over artifact status.

The existing Russian statuses and verdicts remain authoritative. No parallel English status taxonomy is introduced inside book artifacts.

### 2.2 Deterministic review input closure

The reviewer verdict must **embed** the fingerprint manifest directly in `chapters/reviews/<slug>.md`. Referencing a separate mutable manifest file is not allowed; if a future immutable manifest artifact is introduced, it must have its own commit-bound integrity rule before use.

Required content inputs:

- `chapters/<slug>.md`
- `chapters/ledgers/<slug>.md`
- `chapters/STATE.md`

Required canon inputs:

- `AGENTS.md`
- `prompts/write_chapter.md`
- `prompts/style_guide.md`
- `prompts/author_hierarchy.md`
- `prompts/roles/roster.md`
- `prompts/roles/reviewer.md`

Conditional inputs:

- `chapters/audits/<slug>_physics.md` when the ledger header requests physics audit;
- `chapters/audits/<slug>_sources.md` when the ledger header requests source audit;
- every `glossary/*.md` card cited as an operative constraint in the ledger/matrix for this chapter;
- for repeat passes, the previous content of `chapters/reviews/<slug>.md` **at its recorded prior-pass commit**, not the mutable current file;
- exact `references/...` files used by the reviewer to verify direct quotations or contested attribution;
- any additional file the reviewer actually uses as evidence for the verdict, listed explicitly.

Conditional-file rules:

- if the ledger says an audit is `не требуется` and the file does not exist, the manifest records `NOT_REQUIRED`;
- if the ledger says an audit is `не требуется` but the file exists, the file is treated as an input and hashed rather than ignored;
- if the ledger says an audit is requested and the file is absent, the review cannot be accepted;
- if no reference files were read for quote verification, the manifest records exactly `REFERENCES_NONE`;
- if reference files were read, each is fingerprinted explicitly;
- if the ledger cites no glossary constraints, the manifest records exactly `GLOSSARY_NONE`; otherwise each cited glossary card must be present and fingerprinted;
- for pass 1 the manifest records exactly `PREVIOUS_REVIEW_NONE`; for pass N>1 it records exactly one `PREVIOUS_REVIEW commit=<full-sha> sha256=<hex>` line.

Any byte change in a required or included conditional input invalidates acceptance. Canon inputs are included deliberately: a canon edit during an in-flight review invalidates the old verdict rather than leaving ambiguity.

### 2.3 Review artifact integrity

The review artifact cannot hash itself before its own verdict is written, and on repeat passes the same path is both prior input and new output. Therefore every review pass is commit-bound and prior-review input is revision-aware:

- every review pass — both `возврат` and `принята` — ends only after `chapters/reviews/<slug>.md` is committed;
- after every pass the reviewer/session records a durable Issue comment using exactly `REVIEW-PASS artifact=chapters/reviews/<slug>.md pass=<n> verdict=<возврат|принята> sha=<full-sha>`;
- if the verdict is `принята`, the same comment or a follow-up comment must also contain exactly `REVIEW-ACCEPTANCE artifact=chapters/reviews/<slug>.md sha=<full-sha>`; a final handoff may duplicate these lines but is not sufficient by itself;
- for pass 1 the input manifest uses `PREVIOUS_REVIEW_NONE`;
- for pass N>1 the reviewer takes the prior pass SHA from the latest earlier `REVIEW-PASS` comment, verifies `git log -1 --format=%H -- chapters/reviews/<slug>.md` equals that SHA before starting the new pass, uses `review_fingerprint.py --previous-review chapters/reviews/<slug>.md <prior-sha>` so the helper validates the immutable commit and hashes exact regular-file blob bytes, and records the resulting `PREVIOUS_REVIEW commit=<prior-sha> sha256=<hex>` line in the manifest;
- if an undocumented commit or working-tree edit touched the review file after the prior pass, the reviewer stops with `NEEDS DECISION` instead of silently absorbing it;
- the mutable current review file is never used as the hash source for the prior-review input;
- the canon keeper verifies before writing the passport:

```bash
git status --porcelain -- chapters/reviews/<slug>.md    # must be empty
git log -1 --format=%H -- chapters/reviews/<slug>.md   # must equal the externally recorded acceptance commit
```

- the externally recorded acceptance commit must be the latest commit touching that review file;
- the current review file must be clean and byte-identical to the accepted artifact at that commit;
- the canon keeper recomputes ordinary file inputs from the working tree and any `PREVIOUS_REVIEW` input from its recorded git commit, then compares all hashes with the verdict manifest;
- any mismatch means stop and request re-review.

### 2.4 Finding IDs in book reviews

Book review tables adopt stable finding IDs:

```markdown
| finding_id | Статус | Тест | Место | Дефект | Что исправить |
|---|---|---|---|---|---|
| r1-F01 | new/resolved/unresolved/regressed | ... | ... | ... | ... |
```

The English tokens in this column are machine-readable defect metadata only. They do not replace the existing Russian artifact statuses (`черновик`, `на аудите`, `сдана`, `открыт`, `закрыт`) or verdicts (`возврат`, `принята`).

Rules mirror Stage 1:

- IDs are `r<review-pass>-F<serial>`;
- unresolved IDs are carried forward into the next pass;
- the same ID unresolved after 2 author rework passes triggers `NEEDS DECISION`;
- new defects receive new IDs and do not masquerade as repeats;
- the outer review-round cap remains a backstop, not the semantic repeat counter.

### 2.5 `NEEDS DECISION` for epistemic or canon conflicts

Use `NEEDS DECISION` when the conflict is between canon, reviewer instructions, source hierarchy, or ambiguous epistemic status. The role does not resolve such conflicts by preferring whichever instruction is most recent in context.

In the book board this maps to the existing `Blocked` status plus a concrete decision comment/checklist entry.

### 2.6 Protected canon files

Formalize that `AGENTS.md`, `prompts/style_guide.md`, `prompts/write_chapter.md`, `prompts/roles/*`, and `prompts/author_hierarchy.md` change only through type `Канон`.

### Stage 2 verification

Exact checks:

```bash
python -m py_compile scripts/lint_chapter.py scripts/chapter_context.py
python -X utf8 scripts/lint_chapter.py --help >/dev/null
python C:/git/github-projects-workflow/scripts/review_fingerprint.py --help >/dev/null
git diff --check
```

Positive/negative fingerprint dry run in a temp directory:

1. copy a small fixture chapter/ledger/state/canon set outside the repo;
2. compute the manifest;
3. confirm identical rerun output;
4. change one byte in the fixture chapter;
5. confirm the manifest differs and the simulated passport gate rejects it;
6. repeat once with a canon file changed instead of the chapter.

Repository hygiene pass condition: only intended prompt/script files are staged; existing untracked `references/` material is not staged.

## Stage 3 — coding-repo execution safety

Primary target repo: `C:\git\opencart3`; reusable parts may live in `C:\git\github-projects-workflow`
Proposed issue: `agent-safety: evaluate Windows test lock and targeted live-system protocol`
Likely files if adopted: `scripts/tests-lock.ps1` plus focused tests in `github-projects-workflow`; `opencart3/.devin/prompts/00_start_session.md`, `50_commit_push.md`, `60_finish_session.md`, and `AGENTS.md` for usage/safety references. Any global `%APPDATA%\devin\AGENTS.md` change is a separate operator decision because that file is user configuration, not a repository artifact.

### 3.1 Test lock evaluation and rollout boundaries

Evaluate Prorab `tools/tests-lock.ps1` as a shared Windows test lock. Do not copy it blindly.

If code or substantial structure is copied, the destination must retain the MIT copyright and permission notice. Attribution must name the source repository and commit, either in the file header plus `licenses/prorab-MIT.txt` or an equivalent notices file.

Lock design constraints for this workstation:

- lock root is outside every repository: `%LOCALAPPDATA%\agent-test-locks` by default, with `AGENT_TEST_LOCKDIR` override;
- a repo/project subdirectory is used by default so unrelated repos do not serialize unnecessarily;
- no lock directory is created in a repository root;
- initial rollout is opt-in for agent-run test suites in one repo (`opencart3`) only;
- the lock is a coordination aid for cooperating agent sessions, not enforcement against non-participating processes;
- bypass risk is explicit: if a session or human runs tests outside the lock, the lock cannot guarantee isolation. If such a bypass causes a collision, rollout stops and the process is reconsidered;
- kill switch: remove wrapper references from prompts/docs; the script itself must not be required for normal human test runs.

Smoke command must prove the outside-repo contract. The wrapper is required to print a machine-readable effective lock directory line `LOCKROOT=<absolute-path>` before executing the inner command:

```powershell
$env:AGENT_TEST_LOCKDIR = Join-Path $env:LOCALAPPDATA 'agent-test-locks\smoke'
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/tests-lock.ps1 -Who smoke -- python -c "print('lock-ok')"
```

Expected result: exit 0; output contains `lock-ok`; output contains `LOCKROOT=` under `%LOCALAPPDATA%\agent-test-locks\smoke`; and the reported lock root is not inside the repository. A green smoke without the `LOCKROOT` assertion does not count.

Executable test matrix before any adoption reference:

| case | harness shape | expected |
|---|---|---|
| concurrent acquisition | two PowerShell wrapper processes started together, each writing start/end timestamps | both exit 0; exactly one holder per slot; timestamp intervals for the same slot do not overlap |
| stale lock | fixture owner heartbeat older than threshold with dead PID | wrapper recovers and exits 0 for the inner command |
| timeout | inner `python -c "import time; time.sleep(60)"` with short `-MaxMin` | wrapper exits 124 and releases the lock |
| Git Bash invocation | invoke through Git Bash using `cmd //c` pattern where needed | inner command output is present; no false-green empty `cmd /c` run |
| interrupt | terminate wrapper process in a controlled fixture | lock is released or becomes recoverable by heartbeat expiry |
| slots | `-Slots 2` with two isolated commands and a third competing command | first two may run concurrently; the third starts only after a slot is released |
| lock-root proof | capture wrapper output in smoke and matrix tests | `LOCKROOT=` is under the configured override/default outside-repo root; no lock path under the repo is reported |

The exit-code contract is fixed before implementation: timeout 124, bad parameters 2, command-not-found 127, Ctrl+C/interrupt 130, lock-loss 75, inner-command exit code otherwise. The matrix must be executable through a test harness or documented script, not prose-only.

Stale-lock operator runbook:

1. Do not delete the lock immediately.
2. Read `owner.txt`/heartbeat metadata: who, PID, command line, start time, last heartbeat.
3. Check whether that exact PID and start time are still alive.
4. If alive, stop and escalate; do not kill another session's process by name.
5. If dead/stale beyond the implemented threshold, let the wrapper recovery path handle it.
6. Manual deletion is only an operator action after the exact PID/start-time check, and it must be recorded in the relevant issue.

### 3.2 Targeted live-system protocol

Import only clauses tied to known local failure modes or existing production rules:

- **Rollback path first** — for OpenCart production the default rollback artifact is a revert/fix commit pushed through `git push server main` plus the existing post-deploy smoke checks. If a change is outside git deploy or mutates data, the task must name the concrete restore path before execution.
- **One change at a time** — tied to F-013/F-014 style failures where coupled config/network changes are hard to diagnose.
- **Verify from a fresh vantage point** — tied to F-014: a service answering locally is not evidence that nginx/docker/public network paths reach it.
- **Public smoke must test the changed route end-to-end** — tied to F-013: `docker compose up` success did not apply a bind-mounted nginx config.
- Temporary access removal is already covered by existing security policy; do not add extra machinery unless a concrete gap is identified.
- The Prorab lost-connection backoff rule is deferred to a VPS/fleet-specific task; it is not imported generically here without a mapped local incident.

### 3.3 Evidence-bound verification language

Extend existing verification language so review claims are evidence-bound:

- exact commit SHA;
- exact commands;
- exact deploy target;
- no claim that a suite is green unless the real output is cited.

### 3.4 Deferred tooling

- Full `ai-review.py` port. Its clean-context/diff-hash ideas should first be absorbed into skeptic/review prompts; the Claude-specific implementation may not fit the Devin-centered workflow.
- `check-internal-words.py` and internal-words pre-push hook. Useful for public repos, but current priority is unclear and false positives could block legitimate pushes.
- `hub-hook.py` merge-tree enforcement. Potentially valuable, but it changes central repository behavior and must be designed against the existing `server` post-receive deployment model.

### Stage 3 verification

Exact checks before adoption references are added:

```powershell
$env:AGENT_TEST_LOCKDIR = Join-Path $env:LOCALAPPDATA 'agent-test-locks\smoke'
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/tests-lock.ps1 -Who smoke -- python -c "print('lock-ok')"
python -m pytest tests -q
git diff --check
```

The implementation must include executable tests with names equivalent to `test_concurrent_acquisition`, `test_stale_lock_recovery`, `test_timeout_releases_lock`, `test_git_bash_invocation`, `test_interrupt_recovery`, and `test_slots_two`.

Additional pass conditions:

- the seven-row lock matrix above passes in a temp directory outside any repo;
- the smoke invocation proves the outside-repo lock root contract;
- no production deploy path depends on the lock;
- live-system protocol changes are docs-only unless separately approved;
- OpenCart post-deploy checks remain unchanged and passing.

## Stage 4 — evaluate after use, do not adopt now

Candidates for later only if Stages 1–3 show real value:

- Local owner-attention dashboard (`pult`). Current Project boards already provide tracking; a second dashboard is probably redundant.
- Model quota accounting. Useful only if multi-model quota exhaustion becomes a recurring operational constraint.
- AUTO mode. Currently undesirable: it weakens explicit human gates.
- Full coordinator/executor separation. Existing role separation and subagent policies already cover the useful part without owner-relay overhead.
- Generic canonical completion signal. Reconsider only after a concrete consumer/validator exists.

## Explicit non-goals

- No migration away from GitHub Issues/Projects.
- No parallel file workspace duplicating tasks, reports, and board state.
- No autonomous merge/push/AUTO queue.
- No wholesale copy of Prorab templates.
- No weakening of existing human approval, deploy, secrets, or failure-journal rules.
- No user-level config edits as hidden side effects of repo tasks.
- No operational metadata footer inside publishable `book_global` chapter prose.

## Proposed implementation order

1. Stage 1 canonical workflow hardening — low risk, benefits all repos. Includes fingerprint helper and explicit status-precondition documentation/verification.
2. Stage 2 `book_global` conveyor hardening — high value for text pipeline, low production risk.
3. Stage 3 coding-repo execution safety — higher operational risk; split lock-port and live-system docs if needed.
4. Stage 4 evaluation — only after measurable use of Stages 1–3.

## Remaining skeptic questions for implementation reviews

- Does the board precondition migration preserve existing Status options without data loss?
- Does the fingerprint helper produce stable output across Windows/Git Bash/WSL path spellings?
- Are finding IDs carried forward consistently enough for repeated-finding escalation?
- Does the test lock reduce real collisions without creating stale-lock outages?
- Which clauses still fail the test “would this have prevented a known local failure class?”

## Rollback strategy

- Stages 1–2 are mostly documentation/process changes plus small helpers and can be reverted by normal git revert.
- Stage 3 tooling is additive; if the lock or protocol creates friction, remove usage references first and retire the tool in a separate commit.
- No production behavior changes are part of this plan without their own implementation issue and verification.
