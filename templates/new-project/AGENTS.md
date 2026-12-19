# {{REPO}} — AGENTS.md

Project rules for this repository.

## Agent canon

- Roles, six board columns and the failure journal: `C:\git\github-projects-workflow\agents\ROSTER.md`.
- This repository's journal: `docs/failures/INDEX.md` (`F-NNN`). Station classes: `W-NNN` in the canon's `docs/failures/STATION.md`.
- Before editing: `python C:\git\github-projects-workflow\scripts\failure_check.py --diff`.
- Work tracking: GitHub Issue + board item on Project #{{PROJECT}} before implementation. Canon lifecycle: `C:\git\github-projects-workflow\skills\github-projects-workflow\SKILL.md`; local adapter: `.devin/skills/github-projects-workflow/SKILL.md`.

## Environment

- Repos root: `C:\git`. Default branch: `{{BRANCH}}`.
- No `git add -A` / `git add .` — stage explicit files only.
- Never commit secrets, `.env`, credentials, databases or logs.

## Project notes

- Owner: `{{OWNER}}`.
- Add domain rules below this line.
