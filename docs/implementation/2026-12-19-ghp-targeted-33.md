# Targeted card lookup #33

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/33
- **Date:** 2026-12-19
- **Board:** GitHub Project #7 (`Mkiv001-1/github-projects-workflow`)
- **Commit:** `d0e3958` `infra(#33): targeted card lookup instead of full board read`

## 1. Проблема

`find_item()` читал всю доску через `item-list` (до 1000 элементов) ради одной
карточки. Цена GraphQL растёт с числом запрошенных записей: полное чтение доски
стоит примерно одно очко за строку, то есть сотни очков на каждую операцию
`status` / `start` / `review` / `block` / `done`.

## 2. Изменения в `scripts/ghp.py`

- Новый `item_by_issue(owner, repo, proj_num, issue_num)`: GraphQL
  `repository.issue.projectItems(first:50)` с `id`, `project.number` и
  `fieldValues` (Status). Проект выбирается по номеру — одна Issue может
  висеть на нескольких досках. Возвращает `{id, status, content:{number}}`
  или `None`.
- `find_item()`: если передан `preset` (доска уже прочитана в этой команде) —
  поиск по нему без сети; иначе точечный запрос `item_by_issue` с retry
  (гонка `item-add` -> появление карточки). Второй элемент результата теперь
  `None`, когда доска не читалась.
- `set_status()` и `show_status()` получают `repo`; все вызовы обновлены
  (`create`, `done`, `rounds --escalate`, `status`, `start`, `review`, `block`).
- `warn_wip` читает полную доску только при переходе в `In Progress`
  (единственный путь, которому нужен подсчёт WIP). `done`/`review`/`block`/
  чтение статуса больше не делают `item-list` вовсе.
- `item_by_issue` включает `rateLimit { cost remaining resetAt }` для
  диагностики под `GHP_DEBUG=1`.

## 3. Измерения

```text
GHP_DEBUG=1 python scripts/ghp.py status 33
#33 status: In Progress
ghp: graphql cost=1 remaining=3922 resetAt=2026-12-19T09:51:39Z
```

Один точечный запрос стоит 1 очко. Полное чтение доски стоит порядка числа
строк доски, поэтому на большой доске экономия достигает двух порядков.

## 4. Тесты

- Новый `tests/test_ghp_item_lookup.py` (10 тестов): разбор ответа и выбор
  проекта, отсутствие Issue/проекта, `preset` без сетевого вызова, fallback на
  точечный запрос, retry, `show_status` и `set_status Done` без чтения доски,
  `set_status In Progress` с одним чтением доски для WIP.
- Полный набор: `111 passed in 51.56s`.

## 5. Проверка

```text
python -m pytest tests -q                      # 111 passed
GHP_DEBUG=1 python scripts/ghp.py status 33    # cost=1
python scripts/ghp.py status 33 "In Progress"  # путь мутации
```

## 6. Замечания

- Тело Issue создано через `--body-file`: это обходит класс W-002
  (cp1252/mojibake при передаче не-ASCII через переменную PowerShell).
- `start` по-прежнему считает WIP и поэтому делает одно полное чтение доски;
  это осознанное сохранение поведения.
