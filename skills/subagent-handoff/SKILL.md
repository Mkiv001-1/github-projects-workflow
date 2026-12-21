---
name: subagent-handoff
description: >-
  Structured handoff artifact for subagent chains (JSON: task,
  files_to_change, design_decisions, constraints, validation, known_risks).
  Use ONLY when a task is explicitly split across multiple agents — prevents
  full-context passing and lost constraints between agents. Never an
  obligation to use subagents; single-agent tasks skip this entirely.
triggers:
  - user
  - model
allowed-tools:
  - read
  - write
  - edit
---

# Subagent handoff convention

When the orchestrator splits one task across multiple subagents
(e.g. planner → implementer → skeptic), each agent's output MUST end
with a machine-readable handoff block. The next agent's prompt embeds
that block INSTEAD of re-deriving context — this is what stops
constraints from evaporating between hops.

## When it applies

- Multi-agent execution chains ONLY. A single agent doing its own work writes no
  JSON handoff artifact; for cross-session continuity it maintains the Issue
  body's `Current handoff` per `skills/github-projects-workflow`.
- Subagents are used on explicit request/policy only; this convention
  introduces no obligation to use them.

## The artifact

A fenced `handoff` JSON block as the last section of the agent's
result message (and, for long chains, mirrored to
`docs/implementation/<issue>-handoff.json` so it survives context
compaction):

```handoff
{
  "issue": 34,
  "task": "what THIS agent was asked to do, one line",
  "files_to_change": ["path/a.py", "path/b.md"],
  "files_touched": ["path/a.py"],
  "design_decisions": ["load-bearing choice + why, one line each"],
  "constraints": ["normative rules the next agent must not violate —
                   six board columns, no git add -A, fail-closed ordering, …"],
  "validation": {"suite": "546 passed, 30 skipped",
                 "cmds": ["python -m pytest tests/ -x -q"]},
  "known_risks": ["unverified claim", "edge case left open"],
  "next": "what the next agent should do with this"
}
```

Rules:

- `design_decisions` and `constraints` are the point — a handoff that
  carries only file lists loses exactly the context that matters.
- The receiving agent treats `constraints` as binding and verifies
  `validation.cmds` itself before trusting the suite claim (a green claim
  that was never re-run is a failure class, not evidence).
- Skeptic agents get the implementer's handoff verbatim in their
  prompt, then write their own verdict doc as usual — the review doc
  is the skeptic's handoff.
- A handoff never substitutes for the issue/board lifecycle: status
  transitions and checklist updates still happen per
  `skills/github-projects-workflow`.

## Run checkpoint (long chains)

The orchestrator alone keeps one checkpoint per run, e.g.
`.pipeline/<run-id>/state.md`. It is working memory for the run, not a
second tracker:

- Records: run id, objective, constraints, acceptance criteria, route,
  ordered tickets, active stage, repair count.
- After each child result: child task id, verdict, changed paths, gate
  evidence.
- On resume: identify the run by id, reconcile an interrupted edit
  against the working tree, and revalidate gates whose inputs changed.
- Raw logs and source stay in child sessions; the checkpoint carries
  verdicts, paths and evidence summaries only.
- It never replaces the Issue body or board Status
  (`skills/github-projects-workflow`).

## Project adapter

This procedure is canonical here. A project keeps only a thin adapter
(extra constraints, repo-specific paths) in
`.devin/skills/subagent-handoff/SKILL.md` and points at this file; it does
not fork the full text.
