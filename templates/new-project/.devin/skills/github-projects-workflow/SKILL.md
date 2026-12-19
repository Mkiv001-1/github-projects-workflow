---
name: github-projects-workflow
description: >-
  Project-local GitHub Projects adapter for {{REPO}}.
  Canon: C:/git/github-projects-workflow
---

# {{REPO}} — GitHub Projects

**Canon:** `C:\git\github-projects-workflow\skills\github-projects-workflow\SKILL.md`
Read the canon first; below is identity + policy only.

## Identity

- Owner/repo: `{{OWNER}}/{{REPO}}`
- Project: #{{PROJECT}} — https://github.com/users/{{OWNER}}/projects/{{PROJECT}}
- Default branch: `{{BRANCH}}`

## Policy

- Skeptic: decide per project (always | experiments-only | never) and write it here.
- Results path: `docs/`
- WIP limit: 2 (prefer 1)

## Toolkit

`python C:\git\github-projects-workflow\scripts\ghp.py <cmd>` — config in `.devin/ghp.json`.
