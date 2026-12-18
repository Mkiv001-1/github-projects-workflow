# Board hygiene #29 — Project #7 и хвосты #22

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/29
- **Coordination epic:** #24 (Stage 5)
- **Date:** 2026-12-19
- **Board:** GitHub Project #7 (`Mkiv001-1/github-projects-workflow`)

## 1. Janitor

```text
python scripts/ghp.py janitor
janitor: 25 board items, 29 issues

Duplicate OPEN titles (1):
  [5, 6] bug ghp gh item list misses freshly added board items find item dies

janitor: 1 finding(s)
```

Единственная находка — дубли `#5`/`#6`; обработана в разделе 3.
`janitor --fix` не запускался: находка требует ручного решения о закрытии, а не механической правки.

## 2. Конфликт `#21` vs `#22` (WIP 2/2)

Решение владельца (2026-12-19, сессия с присутствием владельца): **закрыть `#21` как вытесненную `#22`**, поле `Role` удалить.

- Принятая модель — `agents/ROSTER.md` (4 роли: implementer, skeptic, planner, operator).
  `ROSTER.md:26`: поле Role на доске не задаёт промпт и не заводит второй список ролей.
- `#21` был выполнен частично: поле `Role` (8 опций) на доске существовало, но `ghp.py`
  так и не получил `role` / `handoff` / `--role`.
- `#21` закрыт с комментарием-доказательством; карточка переведена в `Done`.
- Поле `Role` (`PVTSSF_…huRfdI`) удалено с Project #7 мутацией `deleteProjectV2Field`.
  Проверка: `ghp.py fields` показывает только Status с шестью каноническими колонками.
- Остаток работы по ролям и вердикту Скептика — в `#25`.

## 3. Дупли и устаревшие карточки

| Issue | Действие | Доказательство |
|---|---|---|
| `#6` | закрыт как дубликат `#5` | идентичный заголовок/тело |
| `#5` | закрыт как исправленный | `find_item` retry — `scripts/ghp.py:112-130` (commit `7b9dd26`, #14); лимит — `ITEM_LIST_LIMIT = 1000` (#18) |
| `#9` | закрыт как вытесненный | `ITEM_LIST_LIMIT = 1000` + warning (`scripts/ghp.py:92-104`, #18 commit `c02aa4a`), pagination из #11 |

Все три карточки переведены в `Done` через `ghp.py done`.

## 4. Инвентаризация незапушенных коммитов `#22` (read-only)

Снято `git status -sb` + `git log @{u}..HEAD` + `git show --stat`. Ничего не пушилось.

| Репозиторий | Ahead | Коммиты | Working tree |
|---|---:|---|---|
| `aw2000rev` | 1 | `d83ccee` Follow the shared roster and keep a local failure journal. | clean |
| `book_global` | 1 | `9923c35` Follow the shared roster and keep a local failure journal. | **dirty (9 путей)** |
| `i-have-adhd` | 2 | `dfe0574` Follow the shared roster…; `f4175bf` RSI/autoresearch skeleton (2026-11-12) | clean |
| `job search` | 1 | `eae4dfa` Follow the shared roster and keep a local failure journal. | **dirty (5 путей)** |
| `pdf_manager` | 1 | `05e065b` Follow the shared roster and keep a local failure journal. | clean |
| `shared_trading_system` | 1 | `4b468a9` Канон ролей и колонок — github-projects-workflow, не локальная копия. | clean |

Заметки для Stage 6 (`#30`):

- `book_global` и `job search` грязные: перед любым пушем — ревизия незакоммиченных правок пользователя.
- `i-have-adhd` смотрит в публичный upstream: локальный штамп `dfe0574` нельзя пушить в upstream;
  `f4175bf` — старый RSI-скелет (2026-11-12), его судьбу решать отдельно.
- Остальные четыре репо чистые и можно пушить после подтверждения владельцем в рамках `#30`.

## 5. Карточка `#22`

- Чеклист тела обновлён по фактическому состоянию: все 4 критерия выполнены
  (шесть колонок на доске, `agents/ROSTER.md` с 4 ролями, `skills/failure-journal` +
  `scripts/failure_check.py`, шаблон тонкого адаптера в `templates/project-local/`).
- Хвост миграции (незапушенные коммиты) передан в Stage 6 / `#30` по таблице выше.
- Карточка закрыта по итогам самопроверки (политика репо не требует Скептика для этой задачи).

## 6. Замечание по классам сбоев

В этой сессии один раз упал `gh issue list --jq '.[] | select(...)'` в PowerShell
(pipe в jq-выражении). Это известный класс `W-001` (nested shell quoting);
обход — `ghp.py` или явные `gh issue view <N>` без jq-пайпа.

## Проверка

```text
python scripts/ghp.py board      # #21/#22/#29 без конфликта WIP
python scripts/ghp.py fields    # Status: 6 канонических колонок, Role отсутствует
python -m pytest tests -q
git diff --check
```
