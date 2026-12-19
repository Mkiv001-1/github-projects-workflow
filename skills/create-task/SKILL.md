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

1. Запускать из корня репозитория. `ghp.py` сам читает `.devin/ghp.json` (или `ghp.json` в корне), id полей вручную не резолвить.
2. Записать тело во временный файл **вне репозитория** инструментом `write` в UTF-8 без BOM (не через переменную PowerShell 5.1 — `W-002`). Дальше одна команда `ghp.py create`: она ищет открытый Issue с тем же заголовком, создаёт карточку и ставит колонку. Отдельные `gh issue list`, `gh issue create` и `gh project item-add` после неё не запускать.

```powershell
# 1. write tool -> $env:TEMP\issue_body.txt  (UTF-8, no BOM, outside the repo)
#    ## Task / ## Context / ## Acceptance Criteria / ## Artifacts
# 2. one command:
python C:\Git\github-projects-workflow\scripts\ghp.py create "Title" --body-file $env:TEMP\issue_body.txt --status Todo
Remove-Item $env:TEMP\issue_body.txt
```

3. `--status Ready`, если критерии приёмки уже можно выполнять. Priority и Size через `item-list` не искать.
4. Вернуть номер Issue и URL из вывода команды. In Progress не ставить, пока работа не началась.
