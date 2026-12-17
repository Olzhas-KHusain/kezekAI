# Runbooks — KezekAI (k3s / Hetzner CX23)

## 1. Всплеск 5xx или деградация p95 > 500ms
- Проверить состояние подов и реплик: `kubectl -n kezekai-prod get pods,hpa`
- Проверить логи API по `X-Trace-Id` в Grafana (`obs.kezekai.kz`) → Loki.
- Если сбой после свежего релиза: выполнить откат `kubectl -n kezekai-prod rollout undo deployment/api`.

## 2. Падение PostgreSQL / ошибки подключения
- Статус пода и PVC: `kubectl -n kezekai-prod get deploy/postgres pvc`
- Логи: `kubectl -n kezekai-prod logs deploy/postgres --tail=100`
- Проверить, применён ли профиль AppArmor: `sudo aa-status | grep kezekai-postgres`

## 3. Ошибки 429 (срабатывание rate-limit)
- Проверить в логах Traefik client IP (не прячется ли весь трафик за одним IP прокси).
- Текущий лимит `api-limit`: ~20 rps/IP (burst 40), для `/login` — 6 req/min.

## 4. Закончилось место на диске ноды
- Проверить использование диска: `df -h`
- Удалить старые дампы (старше 14 дней) в `/var/backups/kezekai/` и неиспользуемые образы: `sudo k3s crictl rmi --prune`

## 5. Истечение / сбой TLS-сертификата
- Проверить статус: `kubectl -n kezekai-prod get certificate,challenge,order`
- Проверить логи `cert-manager` и доступность портов 80/443 для HTTP-01.
