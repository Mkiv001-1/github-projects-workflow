---
name: create-task
description: Create a GitHub Issue for the current task, add it to the project board, set Ready or Todo
triggers:
  - user
  - model
allowed-tools:
  - read
  - exec
---

# Create GitHub Issue (+ board)

`gh` CLI only (MCP optional fallback).

## Steps

1. Запускать из корня репозитория. `ghp.py` читает `ghp.json` сам, id полей вручную не резолвить.
2. Записать тело во временный файл. Дальше одна команда `ghp.py create`: она ищет открытый Issue с тем же заголовком, создаёт карточку и ставит колонку. Отдельные `gh issue list`, `gh issue create` и `gh project item-add` после неё не запускать.

```powershell
$body = @'
## Task
<one-sentence>

## Context
<why>

## Acceptance Criteria
- [ ] <criterion 1>
- [ ] <criterion 2>

## Artifacts
- Results: <will be linked after completion>
'@
$body | Set-Content -NoNewline -Encoding utf8 $env:TEMP\issue_body.txt
python C:\Git\github-projects-workflow\scripts\ghp.py create "Title" --body-file $env:TEMP\issue_body.txt --status Todo
Remove-Item $env:TEMP\issue_body.txt
```

3. `--status Ready`, если критерии приёмки уже можно выполнять. Priority и Size через `item-list` не искать.
4. Вернуть номер Issue и URL из вывода команды. In Progress не ставить, пока работа не началась.
