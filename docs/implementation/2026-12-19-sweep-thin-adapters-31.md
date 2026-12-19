# Sweep: thin canon adapters (#31)

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/31
- **Date:** 2026-12-19
- **Rule:** canon `agents/ROSTER.md:12` + `skills/github-projects-workflow/SKILL.md` (adapter = identity + policy only)

## Done (per-repo Issues closed)

| Репо | Issue | Что стало тонким |
|---|---|---|
| ara | ARA#30 | `github-projects-workflow` 108→38, `failure-journal` 86→18, `idea-capture` 73→15 |
| book_global | book_global#53 | `github-projects-workflow` 72→40 |
| crypto_trader_v4 | crypto_trader_v4#322 | 134→31, 79→17, 73→15, 61→13 |
| opencart3 | opencart3shop#371 | 138→37, 53→16, 70→15, 60→13 |
| shared_trading_system | shared_trading_system#616 | `failure-journal` 91→23, `pass-to-skeptic` 176→29; полные процедуры сохранены в `docs/agents/*-sts.md` |
| trading_tools | trading_tools#88 | `github-projects-workflow` 41→24 |
| vps_management | vps_management#99 | 85→29, 70→15, 58→13 (после сброса GraphQL-окна) |
| crypto_trader_v4 | crypto_trader_v4#323 | `remote-ops` 70→18 (канон вынесен параллельной сессией) |

Каждый репозиторий: своя Issue → коммит с явным списком файлов → закрытие с доказательством.
`book_global` коммитился локально (ahead + dirty); остальные запушены.

## W-005

Первый заход в `vps_management` упёрся в GraphQL-троттлинг: Issue #99 создан, карточка не легла на доску #8.
По `W-005` работа была остановлена и возобновлена после сброса окна; `ghp.py create` идемпотентен, повтор прошёл.

## Verification

```text
python scripts/canon_lint.py --root C:\git   # canon_lint: ok, 0 warnings (exit 0)
python -m pytest tests -q                    # 111 passed
```
