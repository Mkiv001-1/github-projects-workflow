# Verdict evidence contract, repair budget, and run checkpoint (#38)

## Task

Strengthen `skills/pass-to-skeptic` with an evidence-bound verdict contract
and repair budget, and add an orchestrator-owned run checkpoint to
`skills/subagent-handoff`.

## Context

Source of the ideas: `Manavv007/Multi-agent-system-opencode` (an OpenCode
multi-agent setup). Its useful parts are not the agent files themselves but
four process rules: a verdict advances work only with evidence, an incomplete
reply is BLOCKED, missing execution is never converted into a pass, and a long
run keeps one checkpoint file owned by the orchestrator.

The canon already had a 6-round NEEDS-REWORK cap (`ghp rounds`) and a
2-attempts-per-finding rule. What was missing:

- no definition of what makes a verdict valid;
- no BLOCKED outcome, so missing evidence had no legal state;
- no explicit rule that static review cannot pass a behavior change;
- no per-run state file that survives context compaction between subagents.

The permission-matrix idea from the same repository was not applied: role
permissions are an OpenCode agent-config concern, not part of this canon.

## Changes

`skills/pass-to-skeptic/SKILL.md`

- Step 7 now maps BLOCKED to Status Blocked and states it is not a counted
  round.
- New `## Verdict contract`: required evidence fields, static vs execution
  evidence, BLOCKED publication format, no PASS with uncovered criteria, and
  re-validation after a repair.
- Finding IDs: an identical repeated failure escalates to NEEDS DECISION even
  when the global cap has room.

`skills/subagent-handoff/SKILL.md`

- New `## Run checkpoint (long chains)`: `.pipeline/<run-id>/state.md` fields,
  single writer, resume/reconcile rules, raw logs stay in child sessions, and
  the checkpoint never replaces the Issue lifecycle.

## Verification

| Check | Result |
|---|---|
| `python -m pytest tests/ -q` | 133 passed |
| `python scripts/failure_check.py --diff` | F-001 hits `skills/**/SKILL.md`; prevention `tests/test_frontmatter.py` ran and passed |
| `python scripts/canon_lint.py` | 2 pre-existing errors in `alpha_discovery` (missing roster stamp, missing failure INDEX); no warning for the changed skills |

`canon_lint` errors belong to another repository and are out of scope for
this Issue; they were present before this change.

## Files changed

- `skills/pass-to-skeptic/SKILL.md`
- `skills/subagent-handoff/SKILL.md`
- `docs/implementation/2026-12-21-verdict-contract-38.md`
