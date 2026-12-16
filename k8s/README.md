# KezekAI на Hetzner k3s

Изменения отслеживаются в [Issue #25](https://github.com/Olzhas-KHusain/kezekAI/issues/25). `k8s/prod` и `k8s/dev` разворачивают независимые PostgreSQL, PVC и Secret `runtime`. TLS выдаёт действующий ClusterIssuer cert-manager через HTTP-01. Traefik перенаправляет HTTP для публичных хостов, сохраняя приоритет HTTP-01 solver. Панель Grafana для `obs.kezekai.kz` и порядок её включения описаны в [инструкции наблюдаемости](observability/README.md).

| Хост | Маршрутизация HTTPS |
|---|---|
| `kezekai.kz` | React, `/api/*` → prod FastAPI |
| `api.kezekai.kz` | `/api/*` и `/health` → prod FastAPI |
| `dev.kezekai.kz` | React, `/api/*` → dev FastAPI |
| `obs.kezekai.kz` | Grafana после применения стека наблюдаемости |

Оба фронтенда используют относительный `/api/v1`, поэтому API-запросы и cookie остаются на origin сайта. CSP разрешает скрипты и CSS с этого origin и атрибуты стилей для существующего React UI. Лимиты API действуют на IP, который видит Traefik. POST на login и регистрацию дополнительно ограничен шестью запросами в минуту с burst 6. Если балансировщик скрывает IP, клиенты будут делить лимит. Перед переключением проверьте client IP по access log Traefik. На единственной ноде HPA масштабирует процессы, а PDB защищает от добровольного выселения одного из реплик, но PDB PostgreSQL с одним подом блокирует штатный drain. При максимуме HPA суммарные requests приложений двух окружений составляют 700m CPU и 1024 Mi памяти без учёта системных компонентов и кратковременного surge.

## Выкладка через GitHub Actions

Настройка секретов, доступа и rollback описана в [infra/README.md](../infra/README.md#github-actions). Теги в Kustomize предназначены для ручного bootstrap. Выкладка через CI сама рендерит overlay (`kubectl kustomize k8s/<env>`), подставляет digest текущей сборки, применяет манифесты и только потом патчит образы, поэтому изменения в `k8s/` доезжают до кластера без ручного `kubectl apply -k`. При ручном применении сохраняйте текущие GHCR digest и pull policy, иначе `kubectl apply -k` вернёт старые ссылки на локальные образы.

Перед патчем Deployment скрипт `scripts/deploy-k3s.sh` снимает `pg_dump -Fc` с PostgreSQL целевого namespace и проверяет дамп через `pg_restore -l`. Файл лежит на сервере в `/var/backups/kezekai/<namespace>-<UTC>.dump`, рядом `.sha256`; каталог можно переопределить переменной `BACKUP_DIR`. Если дамп пустой или не читается, выкладка останавливается до изменения API. Храните дампы не меньше 14 дней и удаляйте старые вручную, следя за свободным местом на ноде.

## Доступ владельца к серверу

`sshd` на ноде работает с `PermitRootLogin prohibit-password`: пароля для `root` не существует, вход только по ключу. Ключ деплоя из GitHub Actions (`prod`: `SSH_USER`, `SSH_PRIVATE_KEY`) на машине владельца не хранится, поэтому для локального входа нужен отдельный ключ владельца в `/root/.ssh/authorized_keys`.

Проверка входа:

```bash
ssh -i ~/.ssh/id_ed25519 root@5.222.95.115 'whoami; hostname'
```

Если ключа нет, добавьте его через консоль Rescue в панели Hetzner либо одноразовым dispatch-workflow, который передаёт на ноду только публичный ключ и удаляется из `main` после подтверждения входа. Приватный ключ не передаётся и не коммитится.

Логин Grafana — `admin`, пароль лежит в Secret `grafana-admin`:

```bash
kubectl -n observability get secret grafana-admin -o jsonpath='{.data.admin-password}' | base64 -d; echo
kubectl -n observability exec deploy/grafana -- grafana cli admin reset-admin-password 'новый-сильный-пароль'
```

## Подготовка на сервере

Выполняйте из корня клона ветки `feat/infra-tls-k8s-hardening` в Bash с настроенным `kubectl` и доступом к кластеру. Оставьте 80 и 443 открытыми, проверьте также AAAA, если используется IPv6.

```bash
kubectl get nodes -o wide
kubectl -n kube-system get deploy traefik metrics-server
kubectl -n kube-system get pods -l app.kubernetes.io/name=traefik -o wide
kubectl get ingressclass traefik
kubectl explain middleware.spec.compress.encodings --api-version=traefik.io/v1alpha1
kubectl get --raw /apis/metrics.k8s.io/v1beta1/nodes >/dev/null
kubectl -n kezekai get deploy,ingress,pvc,certificate
kubectl -n kezekai get deploy api web -o 'custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[0].image'
sudo apparmor_parser -K -r k8s/kezekai-postgres.apparmor
sudo k3s ctr images ls -q | awk '/kezekai\/(api|web):/'
```

Сверьте prod-теги в `k8s/prod/kustomization.yaml` с последней командой `kubectl get deploy api web`. Оставьте образы и схему БД соответствующими действующему выпуску. Если точные образы отсутствуют на ноде, импортируйте их перед переносом. Не запускайте новую версию API с Alembic на старой БД до отдельной проверки и согласования baseline.

Необязательный Secret `integrations` подключается к API и worker через `envFrom` и не блокирует запуск API, пока его нет. Создайте его после получения ключей и утверждения шаблона:

```bash
kubectl -n kezekai-prod create secret generic integrations \
  --from-literal=WHATSAPP_ACCESS_TOKEN=... \
  --from-literal=WHATSAPP_PHONE_ID=... \
  --from-literal=WHATSAPP_PHONE_NUMBER=... \
  --from-literal=WHATSAPP_APP_SECRET=... \
  --from-literal=WHATSAPP_VERIFY_TOKEN=... \
  --from-literal=WHATSAPP_API_VERSION=v23.0 \
  --from-literal=WHATSAPP_TEMPLATE=... \
  --from-literal=WHATSAPP_LANGUAGE=ru \
  --from-literal=PAYMENTS_ENCRYPTION_KEY=... \
  --from-literal=PUBLIC_API_URL=https://kezekai.kz/api/v1 \
  --from-literal=TWOGIS_API_KEY=...
# Telegram — основной канал уведомлений: число реплик задано в overlays
# (prod — 1, dev — 0), вручную масштабировать не нужно, см. ниже.
# WhatsApp — только после утверждения шаблона Meta:
kubectl -n kezekai-prod scale deployment/whatsapp-worker --replicas=1
kubectl -n kezekai-prod rollout status deployment/whatsapp-worker --timeout=120s
```

Worker не стартует без полного набора WhatsApp-настроек. Масштабируйте его только после проверки webhook и утверждённого шаблона Meta.

`telegram-worker` в prod держит одну реплику из `k8s/prod`, в dev — ноль из `k8s/dev`. Оба окружения используют один токен бота, а Telegram разрешает только один `getUpdates` на токен: второй процесс получает `409 Conflict`, поэтому поллинг оставлен проду. Для dev понадобится отдельный бот и отдельное значение `TELEGRAM_BOT_TOKEN` в Secret `integrations`; после этого реплику в `k8s/dev` можно поднять до одной.

Вместо ручного `kubectl` можно запустить `Actions → Integrations secret`: workflow возьмёт непустые значения из Environment secrets (`prod` или `dev`), передаст их на ноду отдельным файлом `0600` и применит Secret `integrations`. Флаг `restart_api` перезапускает API, `start_telegram_worker` поднимает telegram-worker, `start_whatsapp_worker` поднимает whatsapp-worker. Следующий деплой вернёт число реплик к значению из overlay. Workflow проверен на prod 16.12.2026 (Telegram, 2GIS, Resend): Secret применён, API перезапущен. При пустом наборе он завершается ошибкой до подключения к серверу.

Диагностика без SSH-ключа и без Grafana: `Actions → Cluster report`. Workflow выполняет read-only команды на ноде (`kubectl get`, `kubectl top`, `promtool query`) и сохраняет отчёт артефактом: поды, CPU, память, доля throttling для `kezekai-dev`, наличие Secret `integrations` по имени. Значения секретов не читаются.

Dev требует собственных образов с тегом `:dev` из текущего checkout. На машине со сборочным Docker, если Docker отсутствует на сервере:

```bash
docker build --platform linux/amd64 -t kezekai/api:dev backend
docker build --platform linux/amd64 --build-arg VITE_API_BASE_URL=/api/v1 -t kezekai/web:dev frontend
docker save -o /tmp/kezekai-dev.tar kezekai/api:dev kezekai/web:dev
scp /tmp/kezekai-dev.tar root@5.222.95.115:/tmp/
```

На сервере:

```bash
sudo k3s ctr images import --platform linux/amd64 /tmp/kezekai-dev.tar
kubectl apply -f k8s/prod/namespace.yaml -f k8s/dev/namespace.yaml
kubectl apply -f k8s/edge/issuer.yaml
kubectl wait --for=condition=Ready clusterissuer/kezekai-letsencrypt --timeout=120s
kubectl apply --dry-run=server -k k8s/prod
kubectl apply --dry-run=server -k k8s/dev
kubectl apply --dry-run=server -k k8s/edge/prod
kubectl apply --dry-run=server -k k8s/edge/dev
kubectl apply -f k8s/edge/prod/certificate.yaml -f k8s/edge/dev/certificate.yaml
kubectl -n kezekai-prod wait --for=condition=Ready certificate/public-tls --timeout=600s
kubectl -n kezekai-dev wait --for=condition=Ready certificate/public-tls --timeout=600s
sh k8s/bootstrap.sh dev
kubectl apply -k k8s/dev
kubectl -n kezekai-dev rollout status deploy/api --timeout=300s
kubectl -n kezekai-dev rollout status deploy/web --timeout=180s
kubectl apply -k k8s/edge/dev
```

Для чистой установки prod можно выполнить `sh k8s/bootstrap.sh prod`, затем применить оба prod overlay. При живой базе используйте перенос ниже.

## Перенос живой БД и переключение prod

Выберите окно обслуживания. Выполните блок в отдельной сессии Bash. Новая база должна быть пустой, для повторного запуска после успешного восстановления нужен отдельный план. Старый namespace и PVC сохраняются. Если в старом namespace есть дополнительные процессы записи, остановите их до дампа. Секрет передаётся между namespace через stdin, в файл попадает только дамп. Храните дамп защищённо в соответствии с правилами работы с данными.

```bash
set -euo pipefail
umask 077
migration_dir=$(mktemp -d)
# Сохраните ingress для возврата маршрута до возобновления записей.
kubectl -n kezekai get ingress kezekai redirect -o json |
  jq 'del(.metadata) | .items |= map(del(.status, .metadata.uid,
      .metadata.resourceVersion, .metadata.generation, .metadata.creationTimestamp,
      .metadata.managedFields, .metadata.annotations["kubectl.kubernetes.io/last-applied-configuration"]))' \
  > "$migration_dir/legacy-ingress.json"

# Создаёт Secret один раз. Перед повторной попыткой проверьте происхождение существующего Secret.
kubectl -n kezekai get secret runtime -o json |
  jq -e '{apiVersion:"v1", kind:"Secret", type:"Opaque",
          metadata:{name:"runtime",namespace:"kezekai-prod"},
          data:{POSTGRES_PASSWORD:.data.POSTGRES_PASSWORD, APP_PASSWORD:.data.APP_PASSWORD,
                JWT_SECRET:.data.JWT_SECRET}}
         | select(all(.data[]; type == "string" and length > 0))' |
  kubectl create -f -

# Сначала только PostgreSQL. API не должен менять пустую БД перед восстановлением.
kubectl -n kezekai-prod apply -f k8s/base/network.yaml -f k8s/base/database.yaml
kubectl -n kezekai-prod rollout status deploy/postgres --timeout=300s
test "$(kubectl -n kezekai-prod exec deploy/postgres -- psql -XAt -U postgres -d kezekai \
  -c "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'")" = 0

# Начало окна простоя API.
kubectl -n kezekai scale deployment/api --replicas=0
kubectl -n kezekai rollout status deploy/api --timeout=180s
for attempt in {1..60}; do
  pods=$(kubectl -n kezekai get pod -l app=api -o name)
  test -z "$pods" && break
  sleep 2
done
test -z "$pods"
kubectl -n kezekai exec deploy/postgres -- pg_dump -Fc -U postgres -d kezekai \
  > "$migration_dir/kezekai.dump"
kubectl -n kezekai-prod exec -i deploy/postgres -- pg_restore --exit-on-error \
  --single-transaction --clean --if-exists -U postgres -d kezekai < "$migration_dir/kezekai.dump"
for ns in kezekai kezekai-prod; do
  kubectl -n "$ns" exec deploy/postgres -- psql -XAt -v ON_ERROR_STOP=1 -U postgres -d kezekai \
    -c "SELECT (SELECT count(*) FROM users), (SELECT count(*) FROM bookings), (SELECT count(*) FROM businesses)" \
    > "$migration_dir/$ns.counts"
done
diff -u "$migration_dir/kezekai.counts" "$migration_dir/kezekai-prod.counts"

kubectl apply -k k8s/prod
kubectl -n kezekai-prod rollout status deploy/api --timeout=300s
kubectl -n kezekai-prod rollout status deploy/web --timeout=180s
kubectl -n kezekai delete ingress kezekai redirect
kubectl apply -k k8s/edge/prod
```

Перед возобновлением пользовательских записей можно вернуть старый маршрут из той же сессии. Если основной блок завершился с ошибкой при `set -e`, откройте новую сессию и задайте `migration_dir` с путём к созданному каталогу. После первых записей в новой БД возврат требует обратной синхронизации данных.

```bash
kubectl -n kezekai-prod delete ingressroute public http-redirect --ignore-not-found
kubectl -n kezekai scale deployment/api --replicas=1
kubectl -n kezekai rollout status deploy/api --timeout=180s
kubectl apply -f "$migration_dir/legacy-ingress.json"
```

## Проверка

```bash
for ns in kezekai-prod kezekai-dev; do
  kubectl -n "$ns" get deploy,pods,pvc,certificate,ingressroute,networkpolicy
  kubectl -n "$ns" top pods
done
kubectl -n kezekai-prod get hpa,pdb
kubectl -n kezekai-prod describe hpa api web

for host in kezekai.kz dev.kezekai.kz api.kezekai.kz obs.kezekai.kz; do
  curl -sS -D - -o /dev/null "http://$host/health"
  curl -fsS -D - -o /dev/null --tlsv1.2 --tls-max 1.2 "https://$host$(
    case $host in api.*|obs.*) printf /health ;; *) printf / ;; esac
  )"
  curl -fsS -o /dev/null --tlsv1.3 "https://$host$(
    case $host in api.*|obs.*) printf /health ;; *) printf / ;; esac
  )"
done

for host in kezekai.kz dev.kezekai.kz api.kezekai.kz; do
  curl -sS -o /dev/null -w '%{http_code}\n' "https://$host/api/v1/auth/me"
done

asset=$(curl -fsS https://dev.kezekai.kz/ | grep -oE '/assets/[^" ]+\.js' | head -n 1)
for encoding in br gzip; do
  curl -fsS -D - -o /dev/null -H "Accept-Encoding: $encoding" "https://dev.kezekai.kz$asset"
done
```

Ожидаются HTTPS, 200 для страниц и health, 401 от auth/me без сессии, постоянный HTTP-редирект, четыре security headers и соответствующий `Content-Encoding` для JS. С клиента с OpenSSL, поддерживающим старые версии, проверьте отказ TLS 1.0 и 1.1. В браузере откройте оба сайта, проверьте JS/CSS, CSP в консоли, запрос `/api/v1/auth/me` и вход на тестовой записи dev. На [SSL Labs](https://www.ssllabs.com/ssltest/) запустите новую проверку четырёх хостов после выкладки. Цель A/A+, снимок проверки сохраните в `docs/infra/tls-proof.png` для #25.
