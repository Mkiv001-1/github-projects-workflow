# Prompt & Canon Reconciliation Plan — `C:\git`

- **Coordination epic:** https://github.com/Mkiv001-1/github-projects-workflow/issues/24
- **Date:** 2026-12-19
- **Board:** GitHub Project #7 (`Mkiv001-1/github-projects-workflow`)
- **Sub-tasks:** #25, #26, #27, #28, #29, #30

## Goal

Устранить противоречия, устаревшие инструкции и слепые зоны между четырьмя слоями промпт-инфраструктуры рабочей станции:

1. **Каноном** (`C:\git\github-projects-workflow`: `agents/`, `skills/`, `rules/`, `templates/`, `scripts/`, `autoresearch/`);
2. **Установленными глобальными артефактами станции** (`%APPDATA%\devin\AGENTS.md`, `%APPDATA%\devin\config.json`, `%APPDATA%\devin\cli\plugins\cache\...`, `C:\Users\ivano\.agents\skills\`);
3. **Доской самого канона** (Project #7: конфликт активных `#21` и `#22`, дубли `#5`/`#6`, устаревшая `#9`, незапушенные коммиты `#22` в соседних репо);
4. **Проектными `AGENTS.md`, `.devin/` и `docs/failures/INDEX.md`** во всех репозиториях и рабочих папках под `C:\git`.

## Scope & Ownership Matrix

| Поверхность | Владелец | Версионируется в Git | Правило изменения |
|---|---|---:|---|
| Канонические роли, скиллы, шаблоны и скрипты (`agents/`, `skills/`, `templates/`, `scripts/`) | `C:\git\github-projects-workflow` | да | отдельные карточки #25, #26, #27 |
| Доска канона Project #7 и инвентаризация хвостов `#22` | `Mkiv001-1/github-projects-workflow` | нет (GitHub state) | карточка #29 |
| Версия плагина `.devin-plugin/plugin.json` и вынесенные общие скиллы | `C:\git\github-projects-workflow` | да | карточка #28 (после #25–#27) |
| Пользовательские конфиги станции (`%APPDATA%\devin\AGENTS.md`, `~/.agents/skills/*`) | оператор станции | нет | только через явное подтверждение оператора по готовому diff в #28 (`NEEDS DECISION` / operator gate) |
| Проектные `AGENTS.md`, `.devin/`, `docs/failures/INDEX.md` и колонки проектных досок | каждый репозиторий `C:\git` | да | карточка-координатор #30 + собственная карточка/политика целевого репо, батчами с контролем `gh api rate_limit` (`W-005`) |

## Out of Scope (что НЕ входит в план)

- Изменение доменного кода, бизнес-логики, текстов глав книг, резюме или торговых стратегий ни в одном из проектов `C:\git`.
- Слепой `git push` или `git checkout` в репозиториях с незакоммиченными пользовательскими правками (`book_global`, `book_stratosphere`, `crypto_trader_v4`, `job search`, `trading_tools`) или с локальными коммитами `[ahead 1..2]` (`aw2000rev`, `book_global`, `i-have-adhd`, `job search`, `pdf_manager`, `shared_trading_system`) без предварительной ревизии в #29.
- Тихое редактирование `%APPDATA%\devin\AGENTS.md` или `%APPDATA%\devin\config.json` без явного согласия оператора.
- Заведение второго списка ролей в поле `Role` доски (согласно `agents/ROSTER.md:26`, промпт роли задаётся только файлом в `agents/`).

---

## Stage 1 — Роли, контракт вердикта Скептика и видимость ростера (#25, `Ready`)

**Границы:** только промпт-файлы канона `agents/ROSTER.md`, `agents/implementer.md`, `agents/skeptic.md`, `agents/planner.md`, `skills/pass-to-skeptic/SKILL.md`, `AGENTS.md`, `hooks.json`.

### Что исправляется
1. **`agents/skeptic.md:60`:** вызов `mcp__github__add_issue_comment` заменяется на `python C:\Git\github-projects-workflow\scripts\ghp.py comment <N> --file <UTF8_FILE>` (в соответствии с правилом `gh CLI is PRIMARY`).
2. **Шаблоны вердикта в `agents/skeptic.md:66-106`:** встраиваются обязательный блок `VALID FOR:` (для закоммиченного кода) / `INPUT FINGERPRINTS:` (для текстовых и незакоммиченных артефактов через `scripts/review_fingerprint.py`), таблица `| finding_id | status | severity | summary |` со статусами `new | resolved | unresolved | regressed` и обязательная ссылка каждого замечания `NEEDS REWORK` на `F-NNN` / `W-NNN` (либо требование завести новый класс).
3. **Переходы колонок (`In review`, `Done`):** устраняется тройное расхождение между `agents/ROSTER.md:35,38`, `agents/implementer.md:7,18`, `agents/skeptic.md:10,76` и `skills/pass-to-skeptic/SKILL.md:31,70`. Единый контракт:
   - вызывающая сессия (Исполнитель / Планировщик) переводит карточку в `In review` **до** запуска Скептика (или самопроверки);
   - Скептик работает в `In review`, публикует вердикт и не правит код/план;
   - перевод в `Done` (+ закрытие через `ghp.py done`) или возврат в `In Progress` / `Todo` выполняется строго по вердикту (`PASS` / `NEEDS REWORK` / `FAIL`).
4. **Контракт первой строки `Роль: <имя>.` (`agents/ROSTER.md:3`):** добавляется в корневой `AGENTS.md` и `hooks.json` (`UserPromptSubmit`), чтобы сессии не пропускали его, не открыв `ROSTER.md`.
5. **Мост с исследовательским `skeptic-review`:** в `skills/pass-to-skeptic/SKILL.md:61` фиксируется, что при использовании доменных вердиктов (`«есть» / «пограничный» / «пусто» / «опровергнуто» / «недействителен»`) комментарий в Issue обязан начинаться с канонического заголовка `## Skeptic Review rN — PASS | NEEDS REWORK | FAIL`, иначе `scripts/ghp.py rounds` (`HEAD_RE`) его не учтёт.

### Проверка Stage 1
```powershell
python -m pytest tests -q
git diff --check
```
Плюс grep-проверка отсутствия `mcp__github__add_issue_comment` в `agents/`.

---

## Stage 2 — Спецификация адаптера, UTF-8 без BOM, хуки, `STATION.md` и `autoresearch/scope.md` (#26, `Ready`)

**Границы:** `README.md`, `skills/github-projects-workflow/SKILL.md`, `skills/create-task/SKILL.md`, `templates/project-local/README.md`, `templates/project-local/hooks.v1.json`, `docs/failures/STATION.md`, `autoresearch/scope.md`.

### Что исправляется
1. **Шаблоны записи Issue body / comment без `W-002` и без BOM:** в `skills/github-projects-workflow/SKILL.md:120-126` и `skills/create-task/SKILL.md:22-38` конструкция `$body = @'...'@ | Set-Content -Encoding utf8` (дающая BOM в PS 5.1 и прогоняющая не-ASCII через переменную PS) заменяется на запись UTF-8 без BOM напрямую во временный файл вне репозитория (через инструмент `write` или `[System.IO.File]::WriteAllText(..., [System.Text.UTF8Encoding]::new($false))`).
2. **Единый стандарт проектного адаптера:** в `README.md`, `templates/project-local/README.md` и `skills/github-projects-workflow/SKILL.md` устраняется конфликт между `.devin/ghp.json` и `references/ids.md`:
   - `.devin/ghp.json` (`{"owner", "repo", "project"}`) — обязательный машиночитаемый минимум для трекаемого репозитория;
   - `.devin/skills/github-projects-workflow/SKILL.md` хранит только политику проекта (skeptic policy, пути артефактов, WIP, PR-ветки); `references/ids.md` — опциональная справка для ручных GraphQL-вызовов, а не второй обязательный источник при работе через `ghp.py`;
   - в `Phase 3: DOCUMENT` явно описывается работа в PR-репозиториях (`book_global`), где артефакт пушится в feature-ветку до мержа в `main`.
3. **Двухуровневая схема PreToolUse-хуков:** `templates/project-local/hooks.v1.json` и `README.md:135-144` обновляются под реальную конфигурацию станции: `f008_gate.py` и `ps1_gate.py` подключены один раз глобально в `%APPDATA%\devin\config.json` (с примечанием для автономных машин), а проектный `.devin/hooks.v1.json` ссылается на канонический `C:/git/github-projects-workflow/scripts/rsi_safe_gate.py` без копирования скрипта в каждый репозиторий.
4. **Статус гейтов в `docs/failures/STATION.md`:** у `W-001` и `W-002` поле `prevention_state` обновляется с `proposed` на `landed(...)` с указанием `scripts/f008_gate.py`, `scripts/ps1_gate.py` и `tests/test_hooks.py`.
5. **Защита процессных файлов в `autoresearch/scope.md`:** из шаблона самого репозитория канона убирается несогласованный путь `.devin/skills/**` и блокируется бесконтрольная правка `skills/**`, `agents/**`, `AGENTS.md` вне явно заведённой карточки.

### Проверка Stage 2
```powershell
python -m pytest tests -q
git diff --check
```

---

## Stage 3 — Скрипты канона: `ghp.py`, `failure_check.py`, `canon_lint.py` (#27, `Ready`)

**Границы:** `scripts/ghp.py`, `scripts/failure_check.py`, `scripts/canon_lint.py` и `tests/`.

### Что исправляется
1. **`scripts/ghp.py` — разрешение колонок Status:** `STATUS_ALIASES` / `resolve_status` (`:50-57,146-161`) перестаёт молча скрывать непромигрированные колонки `Backlog` / `Review` (печатает явное предупреждение в `stderr` о нарушении 6-колоночного канона и необходимости `migrate_board_status.py`, либо падает в `--strict` режиме — в точном соответствии с `SKILL.md:50,88`).
2. **`scripts/ghp.py doc` — поддержка веток и SHA:** в `cmd_doc` (`:363-370`) добавляется `--ref <branch_or_sha>` (без `--ref` используется default branch репозитория из API, docstring исправляется с захардкоженного `origin/main`). Это закрывает конфликт с PR-workflow в `book_global` и `master`-ветками в `ara` / `vps_management`.
3. **`scripts/failure_check.py` — защита от ложно-зелёного `--diff` вне Git:** перед `git diff` проверяется `git rev-parse --is-inside-work-tree`; в не-git каталогах (`misc`, `book_global_bentov_style`) `--diff` завершается с кодом `2` и подсказкой использовать `--all` или явный список файлов.
4. **`scripts/canon_lint.py` — полнота проверок:**
   - проверяет наличие `docs/failures/INDEX.md` в репозиториях под `C:\git`;
   - ловит вызов `failure_check.py --diff` в `AGENTS.md` каталогов без `.git`;
   - предупреждает об устаревших именах `Backlog` / `Review` в проектных `.devin/skills/*/SKILL.md`;
   - синхронизирует `DUP_SKILLS` с реально существующими в каноне скиллами.

### Проверка Stage 3
```powershell
python -m pytest tests -q
python scripts/ghp.py --help
python scripts/failure_check.py --all
git diff --check
```

---

## Stage 4 — Общие скиллы, релиз плагина `0.4.0` и видимость между агентскими средами (#28, `Todo` — после Stages 1–3)

**Границы:** `C:\git\github-projects-workflow` (`.devin-plugin/plugin.json`, `skills/`, `rules/`) + подготовка операторского патча для станционных файлов.

### Что делается
1. **Вынос общих скиллов в канон:** `subagent-handoff`, `idea-capture` и `task-scope-control` (сейчас продублированные по 54–83 строки в `ara`, `crypto_trader_v4`, `opencart3`, `vps_management`) оформляются каноническими файлами в `github-projects-workflow`, чтобы проекты держали только тонкие ссылки.
2. **Обновление плагина Devin до `0.4.0`:** поднимается версия в `.devin-plugin/plugin.json` и `README.md`, обновляется кэш установленного плагина Devin (`%APPDATA%\devin\cli\plugins\cache\...`), проверяется побайтовое совпадение `agents/ROSTER.md`, `agents/*.md`, `skills/*/SKILL.md` и `scripts/*.py`.
3. **Мост для OpenCode / Claude Code / Cursor:** в `C:\Users\ivano\.agents\skills\` добавляются тонкие указатели (или junction-ссылки) на 5 канонических скиллов `github-projects-workflow`, чтобы они появлялись в `<available_skills>` вне Devin без форка текста.
4. **Патч пользовательских конфигов (через подтверждение оператора):** готовится точный diff для:
   - `%APPDATA%\devin\AGENTS.md` (разведение дефолтного shell по средам Devin vs OpenCode; сужение правила про WSL Python venv только на репозитории с WSL-venv вместо всех проектов `C:\git`);
   - `C:\Users\ivano\.agents\skills\skeptic-review\SKILL.md` (добавление канонической шапки `## Skeptic Review rN — PASS | NEEDS REWORK | FAIL` при публикации в GitHub Issue).

### Проверка Stage 4
```powershell
python -m pytest tests -q
python -X utf8 -c "import json; d=json.load(open('.devin-plugin/plugin.json')); assert d['version']=='0.4.0'"
```

---

## Stage 5 — Гигиена доски канона Project #7 и ревизия незапушенных коммитов `#22` (#29, `Ready`)

**Границы:** GitHub Project #7 (`Mkiv001-1/github-projects-workflow`) и read-only ревизия `git log @{u}..HEAD` по репозиториям `C:\git`.

### Что делается
1. **Запуск `python scripts/ghp.py janitor`** на доске Project #7 и публикация отчёта.
2. **Разрешение конфликта `#21` vs `#22` (WIP 2/2):** согласование с владельцем закрытия `#21` (`Status + Role` из 8 ролей) как вытесненной принятым в `#22` ростером из 4 ролей (`agents/ROSTER.md:26`), освобождение WIP-слота на доске #7.
3. **Очистка дублей и устаревших карточек на доске #7:** сверка дублей `#5` и `#6` (`find_item` retry уже реализован в `scripts/ghp.py:112-130`) и `#9` (`ITEM_LIST_LIMIT = 1000` закрыт в `#11` и `#18`), закрытие подтверждённых карточек с доказательством.
4. **Инвентаризация локальных коммитов `[ahead 1..2]` от миграции `#22`:** read-only проверка `git show --stat` в `aw2000rev`, `book_global`, `i-have-adhd`, `job search`, `pdf_manager`, `shared_trading_system` перед запуском Stage 6 (особенно в `i-have-adhd`, чтобы локальный штамп не ушёл в публичный upstream).

### Проверка Stage 5
```powershell
python scripts/ghp.py board
python scripts/ghp.py janitor
```

---

## Stage 6 — Выравнивание репозиториев и папок `C:\git` (#30, `Todo` — после Stages 1–3 и 5)

**Границы:** репозитории и рабочие папки под `C:\git`, батчами не более 3–4 досок за сессию с проверкой `gh api rate_limit` перед каждым батчем (`W-005`). В каждом трекаемом репо изменения вносятся через его собственную карточку/политику и явный список файлов (`git add <files>`), не трогая незакоммиченные продуктовые файлы.

### Пакеты работ
1. **Пакет 6.1 — Исправление ошибок `canon_lint.py` в `AGENTS.md` (5 репо):**
   - `ara/AGENTS.md`: замена `D:\Git\github-projects-workflow` и `D:\Git\AGENTS.md` на `C:\git\...`, добавление блока `## Agent canon` со ссылкой на `agents/ROSTER.md`.
   - `opencart3/AGENTS.md`, `remote-browser-novnc/AGENTS.md`, `vpn-access/AGENTS.md`: добавление блока `## Agent canon` (`agents/ROSTER.md` + `failure_check.py`), создание `.devin/ghp.json` там, где есть своя доска.
   - `home-ops/AGENTS.md`: явное оформление внешнего трекинга в `Mkiv001-1/vps_management` (маркер освобождения собственной доски + при необходимости `.devin/ghp.json` на Project #8).
2. **Пакет 6.2 — Журналы сбоев `docs/failures/INDEX.md` и не-git папки (8 папок):**
   - создание валидного пустого `docs/failures/INDEX.md` в 6 git-репо: `book_stratosphere`, `forecast`, `home-ops`, `postal tracking`, `remote-browser-novnc`, `vpn-access`;
   - замена `failure_check.py --diff` на `failure_check.py --all` в `misc/AGENTS.md` и `book_global_bentov_style/AGENTS.md` (каталоги без `.git`).
3. **Пакет 6.3 — Вывод репозиториев из «серой зоны» (4 репо):**
   - `i-have-adhd`: снятие конфликта локального штампа с правилом `AI Agora` публичного upstream `ayghri/i-have-adhd` (маркер `Без GitHub Projects` либо вынос локальных заметок из отслеживаемой upstream-ветки);
   - `book_stratosphere`, `forecast`, `postal tracking`: добавление минимального `AGENTS.md` с явным выбором — либо своя доска + `.devin/ghp.json`, либо `Без GitHub Projects`.
4. **Пакет 6.4 — Доски, адаптеры и дедупликация хуков:**
   - `job search`: миграция доски Project #17 с 3 колонок (`Todo, In Progress, Done`) на 6 канонических через `migrate_board_status.py` (после показа оператору before/after) и обновление `job search/AGENTS.md:32`;
   - `ara`, `book_global`, `crypto_trader_v4`, `opencart3`, `pdf_manager`: удаление устаревших имён `Backlog` / `Review` из `.devin/skills/github-projects-workflow/SKILL.md`;
   - перевод `.devin/hooks.v1.json` на канонический путь `C:/git/github-projects-workflow/scripts/rsi_safe_gate.py` и сокращение дублированных скиллов (`wsl-shell`, `subagent-handoff`, `idea-capture`) до тонких ссылок на канон; уборка двойного запуска `f008_gate` в `shared_trading_system`.

### Финальная проверка Stage 6
```powershell
python C:\git\github-projects-workflow\scripts\canon_lint.py --root C:\git
```
Ожидаемый результат: `canon_lint: ok`, exit code `0`, 0 предупреждений о невынесенных скиллах, и рабочий `failure_check.py` в каждом активном репозитории.

---

## Порядок выполнения

```text
Stage 1 (#25, промпты ролей и Скептика)  ─┐
Stage 2 (#26, адаптер, UTF-8, хуки, RSI) ─┼─► Stage 4 (#28, плагин 0.4.0 + общие скиллы + конфиги станции)
Stage 3 (#27, ghp.py, failure_check, lint)┘          │
Stage 5 (#29, гигиена доски #7 и хвостов #22) ───────┴─► Stage 6 (#30, поэтапный раскат по C:\git)
```

Stages 1, 2, 3 и 5 независимы по файлам и стоят в `Ready` — любую из них можно брать следующей сессией Исполнителя после освобождения WIP-слота на доске #7 (Stage 5 / `#29`).
