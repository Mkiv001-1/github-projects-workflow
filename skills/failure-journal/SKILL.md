---
name: failure-journal
description: >-
  Record rework-costing failures as classes in the project's
  docs/failures/INDEX.md (F-NNN) and read station classes (W-NNN) from the
  github-projects-workflow canon. Use before editing files, when a skeptic
  round returns NEEDS REWORK, when the same failure repeats, or when a
  defect escapes a green suite.
---

# Failure journal

Every repository under `C:\Git` has `docs/failures/INDEX.md`. An empty index is valid. A missing file is a defect.

Station classes for this Windows workstation live in `docs/failures/STATION.md` of `github-projects-workflow` and use ids `W-NNN`. Project classes use `F-NNN` in that project's `docs/failures/INDEX.md`. Numbers are not shared across repositories. A project entry cites `W-NNN` instead of copying the station count.

Read both before editing:

```text
python C:\Git\github-projects-workflow\scripts\failure_check.py --diff
```

If the project has `docs/failures/check.py`, also run `python docs/failures/check.py --lint` for checks that have landed in that repository.

## When to write

Write when a skeptic review returns NEEDS REWORK, the same root cause fails twice, a defect escapes a green suite, or a rework itself breaks a neighboring path. One entry is one class, not one finding.

Do not journal a typo caught and fixed in the same edit, or an environment flake.

## Entry

```text
### F-NNN short class name
- kind: code | process | venture
- area: file globs where the class bites ("-" = not a file; `--diff` skips it, `--all` lists it)
- symptom: what was observed
- root_cause: why it happened
- fix: what closed this instance
- prevention: the check that stops the class
- prevention_state: proposed | landed(<where the check runs>) | retired
- issues: #12
- instances: N (last seen YYYY-MM-DD)
```

`kind` may be `ops` or `research` in a project that says so in its adapter. The fields stay the same.

The index table is one line per class: id, name, kind, count, last seen, issue numbers. The story stays in the `###` entry. A repeat bumps `instances` and appends the issue. It does not create a new id. `prevention` is a probe, test, or gate. `landed` is set only when that check actually runs. The journal edit lands in the same commit as the fix.

A project entry may cite a station class (`issues: #4, W-001`) instead of retelling it.

## Skeptic

Every NEEDS REWORK finding cites an existing `F-NNN` or `W-NNN`, or requires a new class in the same commit as the fix. A rework round does not close without that link.
