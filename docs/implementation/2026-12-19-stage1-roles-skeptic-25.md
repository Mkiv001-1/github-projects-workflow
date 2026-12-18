# Stage 1 — роли, контракт вердикта Скептика, видимость ростера (#25)

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/25
- **Plan:** `docs/plans/2026-12-19-prompt-canon-reconciliation.md` (#24, Stage 1)
- **Date:** 2026-12-19

## 1. Публикация вердикта без MCP

`agents/skeptic.md`: `mcp__github__add_issue_comment` заменён на файл UTF-8 вне
репозитория + `python C:\Git\github-projects-workflow\scripts\ghp.py comment <N> --file <F>`.
`gh` CLI / `ghp.py` — primary, GitHub MCP не используется.

Проверка: `grep mcp__github__add_issue_comment agents/` → нет совпадений.

## 2. Шаблоны вердикта

В `agents/skeptic.md` шаблоны `PASS` / `NEEDS REWORK` / `FAIL` теперь обязаны
содержать:

- блок `VALID FOR:` (base/head sha, branch, touched_files, clean_check) для
  закоммиченного кода или точный вывод `INPUT FINGERPRINTS` от
  `scripts/review_fingerprint.py` для текстовых/незакоммиченных артефактов;
- таблицу `| finding_id | status | severity | summary |` с закрытым enum
  `new | resolved | unresolved | regressed`; ID — `r<round>-F<serial>`;
- привязку каждой находки к существующему классу `F-NNN` / `W-NNN` либо пометку
  `new class required` (новый класс журналируется до следующего раунда).

## 3. Единый контракт переходов `In review` / `Done`

Зафиксирован в `agents/ROSTER.md` и продублирован без расхождений в
`agents/implementer.md`, `agents/skeptic.md`, `agents/planner.md`,
`skills/pass-to-skeptic/SKILL.md`:

1. Вызывающая сессия (Исполнитель для кода, Планировщик для плана) ставит
   **In review** до запуска Скептика; при самопроверке Исполнитель проверяет
   сам в этой колонке.
2. Скептик работает в **In review**, публикует вердикт, колонки не двигает,
   код/план не правит.
3. Колонку после вердикта ставит вызывающая сессия: PASS → Done
   (`ghp.py done N`), NEEDS REWORK → In Progress, FAIL → Todo/Ready или новая
   Issue.

Было: `ROSTER.md:38` разрешал Скептику самому ставить In review, а
`implementer.md:7` не упоминал In review вовсе.

## 4. Контракт первой строки

`Роль: <имя>.` добавлен в корневой `AGENTS.md` и в `hooks.json`
(`UserPromptSubmit`).

`hooks.json` остаётся ASCII-only: кириллица в hook-команде проходит через pipe и
в PowerShell 5.1 превращается в `????` (`W-002`). Поэтому контракт вложен в
JSON-контекст как `\u`-escape: shell печатает ASCII, harness декодирует JSON в
`Роль: <имя>.`. Проверено скриптом: `command_ascii_only: True`,
`role_contract_ok: True`. Заодно старый em dash в контексте заменён на `-`.

## 5. Мост с исследовательским `skeptic-review`

`skills/pass-to-skeptic/SKILL.md`: доменный вердикт
(`«есть» / «пограничный» / «пусто» / «опровергнуто» / «недействителен»`)
публикуется только после канонического заголовка
`## Skeptic Review rN — PASS | NEEDS REWORK | FAIL`, иначе `ghp.py rounds`
(`HEAD_RE`) не видит раунд. Пограничный результат = NEEDS REWORK,
недействительный эксперимент = FAIL.

## Проверка

```text
python -m pytest tests -q          # 83 passed
git diff --check                  # чисто
grep mcp__github__add_issue_comment agents/   # нет совпадений
python verify_hook.py             # command_ascii_only: True, role_contract_ok: True
```
