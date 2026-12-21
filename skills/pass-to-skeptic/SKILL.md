---
name: pass-to-skeptic
description: Adversarial review before Done when project policy requires skeptic
triggers:
  - user
  - model
allowed-tools:
  - read
  - exec
  - run_subagent
---

# Pass Task to Skeptic Review

Use when project policy requires skeptic (always, or experiments/research only).

## Steps

1. **Round control:** `python <canon>/scripts/ghp.py rounds <issue>` —
   counts prior Skeptic Review verdicts. Current cap semantics: **6 recorded
   `NEEDS REWORK` verdicts**; `PASS` terminates the loop and is not a rework
   count. If NEEDS REWORK >= cap: `--escalate` posts a comment and attempts
   Status → **Blocked**. Do NOT launch another silent rework cycle — a human
   decides whether the approach itself is wrong.

   Owner extension is manual, not machine-readable in current `ghp`: the owner
   writes a dated Issue comment explicitly overriding the cap, and the next
   review request quotes it. `ghp rounds --escalate` may still report cap
   reached; the extension is a visible human decision, not a silent bypass.

2. Set board Status → **In review**. If the status option is absent, stop and
   apply the canonical board precondition/migration runbook; do not emulate
   review state through labels/comments/title.

3. Gather: Issue URL, results `.md` (pushed), git SHA, AGENTS.md rules,
   and — if the repo has `docs/failures/INDEX.md` — the failure classes
   matching the diff (`python docs/failures/check.py --diff`).

4. Build the evidence packet. For committed code review require:

   ```text
   VALID FOR:
   base_sha: <full sha>
   head_sha: <full sha>
   branch: <branch>
   touched_files:
   - <repo-relative-posix-path>
   clean_check: git status --porcelain -- <touched_files> => EMPTY
   ```

   The reviewer covers exactly `git diff <base>...<head>`. `touched_files` is
   sorted and repo-relative with `/`. Any later commit, rebase, or working-tree
   edit to a touched path invalidates the verdict. No separate normalized diff
   hash is required for a clean committed range.

   For uncommitted or text-artifact review use
   `python <canon>/scripts/review_fingerprint.py` and include its exact
   `INPUT FINGERPRINTS` output. Do not substitute an “equivalent” hand-built
   hash command once the helper is available.

5. Launch skeptic subagent (profile `skeptic` / project `skeptic-review`
   skill). The prompt MUST include the evidence packet, touched file list,
   the round number from step 1, and instruct the skeptic to check
   `docs/failures/INDEX.md` for known classes in that area
   (cite F-NNN, don't re-derive).

6. Skeptic writes verdict `.md` if needed → commit+push → absolute URL comment (`document-progress`).

7. Verdict (the caller session applies the column, matching `agents/ROSTER.md`):
   - **PASS** → Status Done + close Issue (`ghp.py done <N>`)
   - **NEEDS REWORK** → Status In Progress. Each finding maps to a journal
     class (bump `instances`/`last seen` or write a new entry in the same
     commit as the rework). The rework commit MUST re-run the probes that
     caught the findings AND the suite covering the touched area — not
     only the new fix.
   - **FAIL** → Status Todo or Ready, or a new Issue
   - **BLOCKED** (no valid verdict: evidence unavailable or unverified) →
     Status Blocked. The comment names the missing evidence and the unblock
     condition. BLOCKED is not a round verdict and does not count in
     `ghp rounds`.

## Verdict contract

A verdict advances work only when it is valid for the exact input it
reviewed:

- Required fields: round `rN`, the `VALID FOR` packet (or
  `INPUT FINGERPRINTS`), the commands actually run and their observed
  results, and per-criterion coverage (`covered` / `uncovered`).
- Static inspection covers diff correctness; it does not cover runtime
  behavior. A behavior change with no executed check is **BLOCKED**, not
  PASS.
- An incomplete reply is BLOCKED unless one focused follow-up resolves it.
- Never convert missing execution into a pass. PASS requires every
  acceptance criterion covered by evidence.
- Publish BLOCKED as a plain comment, not with the canonical
  `## Skeptic Review rN` heading: it must stay invisible to the cap
  counter.
- After a repair, the verdict is valid only for the new head; re-review
  and re-run the applicable checks.

## Finding IDs

Every adversarial verdict that can cause rework must carry a finding table:

```markdown
| finding_id | status | severity | summary |
|---|---|---|---|
| r2-F01 | new | blocker | <one line> |
```

Rules:

- IDs are `r<review-round>-F<serial>`.
- Closed status enum is exactly `new`, `resolved`, `unresolved`, `regressed`.
- Next reviewer carries forward every prior finding and marks it accordingly.
- For repeat counting, `unresolved` and `regressed` count as unresolved;
  `new` begins counting only after the next rework pass.
- If the same finding ID remains unresolved after **2 rework attempts**, the
  next state is `NEEDS DECISION`, not another silent retry.
- New defects receive new IDs and do not count as repeats of old findings.
- An identical repeated failure (same command, same error, no new fix
  evidence) escalates to `NEEDS DECISION` immediately, even when the global
  6-round cap still has room.

## Research skills bridge (`skeptic-review`)

The global `skeptic-review` skill for experiments/research returns domain
verdicts in Russian (`«есть» / «пограничный» / «пусто» / «опровергнуто» /
«недействителен»`). `scripts/ghp.py rounds` matches only the canonical
heading (`HEAD_RE`), so a research verdict published to a GitHub Issue
MUST start with:

```text
## Skeptic Review rN — PASS | NEEDS REWORK | FAIL
```

and carry the domain verdict and its evidence right after the heading.
Map explicitly: a borderline result is NEEDS REWORK, an invalid experiment
is FAIL; a null result may be PASS only when the analysis itself is valid.
Without the canonical heading the round is invisible to the cap/escalation
logic.
