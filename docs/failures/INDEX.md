# Failure Journal

Project classes for this repository use `F-NNN`. Workstation classes are `W-NNN` in `docs/failures/STATION.md` and are not copied here.

## Index

| id | class | kind | count | last seen | issues |
|----|-------|------|-------|-----------|--------|
| F-001 | template frontmatter is not valid YAML | code | 1 | 2026-12-19 | #1 |
| F-002 | report keeps a stale open-phase list | process | 1 | 2026-12-19 | #1 |

## Entries

### F-001 template frontmatter is not valid YAML
- kind: code
- area: `templates/**`, `skills/**/SKILL.md`
- symptom: PyYAML raises `ScannerError: mapping values are not allowed here` on `templates/new-project/.devin/skills/github-projects-workflow/SKILL.md`; every bootstrapped project inherits the broken frontmatter.
- root_cause: an unquoted `description:` plain scalar contained `Canon: C:/...`; a colon followed by a space ends the plain scalar in YAML. Nothing parsed template frontmatter: `canon_lint` checks line counts and legacy names, pytest never loaded it.
- fix: folded `>-` block in the template; `tests/test_frontmatter.py` parses every skill/template frontmatter.
- prevention: `tests/test_frontmatter.py` fails on any non-mapping or unparsable frontmatter under `skills/` and `templates/`.
- prevention_state: landed(tests/test_frontmatter.py)
- issues: #1
- instances: 1 (last seen 2026-12-19)

### F-002 report keeps a stale open-phase list
- kind: process
- area: `docs/implementation/**`
- symptom: the report's "Checklist reconciliation" listed phases 4, 5, 9, 10 as still open while a later section of the same file and the Issue body marked them done.
- root_cause: the report was extended with new sections but the earlier list was not revisited before commit.
- fix: the list now names only phases 11 and 12 as open.
- prevention: before committing a report, grep every phase number mentioned in it and reconcile all lists in the same edit.
- prevention_state: proposed
- issues: #1
- instances: 1 (last seen 2026-12-19)
