# scope.md — что агент МОЖЕТ править

Whitelist. Всё не listed — запрещено для правок циклом.
eval/, holdout/, journal-формат и этот файл правит только человек.

## product-контур

- `scripts/**`, `tests/**` — исправления и тесты по одной гипотезе за цикл
- `docs/**` — документация результата

## harness-контур

- `autoresearch/**` (кроме eval/holdout) — program, journal, промпты цикла

## Процессные файлы канона — не цикл

`skills/**`, `agents/**`, `AGENTS.md`, `hooks.json` меняются только отдельной
tracked Issue по правилу `Protected process files`
(`skills/github-projects-workflow/SKILL.md`). Цикл их не правит.
Путь `.devin/skills/**` здесь не существует: канон держит навыки в `skills/**`,
а проектный адаптер `.devin/` живёт в целевом репозитории.

## Запрещено всегда

- `autoresearch/eval/**`, `autoresearch/holdout/**`
- код проверки, таймеры, источник метрики
- секреты, `.env`, креды, git-конфиг
