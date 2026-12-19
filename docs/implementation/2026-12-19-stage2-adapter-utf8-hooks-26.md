# Stage 2 — адаптер, UTF-8 шаблоны, хуки, RSI scope (#26)

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/26
- **Plan:** `docs/plans/2026-12-19-prompt-canon-reconciliation.md` (#24, Stage 2)
- **Date:** 2026-12-19

## 1. UTF-8 без BOM вместо PS-переменных

`skills/github-projects-workflow/SKILL.md` (PowerShell section, pitfall table) и
`skills/create-task/SKILL.md`: here-string `$body = @'…'@ | Set-Content -Encoding utf8`
убран. Канонический путь — записать тело инструментом `write` в UTF-8 без BOM в
файл **вне репозитория** (`$env:TEMP\issue_body.txt`) и передать путь в
`ghp.py create/comment --body-file/--file`. Не-ASCII больше не проходит через
переменную PowerShell 5.1 (`W-002`), BOM не появляется.
Pitfall-строка теперь: `write` tool → UTF-8 no-BOM file outside the repo.

## 2. Единый проектный адаптер

`README.md`, `templates/project-local/README.md`,
`skills/github-projects-workflow/SKILL.md` (Repo identity):

- `.devin/ghp.json` (`{"owner","repo","project"}`) — обязательный
  машиночитаемый минимум трекаемого репо; `ghp.py` читает его сам;
- project-local `SKILL.md` хранит только политику (skeptic policy, пути
  артефактов, WIP, PR-ветки) и не дублирует lifecycle, Status-таблицу или роли;
- `references/ids.md` — необязательная справка для ручных GraphQL-вызовов, а не
  второй обязательный источник;
- `Phase 3: DOCUMENT` описывает PR-режим (`book_global`): артефакт пушится в
  feature-ветку, комментарий ссылается на blob URL ветки, после мержа URL
  перепроверяется на default branch; до мержа файл проверяется contents API с
  `?ref=<branch>` (`--ref` в `ghp.py doc` добавляет #27).

## 3. Двухуровневая схема PreToolUse

Подтверждено по станции: `%APPDATA%\devin\config.json` уже содержит глобальные
`f008_gate.py` (`^exec$`) и `ps1_gate.py` (`^(write|edit)$`).

- `templates/project-local/hooks.v1.json` теперь содержит только
  `rsi_safe_gate.py` по каноническому пути
  `C:/git/github-projects-workflow/scripts/` с matcher `^(write|edit|read)$`;
  в `_comment` зафиксировано, что глобальные гейты не вендорятся, а автономный
  клон без пути канона может держать копию в `.devin/scripts/`.
- `README.md` (PreToolUse gates) разделён на Station-global и Project-level;
  в Components добавлен `scripts/rsi_safe_gate.py`.

## 4. `prevention_state` в STATION.md

- `W-001`: `landed(scripts/f008_gate.py; wired globally in %APPDATA%/devin/config.json PreToolUse ^exec$)`
- `W-002`: `landed(scripts/ps1_gate.py; wired globally in %APPDATA%/devin/config.json PreToolUse ^(write|edit)$)`

Отдельного автотеста на сами гейты в `tests/` нет; место проверки — гейт-скрипт
и глобальная конфигурация хуков, поэтому они и указаны.

## 5. `autoresearch/scope.md`

Убран несуществующий в каноне путь `.devin/skills/**` (реальные навыки —
`skills/**`). Процессные файлы `skills/**`, `agents/**`, `AGENTS.md`,
`hooks.json` вынесены из whitelist: они меняются только отдельной tracked Issue
по правилу `Protected process files`. Product-контур заполнен реальными
каталогами канона (`scripts/**`, `tests/**`, `docs/**`).

## Проверка

```text
python -m pytest tests -q      # 83 passed
git diff --check              # чисто
python -m json.tool templates/project-local/hooks.v1.json   # ok
```
