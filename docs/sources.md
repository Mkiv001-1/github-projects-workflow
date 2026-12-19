# Sources and provenance

What this canon was assembled from, and what it deliberately does not contain.
Keep this file free of host addresses, usernames, keys and project-specific
domain material.

## Assembled from

- **Workflow lifecycle** — this workstation's own practice, plus an evaluation
  of Prorab (MIT; license text in `licenses/prorab-MIT.txt`). Adopted only the
  evidence-binding, decision-gate and round-cap mechanics; see
  `docs/prorab-adoption-plan.md`.
- **Failure journal** (`F-NNN` / `W-NNN`) — gathered from the project journals
  on this workstation and consolidated into `docs/failures/STATION.md`.
- **WSL bridge and runners** (`scripts/ops/wsl_*`) — written for the
  Windows + Git Bash + WSL path rules of this workstation; companion personal
  skills: `wsl-shell`, `windows-wsl-paths`, `ps1-encoding`.
- **Remote ops skill** — generalized from fleet management notes of an ops
  repository. Hosts, users and keys were replaced with placeholders.
- **New-project skeleton** (`templates/new-project/`, `scripts/bootstrap.ps1`) —
  thin-adapter conventions from this canon.

## Not included (by design)

- Host addresses, usernames, SSH keys, tokens or credentials.
- Project-specific domain skills and prompts; those stay in their own
  repositories.
- Workstation operator configuration (`%APPDATA%` user files); it is owned by
  the operator and never edited as a side effect of a repository task.
