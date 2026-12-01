# Prorab adoption plan — staged cross-repo implementation

Coordination issue: https://github.com/Mkiv001-1/github-projects-workflow/issues/19
Source reviewed: https://github.com/gorodchikov/prorab at `f1419cb242b2d10c61ccfdeb63ecd29b4607e513` (`0.3.1`)
Date: 2026-12-01

## Decision

Adopt selected Prorab enforcement mechanisms into the existing GitHub/repo-centric workflow. Do **not** replace the current system with Prorab's parallel file workspace, dashboard, or owner-relay coordination model.

The current system already covers GitHub-native task governance, project-local rules, failure journals, domain-specific quality gates, production memory, and workstation-specific failure modes. Prorab's useful increment is narrower and more mechanical: stronger evidence binding, explicit terminal states, review-round discipline, and a few reusable safety tools.

## What is already covered locally and must not be duplicated

- GitHub Issue + Project board lifecycle, WIP limits, body checklist, absolute verified evidence URLs.
- `ghp.py` automation for board/status/documentation flow.
- Failure journal classes with pre-implementation lookup (`docs/failures/check.py` where present).
- Session-boundary prompts in `opencart3` and conveyor card types in `book_global`.
- Domain gates: trading experiment protocol, book source hierarchy and chapter lint, OpenCart deploy checks.
- Existing skeptic round cap and self-heal cap.

## Adoption principles

1. **Small stages, separate issues.** No cross-repo mega-change.
2. **No duplicate source of truth.** Board status remains the WIP signal; Prorab-style signals are compact completion snapshots, not a parallel tracker.
3. **Evidence must be bound to a concrete input.** A review or acceptance names the exact commit/file hash it covers; later edits invalidate it.
4. **Decision points are explicit.** Agents stop at `NEEDS DECISION` instead of improvising outside scope.
5. **Round limits force escalation.** Repeated review/rework failure becomes a human decision, not endless polishing.
6. **Tools are adopted only after local verification.** A script being useful in Prorab is not evidence it fits this workstation or these repos.

## Stage 1 — canonical workflow hardening

Target repo: `C:\git\github-projects-workflow`
Proposed issue: `workflow: add completion signals, evidence-bound review, and explicit decision gates`
Likely files: `skills/github-projects-workflow/SKILL.md`, `skills/pass-to-skeptic/SKILL.md`, possibly a short `README.md` summary. No `ghp.py` schema or behavior change in the first pass.

### Adopt

- Add a canonical **completion signal** block for non-trivial agent work:

```text
STATUS: DONE | STOPPED | NEEDS DECISION | FAILED | READY-FOR-CHECK
ARTIFACTS: <paths or none>
VERIFICATION: <commands/results or not run>
COMMIT: <sha or none>
NEEDED FROM OWNER: <nothing | concrete decision/action>
NEXT: <single next action or none>
```

This block complements, not replaces, Issue body checklist and board Status.

- Extend `pass-to-skeptic` so a review packet must state:
  - base/head commit or content hash;
  - touched file list;
  - verification commands and outputs;
  - exact scope invalidated by later edits.
- Add a canonical `NEEDS DECISION` outcome mapping:
  - board Status = `Blocked` where the project supports it;
  - Issue comment/body states options + recommendation;
  - work does not continue in the ambiguous direction.
- Tighten round semantics without duplicating existing caps:
  - self-heal cap remains 3 fix attempts per failure;
  - skeptic/review escalation cap remains 6 unless project policy says otherwise;
  - repeated failure on the same blocker after 2 rounds requires an explicit decision instead of another silent retry.
- Clarify protected process files: canonical skills, hooks, gates, reviewer prompts, and project role definitions are changed only through their own tracked task, not as incidental edits inside feature work.

### Verify

- Docs render as valid Markdown.
- `python scripts/ghp.py --help` and existing script tests still pass.
- No change weakens the existing GitHub Projects lifecycle.
- Skeptic review of the diff passes.

## Stage 2 — `book_global` conveyor hardening

Target repo: `C:\git\book_global`
Proposed issue: `conveyor: add role completion signals and hash-bound review acceptance`
Likely files: `prompts/write_chapter.md`, `prompts/roles/roster.md`, `prompts/roles/reviewer.md`, `prompts/roles/canon_keeper.md`; `system_prompt.md` only where it duplicates the same operational instructions for external chats.

### Adopt

- Add a compact completion signal to role outputs in `prompts/write_chapter.md` and/or role files:

```text
РОЛЬ: <role>
СТАТУС: DONE | STOPPED | NEEDS DECISION | FAILED | READY-FOR-CHECK
ВХОД: <input files + commit/hash>
АРТЕФАКТ: <output file>
СЛЕДУЮЩАЯ РОЛЬ: <role or none>
ТРЕБУЕТСЯ РЕШЕНИЕ: <none | options + recommendation>
```

- Bind review acceptance to exact inputs:
  - reviewer verdict names the chapter file and ledger file with git commit or sha256, plus the `STATE.md` revision used as context;
  - the acceptance gate is invalidated by post-verdict edits to the chapter or ledger;
  - `STATE.md` is contextual input, not part of the immutable acceptance set, because the canon keeper's later passport update intentionally changes it;
  - if `STATE.md` changed independently before passport creation, the canon keeper must state whether the new context invalidates the review.
- Add explicit revision-round discipline:
  - first and second reviewer return are normal author rework;
  - after the third unresolved return, stop and ask for a human/canon decision rather than another automatic rewrite.
- Add `NEEDS DECISION` for conflicts between canon, reviewer instructions, source hierarchy, or ambiguous epistemic status.
- Formalize protected canon files: `AGENTS.md`, `prompts/style_guide.md`, `prompts/write_chapter.md`, `prompts/roles/*`, and `prompts/author_hierarchy.md` change only through type `Канон`.

### Verify

- `python -X utf8 scripts/lint_chapter.py --help` still runs.
- Role docs remain internally consistent: roster, write_chapter, reviewer, canon keeper.
- A dry-run sample review/passport transition shows the hash/commit gate is enforceable.
- No untracked reference-library files are accidentally staged.

## Stage 3 — coding-repo execution safety

Primary target repo: `C:\git\opencart3`; reusable parts may live in `C:\git\github-projects-workflow`
Proposed issue: `agent-safety: evaluate and port Prorab test lock + live-system change protocol`
Likely files if adopted: `scripts/tests-lock.ps1` plus focused tests in `github-projects-workflow`; `opencart3/.devin/prompts/00_start_session.md`, `50_commit_push.md`, `60_finish_session.md`, and `AGENTS.md` for usage/safety references. Any global `%APPDATA%\\devin\\AGENTS.md` change is a separate operator decision because that file is user configuration, not a repository artifact.

### Adopt cautiously

- Evaluate Prorab `tools/tests-lock.ps1` as a shared Windows test lock:
  - prefer adapting the mechanism over blindly copying;
  - preserve MIT attribution if copying code or substantial structure;
  - test atomic acquisition, stale lock cleanup, timeout behavior, Git Bash invocation, and parallel pytest runs before adoption.
- Add a concise live-system change protocol where production work is governed:
  - rollback path first;
  - one change at a time;
  - check from a fresh connection/session;
  - lost connection means stop, not reconnect loops;
  - temporary access is enumerated and removed.
- Extend existing verification language so review claims are evidence-bound:
  - exact commit SHA;
  - exact commands;
  - exact deploy target;
  - no claim that a suite is green unless the real output is cited.

### Defer until separately justified

- Full `ai-review.py` port. Its clean-context/diff-hash ideas should first be absorbed into skeptic/review prompts; the Claude-specific implementation may not fit the Devin-centered workflow.
- `check-internal-words.py` and internal-words pre-push hook. Useful for public repos, but current priority is unclear and false positives could block legitimate pushes.
- `hub-hook.py` merge-tree enforcement. Potentially valuable, but it changes central repository behavior and must be designed against the existing `server` post-receive deployment model.

### Verify

- Lock script tests run in a temp directory outside any repo.
- No production deploy path depends on the new lock until it has passed controlled local tests.
- Live-system protocol changes are docs-only unless separately approved.
- OpenCart post-deploy checks remain unchanged and passing.

## Stage 4 — evaluate after use, do not adopt now

Candidates for later only if Stage 1–3 show real value:

- Local owner-attention dashboard (`pult`). Current Project boards already provide tracking; a second dashboard is probably redundant.
- Model quota accounting. Useful only if multi-model quota exhaustion becomes a recurring operational constraint.
- AUTO mode. Currently undesirable: it weakens explicit human gates.
- Full coordinator/executor separation. Existing role separation and subagent policies already cover the useful part without owner-relay overhead.

## Explicit non-goals

- No migration away from GitHub Issues/Projects.
- No parallel file workspace duplicating tasks, reports, and board state.
- No autonomous merge/push/AUTO queue.
- No wholesale copy of Prorab templates.
- No weakening of existing human approval, deploy, secrets, or failure-journal rules.

## Proposed implementation order

1. Stage 1 canonical workflow hardening — low risk, benefits all repos.
2. Stage 2 `book_global` conveyor hardening — high value for text pipeline, low production risk.
3. Stage 3 coding-repo execution safety — higher operational risk; split lock-port and live-system docs if needed.
4. Stage 4 evaluation — only after measurable use of Stages 1–3.

## Skeptic questions to answer before implementation

- Does the completion signal duplicate the Issue checklist or board state in a way that will drift?
- Is sha256/hash binding enforceable in multi-file, uncommitted, or partially committed workflows?
- Do round caps create false blocked states for large legitimate tasks?
- Is the test lock actually needed given current parallel-session usage, and can it create deadlocks or false confidence?
- Which parts are process theater rather than mechanisms that would have prevented a known local failure class?

## Rollback strategy

- Stages 1–2 are documentation/process changes and can be reverted by normal git revert.
- Stage 3 tooling is additive; if the lock or protocol creates friction, remove usage references first and retire the tool in a separate commit.
- No production behavior changes are part of this plan without their own implementation issue and verification.
