---
name: github-projects-workflow
description: >-
  Canonical GitHub Projects lifecycle for all C:\Git repos. Use when creating,
  searching, updating, or closing tasks; transitioning board Status; documenting
  progress; or auditing project state. gh CLI is PRIMARY.
triggers:
  - user
  - model
allowed-tools:
  - read
  - edit
  - grep
  - glob
  - exec
  - todo_write
  - run_subagent
---

# GitHub Projects Workflow — canonical (C:\Git)

Единый lifecycle для всех репозиториев под `C:\Git`.
Роли и приоритет: `agents/ROSTER.md`. Журнал классов: `skills/failure-journal`.
Project-local override (IDs, repo, skeptic policy) — в
`.devin/skills/github-projects-workflow/` или `.devin/skills/github-project/`
конкретного репо. **Сначала читай project-local `ids` / identity, потом этот канон.**

## Lessons (обязательны)

1. **`gh` CLI = PRIMARY.** GitHub MCP часто падает — не строить на нём.
2. **Абсолютные blob-URL** в комментариях. Relative `docs/foo.md` = мёртвая ссылка.
3. **Push → verify → comment.** Комментарий со ссылкой до push = 404.
4. **Body checklist = статус; comments = история.** После фазы — обновить `- [ ]` в body.
5. **Issue сразу на board.** Это делает `ghp.py create`, отдельный `item-add` не нужен.
6. **Board Status — канонический WIP-сигнал.** Каждая фаза двигает Status.

## Status (семантика)

Колонки Status фиксированы для каждой доски, включая новую. Имена и порядок:

| # | Status | Когда |
|---|--------|--------|
| 1 | **Todo** | На доске, критерии ещё не собраны |
| 2 | **Ready** | Критерии ясны, можно брать |
| 3 | **In Progress** | Активная работа |
| 4 | **Blocked** | Ждём человека или внешний гейт |
| 5 | **In review** | Самопроверка или скептик |
| 6 | **Done** | Закрыто с доказательством |

Других колонок Status нет. Старые имена при миграции переименовываются: Backlog → Todo, Review → In review, `In progress` → `In Progress`. Локальный адаптер хранит option id этих шести имён, а не другие названия.

**Ready ≠ Done.** Ready = «можно начинать»; Done = «уже закончили» (+ обычно issue closed).

Не выдумывать колонки Design/Plan/Implement — фазы живут в body checklist.
Milestones группируют backlog, это не Status.

**WIP:** ≤2 issues в In Progress (prefer 1). P1/P2 не вытесняют блокирующие P0.

## Repo identity

1. `git remote -v` → `origin` → `owner/repo`
2. `.devin/ghp.json` (или `ghp.json` в корне) — **обязательный машиночитаемый минимум** трекаемого репо: `{"owner","repo","project"}`. `ghp.py` читает его сам.
3. Project-local `SKILL.md` хранит только политику проекта (skeptic policy, пути артефактов, WIP, PR-ветки). `references/ids.md` с `PROJECT_ID` и option IDs — необязательная справка для ручных GraphQL-вызовов, а не второй обязательный источник при работе через `ghp.py`.
4. Default branch обычно `main`

## Toolkit — `scripts/ghp.py` (предпочтительный путь)

Один Python CLI вместо ручных gh-заклинаний. Конфиг — `ghp.json` / `.devin/ghp.json`
в репо (`{"owner","repo","project"}`), флаги или `GHP_*` env. Status ставится
**по имени** (option IDs резолвятся живьём), гонка item-add→появление карточки ретраится,
эпики связываются tasklist'ом `## Sub-tasks`, `doc` гейтит push→verify→comment.

```bash
python <canon>/scripts/ghp.py board | create | status | start | check | link | doc | review | block | done | fields
```

Статус одной карточки — одна команда, один ответ, стоп:

```bash
python <canon>/scripts/ghp.py status <N>
```

Печатает одну строку `#N status: In Progress`. Если строка уже есть, не вызывать `gh api` ещё раз, не перебирать `fields=`, `fields[]=` и список полей через запятую, не писать цикл на Python вокруг того же вопроса. Повтор с другим написанием параметра — класс W-004.

Ручные `gh project item-list` ниже не используются, чтобы найти одну карточку: `ghp.py` читает её точечным GraphQL-запросом по номеру Issue. Полная доска читается один раз и только там, где нужен подсчёт WIP (переход в `In Progress`).

## Status precondition и migration

Полный lifecycle требует все шесть колонок выше. Если нужной нет, команда завершается с ошибкой. Не подменять Status комментарием, лейблом или заголовком.

Preflight перед использованием полного lifecycle на новой/непроверенной доске:

```bash
python scripts/ghp.py fields
```

Если колонок не хватает или имена старые, миграция — отдельная Issue:

```text
python scripts/migrate_board_status.py --dry-run
python scripts/migrate_board_status.py --apply
```

Скрипт шлёт полный список опций (так устроен `updateProjectV2Field`) в каноническом порядке, сохраняя id существующих колонок. Неизвестная лишняя колонка остаётся в конце, чтобы не обнулить карточки. После `--apply` сверить `ghp fields` и записать новые option id в адаптер проекта.

Legacy имена `Backlog` / `Review` на непромигрированной доске `ghp.py` ещё резолвит, но печатает предупреждение в stderr (`ghp: warning: board column 'Backlog' is legacy; canon requires 'Todo'`). Тихой подмены нет: канон требует шесть колонок, миграция — `scripts/migrate_board_status.py`.

`ghp rounds --escalate` may post escalation evidence even if board mutation fails; такой случай не считается успешным переводом в Blocked.

## PowerShell (Windows)

Не использовать `gh ... --jq '…|…'` — `|` ломается в PowerShell.
Статус и перевод колонки — `ghp.py` из каталога репозитория, не ручной разбор JSON:

```powershell
python C:\Git\github-projects-workflow\scripts\ghp.py status <NUM>
python C:\Git\github-projects-workflow\scripts\ghp.py start <NUM>
```

Issue body / comments: сначала записать UTF-8 файл **вне репозитория**
инструментом `write` (UTF-8 без BOM), потом передать путь в `ghp.py`. Не
прогонять не-ASCII через переменные PowerShell 5.1 (`W-002`) и не использовать
`Set-Content -Encoding utf8` — PS 5.1 пишет BOM:

```powershell
# 1. write tool -> $env:TEMP\issue_body.txt  (UTF-8, no BOM, outside the repo)
# 2. one command:
python C:\Git\github-projects-workflow\scripts\ghp.py create "Title" --body-file $env:TEMP\issue_body.txt --status Todo
# comments / verdicts:
python C:\Git\github-projects-workflow\scripts\ghp.py comment <NUM> --file $env:TEMP\verdict.md
Remove-Item $env:TEMP\issue_body.txt
```

## Phase 1: CREATE / IDENTIFY

Одна команда из корня репозитория. Она находит открытый Issue с тем же заголовком, кладёт карточку на доску и ставит колонку. Повторный `gh issue list` и `gh project item-add` после неё не запускать.

```powershell
python C:\Git\github-projects-workflow\scripts\ghp.py create "Title" --body-file $env:TEMP\issue_body.txt --status Todo
```

`--status Ready`, если критерии приёмки уже можно выполнять. Не In Progress, пока работа не началась. Priority и Size этой командой не ставятся и через `item-list` не ищутся.

**HARD GATE:** без Issue **и** board item — не начинать реализацию.

## `NEEDS DECISION` и protected process files

Если продолжение требует решения вне scope текущей карточки, агент останавливается вместо импровизации:

```text
NEEDS DECISION:
- blocking question
- options
- recommendation
- what work is frozen until decision
```

Mapping: Status → **Blocked** (если board precondition выполнен), decision request фиксируется в Issue body checklist/comment, работа в ambiguous direction не продолжается. Новый board status для этого не создаётся.

Canonical skills, hooks, gates, reviewer prompts и project role definitions не меняются как incidental edits внутри feature work. Их изменение — отдельная tracked task по policy владельца соответствующего репозитория.

### Issue body template

```markdown
## Task
<one sentence>

## Context
<why>

## Acceptance Criteria
- [ ] <criterion 1>
- [ ] <criterion 2>

## Artifacts
- Results: <link after completion>
```

(Проекты с обязательным skeptic добавляют `- [ ] Skeptic review passed`.)

## Phase 2: WORK

0. Status → **In Progress**. Если ждём оператора → **Blocked** и стоп.
1. Держать Issue URL в контексте.
2. Значимые вехи → comment (кратко).
3. После каждой lifecycle-фазы → **обновить body checklist** (`gh issue edit --body-file`).

## Phase 3: DOCUMENT

1. Записать `.md` (путь — по соглашению проекта: `docs/implementation/`, `docs/decisions/`, …).
2. **Commit + push** на remote default branch. PR-режим: в репозитории с обязательным PR (например, `book_global`) артефакт коммитится и пушится в feature-ветку до мержа; комментарий ссылается на blob URL этой ветки (`https://github.com/<owner>/<repo>/blob/<branch>/<path>`), после мержа URL перепроверяется на default branch. `ghp.py doc --ref <branch_or_sha>` проверяет файл именно в этой ветке (без `--ref` — default branch репозитория).
3. Одна команда проверяет файл на origin и пишет комментарий с абсолютным URL. Отдельный `gh api --jq` не вызывать.

```powershell
python C:\Git\github-projects-workflow\scripts\ghp.py doc <NUM> <path>
```

4. Обновить body checklist.

## Phase 4: REVIEW / SKEPTIC

0. Status → **In review**.
1. Skeptic: **обязателен**, если project-local policy так говорит, или задача — experiment/research.
   Иначе — self-review / human review по AGENTS.md проекта.
2. Вердикт → comment (+ `.md` если есть), checklist обновить.

### Evidence-bound review packet

Review verdict должен быть привязан к точному входу. Для committed code review используется:

```text
VALID FOR:
base_sha: <full sha>
head_sha: <full sha>
branch: <branch>
touched_files:
- <repo-relative-posix-path>
clean_check: git status --porcelain -- <touched_files> => EMPTY
```

Rules: reviewer covers exactly `git diff <base>...<head>`; `touched_files` sorted; paths repo-relative POSIX (`/`); отдельный `diff_sha256` не требуется для clean committed range; любой новый commit/rebase/working-tree edit touched path invalidates verdict. Verdict без `VALID FOR` incomplete.

Для uncommitted/text artifacts используется `scripts/review_fingerprint.py`:

```bash
python scripts/review_fingerprint.py --repo . \
  --file path/to/input.md \
  --optional path/to/conditional.md \
  --not-required path/to/not-needed.md
```

Helper emits deterministic `INPUT FINGERPRINTS` lines in these exact forms:

```text
sha256       <hex>  <repo-relative-posix-path>
ABSENT       <repo-relative-posix-path>
NOT_REQUIRED <repo-relative-posix-path>
PREVIOUS_REVIEW commit=<full-sha> sha256=<hex>
PREVIOUS_REVIEW_NONE
REFERENCES_NONE
GLOSSARY_NONE
```

Required missing files are errors. Conditional missing files use exact `ABSENT`/`NOT_REQUIRED` grammar; sentinels are machine-compared lines, not prose. Manifest output is UTF-8 with LF line endings; whitespace is significant because comparison is exact line comparison of helper-generated output. `--previous-review` accepts only a full lowercase 40/64-character hex commit SHA that is itself a commit object; mutable refs such as `HEAD` or branch names are rejected, and the target path at that commit must be a regular file blob. Не заменять helper «эквивалентной командой», если helper доступен.

## Phase 5: VERDICT / CLOSE

| Outcome | Status | Issue |
|---------|--------|-------|
| PASS | **Done** | close + evidence comment |
| NEEDS REWORK | **In Progress** | keep open |
| FAIL / split | **Todo** / **Ready** | reopen or new issue |
| Waiting | **Blocked** | comment with reason |

Перед close: body checklist полностью отмечен; Status=Done **и** issue closed вместе. Колонка ставится `ghp.py done`, не ручным `item-edit`.

## Common pitfalls

| Pitfall | Fix |
|---------|-----|
| MCP github failed | Use `gh` — primary |
| Relative path in comment | Absolute blob URL |
| Comment before push | Push + verify contents API, then comment |
| Comments only, body stale | Update body checklist each phase |
| Issue not on board | `ghp.py create` (повтор безопасен) |
| Status stuck on Backlog/Todo while working | Set In Progress at Phase 2 |
| Invented Status columns | Checklist + milestones instead |
| `git add -A` | Explicit file list |
| bash heredoc in PowerShell | `@'…'@` here-string (ASCII only) |
| Non-ASCII body through a PS variable / BOM in body file | `write` tool → UTF-8 no-BOM file outside the repo (`W-002`) |

## Exemption

- Trivial Q&A (1–3 sentences, no code/config changes) — без Issue.
- Repo-level opt-out: репозиторий, чей `AGENTS.md` (или другой rules-файл)
  объявляет освобождение от трекинга GitHub Projects — например строка
  «Без GitHub Projects» / "exempt from GitHub Projects tracking" — не
  требует Issue и board item; сама декларация и есть маркер.
