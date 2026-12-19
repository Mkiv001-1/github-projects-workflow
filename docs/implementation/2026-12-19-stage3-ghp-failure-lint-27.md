# Stage 3 — ghp.py, failure_check.py, canon_lint.py (#27)

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/27
- **Plan:** `docs/plans/2026-12-19-prompt-canon-reconciliation.md` (#24, Stage 3)
- **Date:** 2026-12-19

## 1. `scripts/ghp.py` — legacy Status

Резолвинг по имени больше не подменяет колонки молча. Добавлены
`LEGACY_STATUS = {"backlog": "Todo", "review": "In review"}`,
`legacy_status()` и `warn_legacy_status()`:

- `set_status` после резолва печатает в stderr
  `ghp: warning: board column 'Backlog' is legacy; canon requires 'Todo' (run scripts/migrate_board_status.py --dry-run)`;
- `show_status` предупреждает так же, если карточка стоит в legacy-колонке;
- алиасы (`todo ↔ backlog`, `in review ↔ review`) продолжают работать для
  чужих/непромигрированных досок, но больше не тихо.

Поведение зафиксировано в `skills/github-projects-workflow/SKILL.md` рядом с
разделом миграции.

## 2. `scripts/ghp.py doc --ref`

`cmd_doc(..., ref=None)`:

- без `--ref` ветка берётся из API: `repos/<repo>` → `.default_branch`
  (захардкоженного `origin/main` больше нет);
- проверка файла: `gh api --method GET repos/<repo>/contents/<path> -f ref=<ref> -q .html_url`.
  Явный `--method GET` обязателен: с `-f` gh иначе переключается на POST и
  получает 404 (проверено на живом API: `main` → blob URL, несуществующая
  ветка → 404 и понятная ошибка `not found on origin at '<ref>'`);
- `html_url` из contents API уже указывает на blob выбранной ветки.

Parser: `ghp.py doc NUM PATH [--text S] [--ref REF]`; docstring обновлён.
PR-режим в `SKILL.md` (Phase 3) теперь ссылается на рабочий `--ref`.

## 3. `scripts/failure_check.py --diff` вне git

Добавлен `is_git_worktree(root)` (`git rev-parse --is-inside-work-tree`).
При `--diff` вне git worktree:

```text
failure_check: <root> is not inside a git worktree: use --all or pass FILE... instead of --diff
exit 2
```

Проверено вручную в `%TEMP%\opencode`: exit code 2 и подсказка.

## 4. `scripts/canon_lint.py`

- **INDEX check:** git-репозиторий с `AGENTS.md` без
  `docs/failures/INDEX.md` → error.
- **Non-git `--diff`:** `AGENTS.md` вызывает `failure_check.py --diff` в папке
  без `.git` → error с подсказкой `--all` / `FILE...`.
- **Legacy Status в адаптерах:** строки `| Backlog |` / `| Review |` и
  `Status ... Backlog/Review` в `.devin/skills/**/SKILL.md` → warning.
- **DUP_SKILLS:** статический список четырёх имён заменён на
  `shared_skills(CANON_SKILLS)` — реальные каталоги `skills/*` канона. Копия
  любого канонического скилла длиннее `DUP_LINE_LIMIT = 40` строк →
  warning `keep a thin adapter` (раньше проверка была мёртвой: трёх из четырёх
  имён в каноне не существует).

Текущий прогон `canon_lint.py --root C:\git` показывает ожидаемый
до-Stage-6 бэклог: 10 errors (missing roster stamp / stale D:\Git /
missing INDEX / non-git --diff) и warnings о длинных копиях скиллов и
legacy-колонках у `ara`, `crypto_trader_v4`, `pdf_manager`,
`shared_trading_system` и др. Эти пункты закрывает `#30`.

## 5. Тесты

`python -m pytest tests -q` → **91 passed** (было 83; +8 тестов):

- `test_ghp_status.py` — предупреждение для `backlog` / `review`, молчание для
  канонических имён;
- `test_failure_check.py` — `--diff` вне git даёт exit 2 с `INDEX.md` на месте,
  `is_git_worktree` True/False;
- `test_canon_lint.py` — `legacy_status_names`, `shared_skills`.

`git diff --check` чистый.
