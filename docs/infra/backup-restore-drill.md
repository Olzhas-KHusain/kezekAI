# PostgreSQL Backup & Restore Drill

## Автоматический бэкап при деплое
Перед каждым rollout `scripts/deploy-k3s.sh` снимает бинарный дамп `pg_dump -Fc -U postgres -d kezekai` в `/var/backups/kezekai/<namespace>-<UTC>.dump`, проверяет его через `pg_restore -l` и записывает `.sha256`. При пустом или битом дампе выкладка останавливается.

## Восстановление (Restore Drill)
1. Остановить API: `kubectl -n kezekai-prod scale deployment/api --replicas=0`
2. Проверить хеш и восстановить: `sha256sum -c <file>.dump.sha256 && kubectl -n kezekai-prod exec -i deploy/postgres -- pg_restore --exit-on-error --single-transaction --clean --if-exists -U postgres -d kezekai < <file>.dump`
3. Вернуть реплики: `kubectl -n kezekai-prod scale deployment/api --replicas=2`

Миграция живой БД при разделении на `kezekai-prod` и `kezekai-dev` выполнена через `pg_dump -Fc` -> `pg_restore` с потабличной сверкой `users`, `bookings`, `businesses` (0 расхождений).
