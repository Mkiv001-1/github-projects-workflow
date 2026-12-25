# Санitized audit of the C:\git workspace — 2026-12-25

This public artifact records the process evidence for the cross-repository audit.
It intentionally omits private repository names, private file paths, resume/job-search
paths, and any file contents. Detailed findings were reported in the originating
interactive session only.

## Scope and method

- Root: `C:\git` on the workstation.
- Discovery: recursive `.git` marker scan to depth 4, excluding dependency/build/cache directories.
- Local state: `git status --porcelain`, current branch, last commit, upstream comparison.
- Remote state: non-interactive `git fetch --all --prune`, then ahead/behind calculation.
- GitHub state: `gh api repos/<owner>/<repo>` for each parsed GitHub origin, plus owner-level `gh repo list` coverage comparison.
- No working-tree files were modified by the audit. `fetch` updated only git remote references.
- Potential secret findings are filename signals only; suspected secret files were not opened.

## Sanitized quantitative results

| Metric | Count |
|---|---:|
| Git checkouts found under `C:\git` | 21 |
| Checkouts with a GitHub remote URL | 21 |
| GitHub remotes accessible through `gh api` | 21 |
| Checkouts with no git remote | 0 |
| Checkouts with staged or unstaged modifications | 1 |
| Checkouts with untracked files | 4 |
| Checkouts ahead of their upstream/origin branch | 4 |
| Checkouts behind their upstream/origin branch | 3 |
| Checkouts with at least one problem-level signal | 8 |
| Owned GitHub repositories visible to the audited account | 78 |
| Unique owned GitHub repositories with a local checkout | 18 |
| Owned GitHub repositories without a local checkout | 60 |
| Owned GitHub repositories with no default branch / apparently empty | 5 |
| Archived owned GitHub repositories | 1 |

## Problem classes found

1. **Hard divergence from external upstream** — one checkout has a small number of local canon commits but is hundreds of commits behind a fast-moving external upstream. It requires an explicit rebase/fork strategy, not a blind pull.
2. **Stale duplicate checkout** — one nested checkout of a private project is hundreds of commits behind the same GitHub repository while a newer sibling checkout exists. This creates a high risk of editing the wrong copy.
3. **Out-of-date active checkout** — one active private repository is dozens of commits behind its GitHub default branch.
4. **Unpushed work** — several checkouts have ahead-only branches, including one branch with ten unpushed commits and another worktree with two unpushed commits.
5. **Dirty worktree** — one repository has modified tracked files plus untracked content while also being ahead of origin.
6. **Temporary files inside repository roots** — at least two repositories contain untracked temporary/work directories or literal temp-like filenames in the repo root, contrary to workstation temp-file rules.
7. **Branch hoard** — one repository has dozens of local branches without upstream that are not merged into the current default branch; most appear to be one-commit parallel-agent leftovers.
8. **Sensitive-looking filenames** — tracked names matching secret-like patterns were found. Most are `.env.example` templates, but two filenames are literally secret-themed modules and should be manually reviewed without exposing contents. One stale checkout also has an untracked env-like file.
9. **Large tracked binary archives** — one repository contains two tracked zip archives over 25 MB.
10. **Tracking configuration gaps** — several repositories lack `.devin/ghp.json` while no explicit GitHub Projects exemption marker was found. One case is a linked worktree and may be intentionally covered by its parent repository.
11. **Non-repository directories** — multiple top-level directories under `C:\git` are not git repositories; some are empty, some contain backups or working documents, and one contains a substantive project template without version control.
12. **Inverse coverage gap** — many owned GitHub repositories have no local checkout. Most are old or dormant, but several are recent or process-relevant and should be consciously classified as archived, retired, or clone-needed.

## Recommended operator order

1. Decide fork/rebase strategy for the external-upstream divergence before editing that project.
2. Quarantine or clearly mark the stale duplicate checkout; do not use it for new work.
3. Pull/rebase the active behind-default checkout before implementation.
4. Push or intentionally checkpoint unpushed branches after owner review.
5. Move temporary files out of repository roots or ignore them deliberately; do not delete anything without owner confirmation.
6. Review the two secret-themed tracked modules and the untracked env-like file as a security hygiene task, without printing contents into logs or issues.
7. Classify the local-branch hoard: merge, archive, push, or delete only after explicit owner approval.
8. Normalize tracking configuration: either add `.devin/ghp.json` or write an explicit exemption marker.
9. Classify GitHub-only repositories into archive/retire/clone-needed buckets rather than treating all 60 as equally important.

## Verification notes

- `gh auth status` was valid with `repo`, `workflow`, `project`, `read:org`, and related scopes.
- Every local checkout's GitHub origin was accessible at audit time.
- No merge conflicts, detached HEAD states, or empty local repositories were detected among the 21 checkouts.
