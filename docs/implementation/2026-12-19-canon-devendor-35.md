# Canon side of de-vendoring #35

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/35
- **Date:** 2026-12-19
- **Board:** GitHub Project #7 (`Mkiv001-1/github-projects-workflow`)
- **Commit:** `584da29` `canon(#35): port vendored create tests, drop vendored-fallback policy`
- **Sibling:** `shared_trading_system#617` (там удалён vendored `ghp.py`)

## 1. Тесты `create`

`tests/test_ghp_create.py` перенесён из `shared_trading_system` и адаптирован
под текущие сигнатуры канона:

- `set_status(owner, repo, proj_num, proj_id, num, status)`;
- `find_item` с точечным lookup и `preset`;
- default-статус нового issue — `Todo`, а не `Backlog`;
- `on_board` заменён на `on_board_in(items, num)`.

17 тестов: полный create-путь, reuse по точному title (с `--status` и без),
item-add для существующего issue, выбор минимального номера, orphan-warning
при сбое `set_status`/`item-add`, отсутствие warning при сбое самого
`issue create`, разбор URL, `content=None`, guard `--limit 500`.

## 2. Политика

`agents/ROSTER.md:12`: «Vendored копия `ghp.py` — запасной запуск» заменено на
«Копий `ghp.py` в проектах нет: запускается только канонический
`C:\Git\github-projects-workflow\scripts\ghp.py`».

## 3. Проверка

```text
python -m pytest tests/test_ghp_create.py -q   # 17 passed
python -m pytest tests -q                      # 128 passed
```
