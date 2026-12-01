# Prorab adoption plan — staged cross-repo implementation

Coordination issue: https://github.com/Mkiv001-1/github-projects-workflow/issues/19
Source reviewed: https://github.com/gorodchikov/prorab at `f1419cb242b2d10c61ccfdeb63ecd29b4607e513` (`0.3.1`, MIT)
Date: 2026-12-01
Current revision: r2, after skeptic r1 (`NEEDS REWORK`)

## Decision

Adopt selected Prorab enforcement mechanisms into the existing GitHub/repo-centric workflow. Do **not** replace the current system with Prorab's parallel file workspace, dashboard, AUTO mode, or owner-relay coordination model.

The useful increment is narrower than the full Prorab method: stronger evidence binding, explicit decision gates, deterministic round escalation, and carefully evaluated safety tooling. Anything that duplicates GitHub Issues/Projects or creates a second drifting status channel is rejected or deferred.

## Skeptic r1 disposition

Skeptic r1 correctly identified six structural weaknesses in the first draft. This revision makes the following corrections:

1. Board-status handling is now explicit for projects whose Status field lacks `In review` or `Blocked`.
2. Hash/commit binding is deterministic rather than subjective.
3. A generic canonical completion signal is deferred; only artifact-local role signals are considered for `book_global`, where the next role is an actual consumer.
4. Round-cap semantics are unified around repeated unresolved findings, not raw round count alone.
5. Ownership, versioning, licensing, lock rollout, and bypass limitations are explicit.
6. Verification bullets are converted into reproducible commands or observable pass/fail conditions.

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
| Shared reusable scripts | `C:\git\github-projects-workflow\scripts` | yes | canonical Issue; projects reference or consciously vendor a version |
| User-level `%APPDATA%\devin\AGENTS.md` | operator/user config | no | separate operator decision; never edited as a side effect of a repo task |
| Imported Prorab code/text | destination repo | yes | MIT copyright + permission notice retained, source URL and commit recorded |

## Adoption principles

1. **Small stages, separate issues.** No cross-repo mega-change.
2. **No duplicate source of truth.** Board Status remains the WIP signal; the Issue body checklist remains the phase checklist; comments remain history.
3. **Evidence must be bound to a concrete input.** A review or acceptance names the exact commit or per-file sha256 set it covers; later edits invalidate it by rule, not by judgment.
4. **Decision points are explicit.** Agents stop at `NEEDS DECISION` instead of improvising outside scope.
5. **Round limits force escalation.** Repeated unresolved findings become a human decision, not endless polishing.
6. **Tools are coordination aids, not security boundaries.** A lock or prompt that can be bypassed must not be described as enforcement against non-participating processes.

## Stage 1 — canonical workflow hardening

Target repo: `C:\git\github-projects-workflow`
Proposed issue: `workflow: evidence-bound review, decision gates, and status fallback`
Likely files: `skills/github-projects-workflow/SKILL.md`, `skills/pass-to-skeptic/SKILL.md`, `scripts/ghp.py`, focused tests in `tests/`, possibly a short `README.md` summary.

### 1.1 Board-status compatibility

Observed fact: project #7 currently exposes only `Todo`, `In Progress`, and `Done`; `ghp review 19` fails because no `In review`/`Review` option exists. The first implementation must not assume all project boards have the full canonical status set.

Adopt this deterministic fallback in `ghp.py` convenience verbs:

- `ghp review <issue>`:
  - if `In review` or `Review` exists, set it as today;
  - otherwise leave board Status unchanged, print a clear warning that the review gate must be represented in the Issue body checklist/comment, and exit 0.
- `ghp block <issue>`:
  - if `Blocked` exists, set it as today;
  - otherwise try `Todo` as the non-active fallback, print a clear warning, and exit 0;
  - if neither exists, leave Status unchanged, print a warning, and exit 0.
- Direct `ghp status <issue> <name>` still fails when `<name>` does not exist. The fallback is only for workflow verbs where the canonical process defines a degradation path.
- The fallback is a compatibility path, not a claim that board schema migration is unnecessary. A separate operator decision may add missing status options to project boards; this plan does not require that migration.

Required test cases:

- review with existing `In review` sets it;
- review without `In review` leaves Status unchanged, warns, exits 0;
- block with existing `Blocked` sets it;
- block without `Blocked` but with `Todo` sets `Todo`, warns, exits 0;
- direct status set to a missing option remains an error.

### 1.2 Evidence-bound review

Extend `pass-to-skeptic` and review documentation with exact input binding.

For committed code review:

- the review packet names `base_sha`, `head_sha`, branch, and touched files;
- the reviewer covers `git diff <base>...<head>`;
- the working tree must be clean for touched paths at handoff;
- any new commit, rebase, or working-tree edit to a touched path invalidates the verdict;
- a verdict must include `VALID FOR: <base>..<head>` or it is incomplete.

For uncommitted or text-artifact review:

- the packet names every input artifact explicitly;
- each artifact carries a sha256 line produced by a helper or equivalent command;
- adding, removing, renaming, or editing any artifact in scope invalidates the verdict;
- there is no subjective “small edit” exception. If the diff is important enough to keep, it is important enough to re-review or explicitly scope out.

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

- use `ghp block` where supported or its deterministic fallback;
- record the decision request in the Issue body checklist and/or comment;
- do not continue in the ambiguous direction;
- do not create a new board status just for this outcome.

### 1.4 Round-cap semantics

Unify the existing caps and the Prorab-inspired escalation rule:

- self-heal cap remains **3 fix attempts per failure**;
- overall skeptic/review round cap remains **6** unless project policy says otherwise;
- a repeated unresolved finding is counted by a stable finding ID or fingerprint assigned in the review verdict, not by prose similarity;
- if the same finding ID remains unresolved after **2 rework attempts**, the next state is `NEEDS DECISION` rather than another silent retry;
- genuinely new findings do not reset the total round count, but they also do not count as repeats of an old finding;
- the owner may grant a dated extension in an Issue comment; otherwise the cap is not bypassed.

### 1.5 Protected process files

Clarify that canonical skills, hooks, gates, reviewer prompts, and project role definitions are changed only through their own tracked task, not as incidental edits inside feature work.

### 1.6 Canonical completion signal — deferred

Do **not** adopt a generic Prorab-style completion signal in the canonical workflow yet. It currently has no distinct consumer beyond the Issue body checklist, board Status, and verification comments, so it would create duplication and drift.

Reconsider only if a concrete consumer is implemented, such as `ghp` validating a machine-readable final comment. The `book_global` artifact-local signal in Stage 2 is narrower and has an actual consumer: the next role.

### Stage 1 verification

Exact checks:

```bash
python -m pytest tests -q
python -m pytest tests/test_ghp_status.py -q
python scripts/ghp.py --help >/dev/null
git diff --check
```

Pass conditions:

- all tests pass;
- new fallback tests cover the four compatibility cases listed above;
- no direct-status missing-option error is removed;
- docs do not claim that fallback statuses are enforcement.

## Stage 2 — `book_global` conveyor hardening

Target repo: `C:\git\book_global`
Proposed issue: `conveyor: artifact-local role signals and deterministic review fingerprints`
Likely files: `prompts/write_chapter.md`, `prompts/roles/roster.md`, `prompts/roles/reviewer.md`, `prompts/roles/canon_keeper.md`, possibly `system_prompt.md` where it duplicates the same operational instructions, plus a small helper such as `scripts/hash_files.py`.

### 2.1 Artifact-local role completion signal

Add a compact footer to the artifact produced by a role, not as a separate tracker and not as a replacement for the board:

```text
РОЛЬ: <role>
СТАТУС: DONE | STOPPED | NEEDS DECISION | FAILED | READY-FOR-CHECK
ВХОД: <input files>
АРТЕФАКТ: <this output file>
СЛЕДУЮЩАЯ РОЛЬ: <role or none>
ТРЕБУЕТСЯ РЕШЕНИЕ: <none | options + recommendation>
```

Rules:

- the footer lives inside the artifact it describes;
- the next role is the consumer;
- it is not copied into a parallel dashboard or used as a second source of task status;
- if the artifact is edited after the footer, the footer is stale and must be regenerated by the responsible role.

### 2.2 Deterministic review fingerprints

Implement or adopt a small helper, for example:

```bash
python -X utf8 scripts/hash_files.py chapters/<slug>.md chapters/ledgers/<slug>.md chapters/STATE.md
```

Output format is deterministic and reviewable:

```text
sha256  <hex>  chapters/<slug>.md
sha256  <hex>  chapters/ledgers/<slug>.md
sha256  <hex>  chapters/STATE.md
```

Reviewer requirements:

- the verdict embeds the exact fingerprint block for chapter, ledger, and `chapters/STATE.md` as read by the reviewer;
- the verdict is valid only for that exact set of hashes;
- chapter or ledger change after the verdict always invalidates acceptance;
- `chapters/STATE.md` is also part of the fingerprint. Because project policy is one active conveyor card at a time, an independent `STATE.md` change before passport creation is abnormal and invalidates acceptance rather than triggering a judgment call;
- the canon keeper reruns the same command before writing the passport. Any mismatch means stop and request re-review.

### 2.3 Revision-round discipline

- first and second reviewer return are normal author rework;
- if the same finding ID remains unresolved after 2 rework attempts, stop with `NEEDS DECISION`;
- after the third unresolved return overall, stop and ask for a human/canon decision rather than another automatic rewrite;
- the owner/canon decision may explicitly reset or extend the round count with a date.

### 2.4 `NEEDS DECISION` for epistemic or canon conflicts

Use `NEEDS DECISION` when the conflict is between canon, reviewer instructions, source hierarchy, or ambiguous epistemic status. The role does not resolve such conflicts by preferring whichever instruction is most recent in context.

### 2.5 Protected canon files

Formalize that `AGENTS.md`, `prompts/style_guide.md`, `prompts/write_chapter.md`, `prompts/roles/*`, and `prompts/author_hierarchy.md` change only through type `Канон`.

### Stage 2 verification

Exact checks:

```bash
python -m py_compile scripts/lint_chapter.py scripts/chapter_context.py scripts/hash_files.py
python -X utf8 scripts/lint_chapter.py --help >/dev/null
python -X utf8 scripts/hash_files.py chapters/STATE.md
git diff --check
```

Positive/negative fingerprint dry run in a temp directory:

1. copy a small fixture chapter/ledger/state trio outside the repo;
2. compute fingerprints;
3. confirm identical rerun output;
4. change one byte in the fixture chapter;
5. confirm the fingerprint block differs and the simulated passport gate rejects it.

Repository hygiene pass condition: only intended prompt/script files are staged; existing untracked `references/` material is not staged.

## Stage 3 — coding-repo execution safety

Primary target repo: `C:\git\opencart3`; reusable parts may live in `C:\git\github-projects-workflow`
Proposed issue: `agent-safety: evaluate Windows test lock and targeted live-system protocol`
Likely files if adopted: `scripts/tests-lock.ps1` plus focused tests in `github-projects-workflow`; `opencart3/.devin/prompts/00_start_session.md`, `50_commit_push.md`, `60_finish_session.md`, and `AGENTS.md` for usage/safety references. Any global `%APPDATA%\devin\AGENTS.md` change is a separate operator decision because that file is user configuration, not a repository artifact.

### 3.1 Test lock evaluation and rollout boundaries

Evaluate Prorab `tools/tests-lock.ps1` as a shared Windows test lock. Do not copy it blindly.

If code or substantial structure is copied, the destination must retain the MIT copyright and permission notice. Attribution must name the source repository and commit, either in the file header plus `licenses/prorab-MIT.txt` or an equivalent notices file.

Lock design constraints for this workstation:

- lock root is outside every repository, preferably `%LOCALAPPDATA%\agent-test-locks` with an `AGENT_TEST_LOCKDIR` override;
- a repo/project subdirectory is used by default so unrelated repos do not serialize unnecessarily;
- no lock directory is created in a repository root;
- initial rollout is opt-in for agent-run test suites in one repo (`opencart3`) only;
- the lock is a coordination aid for cooperating agent sessions, not enforcement against non-participating processes;
- bypass risk is explicit: if a session or human runs tests outside the lock, the lock cannot guarantee isolation. If such a bypass causes a collision, rollout stops and the process is reconsidered;
- kill switch: remove wrapper references from prompts/docs; the script itself must not be required for normal human test runs.

Minimum test matrix before any adoption reference:

1. two concurrent invocations: exactly one holds the first lock slot;
2. stale lock with dead owner: recovered according to the timeout rule;
3. `-MaxMin` timeout: command is stopped and lock released;
4. Git Bash invocation does not produce the known `cmd /c` false-green path problem;
5. Ctrl+C or simulated termination releases or expires the lock;
6. parallel pytest smoke runs do not share mutable temp/port state unless `-Slots` explicitly allows it.

### 3.2 Targeted live-system protocol

Import only clauses tied to known local failure modes or existing production rules:

- **Rollback path first** — applies to production deployment/config changes; tied to the existing `server` post-receive deployment model.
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
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/tests-lock.ps1 -Who smoke -- python -c "print('lock-ok')"
python -m pytest tests -q
git diff --check
```

Additional pass conditions:

- the six-case lock matrix above passes in a temp directory outside any repo;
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

## Proposed implementation order

1. Stage 1 canonical workflow hardening — low risk, benefits all repos, but includes a small tested `ghp.py` fallback behavior change.
2. Stage 2 `book_global` conveyor hardening — high value for text pipeline, low production risk.
3. Stage 3 coding-repo execution safety — higher operational risk; split lock-port and live-system docs if needed.
4. Stage 4 evaluation — only after measurable use of Stages 1–3.

## Remaining skeptic questions for implementation reviews

- Does the chosen board fallback behave correctly on every project-local Status set?
- Does the fingerprint helper produce stable output across Windows/Git Bash/WSL path spellings?
- Are finding IDs/fingerprints assigned consistently enough for round-cap counting?
- Does the test lock reduce real collisions without creating stale-lock outages?
- Which clauses still fail the test “would this have prevented a known local failure class?”

## Rollback strategy

- Stages 1–2 are mostly documentation/process changes plus small helpers and can be reverted by normal git revert.
- Stage 3 tooling is additive; if the lock or protocol creates friction, remove usage references first and retire the tool in a separate commit.
- No production behavior changes are part of this plan without their own implementation issue and verification.
