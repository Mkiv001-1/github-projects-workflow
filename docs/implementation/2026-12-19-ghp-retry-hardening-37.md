# Retry hardening #37

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/37
- **Date:** 2026-12-19
- **Board:** GitHub Project #7 (`Mkiv001-1/github-projects-workflow`)
- **Commit:** `3f1bd8c` `infra(#37): retry jitter, transient 5xx/network, primary reset wait`

## 1. Что изменилось в `gh()` (`scripts/ghp.py`)

- `_jitter()` (`random.uniform(0, 1)`) добавляется к backoff: параллельные сессии
  не повторяют в одну секунду. Отдельная функция — тесты фиксируют 0.
- Классификация transient расширена: secondary/abuse limits + DNS
  (`could not resolve host`), `connection reset/timed out`, TLS/IO timeout,
  `HTTP 502/503/504`, `bad gateway`, `service unavailable`, `gateway timeout`.
- Primary rate limit: если REST `rate_limit` показывает reset не дальше 60 с,
  команда ждёт `int(left) + 2` секунд и повторяет; иначе прежний `die` с
  временем сброса. При уже наступившем reset пауза минимум 2 с.
- `check=False`-вызовы тоже ретраят transient-ошибки и только потом возвращают
  последний результат — `cmd_doc` больше не принимает лимит за «файл не найден».
- `rate_limit_resources()` / `rate_limit_reset(res)` / `rate_limit_hint(res)`:
  один REST-запрос на диагностику, без повторного `rate_limit`.

## 2. Тесты

`tests/test_ghp_retry.py` (12 тестов): autouse-фикстура `no_jitter`, повтор
502 и network-ошибки, jitter в паузе (5.5 c), primary limit с близким reset
(ждёт 12 c и повторяет), primary limit с далёким reset (die без повтора),
прежние кейсы secondary/Retry-After/404/exhaustion.

Полный набор: `133 passed in 52.45s`.
