---
name: remote-ops
description: >-
  Two-leg SSH operations model for fleet work: a control node runs repo
  scripts and full deploy actions, worker hosts get read-only inspection.
  Use before any ssh/scp/ansible run, when a remote command needs quoting,
  or when deciding whether an action needs operator approval.
triggers:
  - user
  - model
allowed-tools:
  - read
  - exec
  - grep
  - glob
---

# Remote ops (two-leg model)

Одна сессия работает с двумя видами удалённых машин. Путать их ноги нельзя.

| Leg | Кто | Что можно |
|---|---|---|
| **Control node** | ansible/fleet хост из инвентаря | скрипты репозитория, деплой, конфиг, рестарты — по обычному workflow |
| **Worker host** | прод-сервер, VM, домашняя машина | только read-only осмотр, если задача не про deploy именно этого хоста |

## Где живут факты

- Инвентарь машин (`<INVENTORY>` — например `machines.yaml` в ops-репозитории): адреса, пользователи, роли, статус мониторинга. Это источник истины, а не догадка.
- SSH-алиасы и ключи — в `~/.ssh/config` на станции. Ключи, пароли и токены в репозиторий не попадают никогда.
- В промптах и скиллах хосты пишутся плейсхолдерами: `<HOST>`, `<USER>`, `<PATH>`.

## До первого вызова

1. Прочитать строку инвентаря для нужного хоста (или `ssh <alias> 'ls'` один раз).
2. Понять, на какой ноге хост: control node или worker.
3. Решить, обратимо ли действие. Destructive (удаление, firewall, остановка сервиса, `compose down`) требует явного подтверждения оператора.

## Read-only worker SSH

Разрешено без отдельного согласования: `ls`, `cat` (не секреты), `systemctl status`, `journalctl -n`, `df`, `free`, `ss`, `tailnet`-статус, чтение логов.

Запрещено без подтверждения: рестарт/остановка сервисов, запись файлов, `rm`, firewall, смена конфигурации, установка пакетов.

## Квотинг (класс W-001)

`ssh host 'bash -lc "..."'` с вложенными кавычками ломается почти всегда. Правило:

- payload пишется файлом (локально или во временный каталог вне репозитория), затем `scp file host:/tmp/x.sh` и `ssh host 'bash /tmp/x.sh'`;
- или `ssh host 'cat > /tmp/x.sh' < file` через stdin;
- после первой ошибки квотинга не изобретать второй one-liner — сразу файл.

`ssh` с `BatchMode=yes` для одноразовой проверки доступа; при `Permission denied (publickey)` один раз проверить ключ/алиас, не перебирать имена пользователей и ключей.

## Ansible / tailnet

- Tailscale: машина вне тайнета — дефект; сетевые проблемы решаются до ansible.
- Ansible запускается из ожидаемого каталога с его inventory (`ansible-playbook -i ... playbook.yml`), переменные не угадываются.
- Вывод ansible сохраняется в файл как доказательство, а не пересказывается по памяти.

## Evidence

Удалённый вывод сохраняется файлом (`Out-File -Encoding utf8`, `tee`) и цитируется в Issue абсолютной ссылкой или фрагментом. Пересказ без вывода не считается доказательством.

## Частые ошибки

| Симптом | Причина | Действие |
|---|---|---|
| `Permission denied (publickey)` | нет ключа/алиаса | одна проверка `ssh -o BatchMode=yes`, затем эскалация |
| `Host key verification failed` | новый хост | сверить fingerprint у оператора, не `-o StrictHostKeyChecking=no` вслепую |
| Команда «сработала», но ничего не изменилось | кавычки съел внешний shell | payload файлом |
| Работаешь на worker как на control node | перепутаны ноги | остановиться, destructive — только через подтверждение |
