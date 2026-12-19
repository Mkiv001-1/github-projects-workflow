# Stage 4 — дистрибуция: плагин 0.4.0, общие скиллы, мосты, конфиги станции (#28)

- **Issue:** https://github.com/Mkiv001-1/github-projects-workflow/issues/28
- **Plan:** `docs/plans/2026-12-19-prompt-canon-reconciliation.md` (#24, Stage 4)
- **Date:** 2026-12-19

## 1. Общие процедуры вынесены в канон

| Процедура | Канон | Обобщено из |
|---|---|---|
| `subagent-handoff` | `skills/subagent-handoff/SKILL.md` | 3 копии (crypto_trader_v4, opencart3, vps_management) |
| `idea-capture` | `skills/idea-capture/SKILL.md` | 3 копии (ara, crypto_trader_v4, opencart3/vps_management) |
| `task-scope-control` | `rules/task-scope-control.md` | 3 копии rules в crypto_trader_v4, opencart3, vps_management |

Из текстов убраны проектные привязки (ARA hypothesis registry, доска #6,
проектные пути), сохранена вся процедура. В каждом файле есть раздел
«Project adapter»: проект держит тонкую настройку и ссылку на канон, а не
полную копию.

## 2. Плагин 0.4.0 и кэш Devin

- `.devin-plugin/plugin.json` и `README.md` → `0.4.0` (со сводкой изменений).
- Активное хранилище плагинов станции — `%APPDATA%\devin\cli\plugins_cache`
  (sha-каталоги; `resolved.json` указывал на `541c3319…`):
  - новый снапшот `cache\github.com_Mkiv001-1_github-projects-workflow-401e284d\<HEAD>` собран из
    `git archive HEAD` (62 файла);
  - `resolved.json` и `discovered.json` переуказаны на новый sha; бэкапы
    `*.bak-28`;
  - сверка: `agents/ROSTER.md`, `skills/failure-journal/SKILL.md`,
    `skills/github-projects-workflow/SKILL.md`, `scripts/ghp.py`,
    `skills/idea-capture`, `skills/subagent-handoff`,
    `rules/task-scope-control.md` присутствуют; `plugin.json` = `0.4.0`;
    хэши совпадают с каноном (отличие `ROSTER.md` только в CRLF/LF).
- Легаси-хранилище `%APPDATA%\devin\cli\plugins\cache\...\0.3.0` не тронуто:
  оно привязано к старому git sha и не является активным источником.

## 3. Мосты `~/.agents/skills`

Созданы junction-ссылки (не копии) на 5 канонических скиллов:
`github-projects-workflow`, `create-task`, `document-progress`,
`pass-to-skeptic`, `failure-journal`. Проверка: `SKILL.md` читается через
каждую ссылку; OpenCode подхватил их в этой же сессии. `~/.claude/skills`
не трогался (критерий говорит только про `~/.agents/skills`).

## 4. Операторский гейт для пользовательских конфигов

Подготовлены и показаны владельцу точные diff'ы:

1. `%APPDATA%\devin\AGENTS.md`:
   - shell больше не объявлен одним: PowerShell в OpenCode, Git Bash в Devin CLI;
   - правило WSL Python venv сужено на репозитории, которые действительно
     объявляют WSL venv (`AGENTS.md`/`scripts/ops/wsl_*.sh`), вместо всех проектов.
2. `~/.agents/skills/skeptic-review/SKILL.md`:
   - при публикации в GitHub Issue комментарий обязательно начинается с
     `## Skeptic Review rN — PASS | NEEDS REWORK | FAIL` (иначе `ghp.py rounds`
     не видит раунд), доменный вердикт идёт следом.

Владелец явно подтвердил оба патча; они применены, оригиналы сохранены:
`%TEMP%\opencode\AGENTS.md.bak-28` и
`%TEMP%\opencode\skeptic-review-SKILL.md.bak-28`.

## Проверка

```text
python -m pytest tests -q                                  # 91 passed
Test-Path ~\.agents\skills\<5 skills>\SKILL.md             # True для всех
plugin.json version                                       # 0.4.0
```
