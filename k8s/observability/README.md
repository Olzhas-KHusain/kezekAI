# Наблюдаемость KezekAI на CX23

[Issue #30](https://github.com/Olzhas-KHusain/kezekAI/issues/30)

Collector принимает OTLP, скрейпит метрики Traefik, Kubernetes API, kubelet, kube-state-metrics и node-exporter. Prometheus получает метрики через remote write. Tempo принимает spans, Loki принимает выбранные OTLP-логи API уровня ERROR и JSON из stdout. Promtail читает только CRI-файлы контейнеров API двух окружений и оставляет `trace_id` в структурированных метаданных. Для запроса в Grafana используйте `{job="kezekai-api",namespace="kezekai-dev"} | trace_id = "<trace_id>"`. Grafana также поддерживает переход из строки лога в Tempo и обратно.

На узле работает один экземпляр каждого сервиса. Лимиты Prometheus, Loki и Tempo составляют 400, 256 и 256 Mi соответственно. Общий лимит компонентов стека составляет 1584 Mi. Prometheus хранит данные до 3 дней и ограничивает TSDB приблизительно 1 GB. Loki и Tempo настраивают retention 72 часа. PVC `local-path` используют общий диск узла. Размеры PVC служат запросами объёма, поэтому проверяйте реальное свободное место отдельно. Responder использует отдельный ServiceAccount с read-only доступом к pods, events и pods/log только в prod и dev. Разрешение `nodes/proxy` для cAdvisor есть у отдельного ServiceAccount Collector.

Promtail используется по требованию Issue #30. Его поддержка завершилась 2 марта 2026 года. [Документация Grafana](https://grafana.com/docs/loki/latest/send-data/promtail/)

## Применение

1. Подключитесь к серверу `ssh <оператор>@5.222.95.115` или используйте настроенный admin kubeconfig. Работайте из корня репозитория на ветке `feat/observability-otel-lgtm`. Проверьте DNS для `obs.kezekai.kz`, свободное место на диске, ресурсы узла, `local-path` и ClusterIssuer `kezekai-letsencrypt`.

   ```bash
   kubectl get nodes
   kubectl top node
   kubectl get storageclass local-path
   kubectl get clusterissuer kezekai-letsencrypt
   kubectl apply -f k8s/observability/namespace.yaml
   ```

2. Создайте Secret из файлов, подготовленных оператором из хранилища секретов. Файлы должны содержать только значение без завершающего перевода строки. Храните их вне checkout с правами чтения для текущего пользователя. Для Grafana задайте отдельный сильный пароль. Для `WEBHOOK_TOKEN` используйте случайное значение без пробелов. Для режима с AI добавьте ключ `OPENAI_API_KEY` проекта, в котором доступна модель `gpt-4.1-mini`. При отсутствии ключа Telegram получает структурированную диагностику.

   ```bash
   kubectl -n observability create secret generic grafana-admin \
     --from-file=admin-password=/secure/kezekai/grafana-password
   kubectl -n observability create secret generic alert-secrets \
     --from-file=WEBHOOK_TOKEN=/secure/kezekai/oncall-webhook-token \
     --from-file=TELEGRAM_BOT_TOKEN=/secure/kezekai/telegram-bot-token \
     --from-file=TELEGRAM_CHAT_ID=/secure/kezekai/telegram-chat-id \
     --from-file=OPENAI_API_KEY=/secure/kezekai/openai-api-key
   ```

   Для режима без AI опустите последний аргумент и уберите символ продолжения строки после `TELEGRAM_CHAT_ID`. После успешной инициализации меняйте пароль администратора Grafana средствами Grafana. Секрет инициализирует пустую БД Grafana при первом запуске.

3. Проверьте и примените стек. Убедитесь, что графики и TLS доступны, прежде чем удалять заглушку в prod.

   ```bash
   kubectl apply --dry-run=server -k k8s/observability
   kubectl apply -k k8s/observability
   kubectl apply -f k8s/observability/access/roles.yaml
   kubectl -n observability get pods,pvc,svc
   kubectl -n observability wait certificate/grafana-tls --for=condition=Ready --timeout=300s
   kubectl -n observability rollout status deployment/grafana --timeout=180s
   kubectl apply -k k8s/edge/prod
   curl -fsS https://obs.kezekai.kz/api/health
   ```

4. Наложите [значения Traefik](config/traefik.yaml) на существующий `HelmChartConfig`. Команды ниже используют `yq` v4 и сохраняют исходные значения в локальном временном файле. Поле `entryPoint: metrics` использует штатный порт Traefik 9100. Перед применением проверьте объединённые настройки и наличие этого порта. Если HelmChartConfig ещё отсутствует, начните с пустого файла.

   ```bash
   traefik_previous=$(mktemp)
   kubectl -n kube-system get helmchartconfig traefik --ignore-not-found \
     -o jsonpath='{.spec.valuesContent}' > "$traefik_previous"
   test -s "$traefik_previous" || printf '{}\n' > "$traefik_previous"
   yq eval-all 'select(fileIndex == 0) * select(fileIndex == 1)' \
     "$traefik_previous" k8s/observability/config/traefik.yaml > "${traefik_previous}.merged"
   TRAEFIK_VALUES="${traefik_previous}.merged" yq -n '
     .apiVersion = "helm.cattle.io/v1" |
     .kind = "HelmChartConfig" |
     .metadata.name = "traefik" |
     .metadata.namespace = "kube-system" |
     .spec.valuesContent = load_str(strenv(TRAEFIK_VALUES))
   ' | kubectl apply -f -
   kubectl -n kube-system rollout status deployment/traefik --timeout=240s
   kubectl -n kube-system get deployment traefik -o jsonpath='{.spec.template.spec.containers[0].args}'
   ```

5. Разверните API с изменениями Issue #30 сначала в dev, затем в prod через существующий [процесс CI/CD](../../infra/README.md). CI переключает образы по digest. Примените только env-патч к живому Deployment, чтобы сохранить GHCR digest и параметры pull policy. Вручную собирать, загружать базовый образ или заменять существующий образ этим патчем не требуется.

   ```bash
   # Запустите сборку и выкладку ветки в dev, затем дождитесь результата workflow.
   gh workflow run deploy.yml --ref feat/observability-otel-lgtm -f environment=dev

   enable_api_telemetry() {
     namespace=$1
     kubectl -n "$namespace" patch deployment api --type=strategic -p "{
       \"spec\":{\"template\":{\"spec\":{\"containers\":[{
         \"name\":\"api\",\"env\":[
           {\"name\":\"OTEL_EXPORTER_OTLP_ENDPOINT\",\"value\":\"http://collector.observability.svc.cluster.local:4318\"},
           {\"name\":\"OTEL_SERVICE_NAME\",\"value\":\"$namespace\"},
           {\"name\":\"POD_UID\",\"valueFrom\":{\"fieldRef\":{\"fieldPath\":\"metadata.uid\"}}},
           {\"name\":\"OTEL_RESOURCE_ATTRIBUTES\",\"value\":\"service.instance.id=\$(POD_UID)\"}
         ]}]}}}}"
     kubectl -n "$namespace" rollout status deployment/api --timeout=240s
   }

   enable_api_telemetry kezekai-dev
   curl -sS -D - -o /dev/null https://dev.kezekai.kz/api/v1/nonexistent
   # После проверки dev и выкладки проверенного API в prod
   enable_api_telemetry kezekai-prod
   curl -sS -D - -o /dev/null https://kezekai.kz/api/v1/nonexistent
   ```

6. Войдите как `admin` на [obs.kezekai.kz](https://obs.kezekai.kz). Сверьте `X-Trace-Id` между ответом, Loki и Tempo. Сделайте обычный запрос к API, читающий PostgreSQL, и проверьте дочерний DB span. Откройте RED и USE в папке KezekAI. Для RED Traefik группировка по роутерам, для FastAPI по шаблонам маршрутов. USE показывает подключения пула API, а заполнение диска показывает раздел узла под local-path. Трассировка PostgreSQL показывает клиентские spans, без записи SQL или параметров в Tempo.

7. Проверьте права и доставку в тестовый Telegram-чат до включения рабочего чата. Проверка отправляет синтетический алерт и требует доступного Secret. Ключ AI должен быть установлен к моменту запуска pod. При изменении env Secret перезапустите responder.

   ```bash
   kubectl auth can-i get pods/log --as=system:serviceaccount:observability:oncall-responder -n kezekai-dev
   kubectl auth can-i get secrets --as=system:serviceaccount:observability:oncall-responder -n kezekai-prod
   kubectl auth can-i delete pods --as=system:serviceaccount:observability:oncall-responder -n kezekai-prod
   kubectl -n observability port-forward svc/alertmanager 9093:9093
   ```

   В другой сессии:

   ```bash
   curl -fsS http://127.0.0.1:9093/api/v2/alerts -H 'Content-Type: application/json' \
     -d '[{"labels":{"alertname":"FastAPIHigh5xx","job":"kezekai-dev","endpoint":"/health","severity":"test"}}]'
   ```

   Ожидайте сообщение спустя `group_wait` (30 секунд). Проверьте активность правил в Prometheus и ресурсы стека через `kubectl top pods -n observability`. Нагрузочную проверку проводите в dev.

## Откат

Уберите OTLP env из Deployment API командой `kubectl -n <namespace> set env deployment/api OTEL_EXPORTER_OTLP_ENDPOINT- OTEL_SERVICE_NAME- OTEL_RESOURCE_ATTRIBUTES- POD_UID-`. Верните прежние значения Traefik из сохранённого файла, восстановите edge overlay из предыдущего checkout, затем удалите IngressRoute Grafana. PVC храните до решения о сроках хранения данных.
