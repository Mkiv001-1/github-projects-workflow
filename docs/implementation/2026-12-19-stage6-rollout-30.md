# Stage 6 — раскат по `C:\git` (#30)

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/30
- **Plan:** `docs/plans/2026-12-19-prompt-canon-reconciliation.md` (#24, Stage 6)
- **Date:** 2026-12-19

## Rate limit (`W-005`)

Перед работой: graphql 4663 / core 4996. После всех пакетов и закрытия карточек:
graphql 3055 / core 4992. Батчи не превышали лимит, частичных миграций нет.

## Пакет 6.1 + 6.3 — AGENTS.md, режимы трекинга, INDEX

Каждая правка в трекаемом репозитории проведена через его собственную Issue,
закрытую с доказательством:

| Репо | Issue | Итог |
|---|---|---|
| ara | Mkiv001-1/ARA#29 | `D:\Git` → `C:\git`, штамп ROSTER, адаптер на 6 колонок; pushed `master` |
| opencart3 | Mkiv001-1/opencart3shop#370 | штамп ROSTER, адаптер/`ids.md` на 6 колонок; pushed `origin/main` |
| book_global | Mkiv001-1/book_global#52 | `Backlog` → `Todo`; локальный коммит |
| crypto_trader_v4 | Mkiv001-1/crypto_trader_v4#321 | 6 колонок, `Status Review` → `In review`; pushed |
| pdf_manager | Mkiv001-1/pdf_manager#24 | 6 колонок с живыми ID; локальный коммит |
| job search | Mkiv001-1/job-search#15 | доска #17 уже каноническая (dry-run: `already canonical`); AGENTS.md обновлён; локальный коммит |

`docs/failures/INDEX.md` создан (валидный пустой журнал) в 6 git-репо:
`home-ops`, `remote-browser-novnc`, `vpn-access`, `book_stratosphere`,
`forecast`, `postal tracking`.

`--diff` → `--all`: `misc/AGENTS.md` (не-git) и
`book_global_bentov_style/AGENTS.md` (фактически git worktree; `--all` выбран по
плану).

Режимы трекинга зафиксированы: `home-ops` (внешний трекер `vps_management`),
`i-have-adhd` («Без GitHub Projects» для локального клона; upstream не пушится),
`book_stratosphere`, `forecast`, `postal tracking` (тонкий AGENTS.md,
«Без GitHub Projects»), `remote-browser-novnc`, `vpn-access` (штамп ROSTER +
журнал, без своей доски).

## Пакет 6.4 — адаптеры

В `ara`, `book_global`, `crypto_trader_v4`, `opencart3`, `pdf_manager` убраны
legacy-имена `Backlog`/`Review`; таблицы Status сверены с живыми досками
(`ghp.py fields`). Остающееся предупреждение у `shared_trading_system`
(`pass-to-skeptic` упоминает `Backlog`) — warning, не error; отдельная
карточка при следующем заходе.

Доска `job search` #17 мигрировать не потребовалось: `migrate_board_status.py --dry-run`
показал канонический набор колонок.

Попутно найден и исправлен баг канона: `ghp.json` хранит `owner` + короткий
`repo`, а `ghp.py` передавал его в `gh --repo` без owner. `qualify_repo()`
(commit `0c29c8b`) склеивает `OWNER/REPO`; тест добавлен.

## Push tail (owner-approved, 2026-12-19)

По решению владельца запушены ahead-коммиты из чистых репо:

| Репо | Коммиты | Результат |
|---|---|---|
| `aw2000rev` | `d83ccee` | pushed `main` `f2027a4..d83ccee` |
| `pdf_manager` | `05e065b`, `293f85e` | pushed `main` `235c397..293f85e` |
| `shared_trading_system` | `4b468a9` | rebased на `69747305`, pushed как `cb5c1d7b` |

`book_global` и `job search` не пушились: грязное дерево (в `book_global` два файла с line-ending churn и untracked `references/`; в `job search` правки hook-quoting, `.gitignore`, tracker, `prompts/`, tailored resume). `i-have-adhd` не пушился: публичный upstream.

## Локальные коммиты без push

Репозитории с ahead-хвостами/грязным деревом или политикой «без разрешения не пушить»:

- `book_global` `a643957` (ahead 1 + dirty 9)
- `pdf_manager` `293f85e` (ahead 1)
- `job search` `e723728` (ahead 1 + dirty 5; политика репо)
- `i-have-adhd` `9c25d1d` и предыдущий `dfe0574` (публичный upstream — не пушить)
- `book_global_bentov_style` (feature-ветка `book_global`)

Чужие грязные файлы не трогались (в т.ч. untracked `ru/09_real_life.md` в
`book_stratosphere`).

## Проверка

```text
python scripts/canon_lint.py --root C:\git   # canon_lint: ok, 0 errors (exit 0)
python -m pytest tests -q                    # 92 passed
```

Оставшиеся warning'и `canon_lint` — длинные локальные копии канонических скиллов
(«keep a thin adapter»); это не ошибки, их замена на тонкие ссылки — следующий
заход по каждому репо.
