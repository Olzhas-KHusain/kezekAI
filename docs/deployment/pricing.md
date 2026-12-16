# Подготовка Pricing Smoke Test · [Issue #102](https://github.com/Olzhas-KHusain/kezekAI/issues/102)

**Исходное состояние — приём закрыт.** Ни один шаг ниже не выполняется при сборке. Изменения кластера, отправка писем и запуск исследования требуют отдельного согласования. Для проверки инструкции сначала использовать dev с отдельными секретами и БД.

## 1. Настройки почты без даты

В GitHub → Settings → Environments → prod добавить четыре Environment secrets. Для dev использовать его собственное окружение. Не задавать общие значения на уровне репозитория или организации. Проверить отсутствие переменной `PRICING_START` на всех уровнях, в ConfigMap и старых источниках окружения API.

| Ключ | Как заполнить |
|---|---|
| `PRICING_SMTP_HOST` | Для [Resend SMTP](https://resend.com/docs/send-with-smtp) указать `smtp.resend.com` без схемы и порта |
| `PRICING_SMTP_USER` | Для Resend указать фиксированное имя пользователя `resend` |
| `PRICING_SMTP_PASSWORD` | Отдельный ключ Resend только для отправки с нужного домена, непосредственно из хранилища секретов |
| `PRICING_SMTP_FROM` | Разрешённый адрес отправителя на подтверждённом домене, без отображаемого имени |

Значения однострочные, без кавычек и пробелов по краям. API использует SMTP_SSL, TCP 465, проверку сертификата и таймаут 6 секунд. Проверить DNS, DKIM, SPF, исходящее соединение из сети API и доставку в тестовый ящик на изолированном стенде. Проверка HTTP-интеграции Resend для бронирований не проверяет этот путь. Дополнительный worker не нужен. В prod уже предусмотрен `WEB_ORIGIN=https://kezekai.kz` без завершающего слеша.

## 2. Подключение в Kubernetes после разрешения на изменение окружения

В новом Deployment манифест `k8s/base/app.yaml` уже содержит опциональный Secret `pricing` в envFrom контейнера api. При существующей установке обновление образа через CI само по себе не добавляет envFrom. Проверить контекст kubectl и namespace. Перед первым подключением убедиться, что одноимённый Secret не содержит прежней конфигурации. Если он существует, остановиться и согласовать проверку с владельцем.

```sh
kubectl config current-context
kubectl -n kezekai-prod get secret pricing --ignore-not-found -o name
kubectl -n kezekai-prod get deployment api -o 'jsonpath={.spec.template.spec.containers[?(@.name=="api")].envFrom[*].secretRef.name}'
```

Только если ссылка отсутствует и Secret ещё не создан, однократно добавить её к существующему списку. Патч проверяет имя контейнера. При другой структуре Deployment сверить манифест вручную.

```sh
kubectl -n kezekai-prod patch deployment api --type=json -p='[{"op":"test","path":"/spec/template/spec/containers/0/name","value":"api"},{"op":"add","path":"/spec/template/spec/containers/0/envFrom/-","value":{"secretRef":{"name":"pricing","optional":true}}}]'
kubectl -n kezekai-prod rollout status deployment/api --timeout=300s
```

После согласования в Actions → Integrations secret → Run workflow выбрать проверенную версию main, environment `prod`, target `prepare`, restart_api включён, все start_*_worker выключены. Используются те же настройки SSH, что для [общих интеграций](integrations.md). Этот режим отклоняет непустую дату, обновляет только Secret `pricing` и перезапускает API. Обычная синхронизация `integrations` оставляет его без изменений. Не применять prepare во время действующего исследования.

Проверить все реплики без вывода значений и без обращения к endpoint событий. Для каждой ожидается `prepared, closed`. При отсутствии Pod или ошибке остановиться.

```sh
pods=$(kubectl -n kezekai-prod get pods -l app=api -o name) && test -n "$pods" || exit 1
for pod in $pods; do
  kubectl -n kezekai-prod exec "$pod" -c api -- python -c '
import os, sys
ok = all(os.getenv("PRICING_SMTP_"+k) for k in ("HOST","FROM","USER","PASSWORD"))
if not ok or os.getenv("PRICING_START") or os.getenv("WEB_ORIGIN") != "https://kezekai.kz":
    sys.exit("Check Pricing configuration")
print("prepared, closed")' || exit 1
done
```

### Проверка SMTP без письма и без запуска кампании

Использовать образ с поддержкой `--check-smtp`. После prepare выполнить проверку из каждого Pod API в доверенной сессии оператора. Команда использует тот же TLS и вход на SMTP, что и отправка подтверждения. Дата не нужна. Команда не отправляет письмо и не обращается к таблицам Pricing.

```sh
pods=$(kubectl -n kezekai-prod get pods -l app=api -o name) && test -n "$pods" || exit 1
for pod in $pods; do
  kubectl -n kezekai-prod exec "$pod" -c api -- python -m app.pricing --check-smtp || exit 1
done
```

Ожидаемый результат на каждой реплике — `SMTP TLS and login OK. No email sent.` При неполной конфигурации сверить наличие четырёх ключей, при ошибке авторизации проверить ключ отправки и логин, при таймауте проверить DNS и исходящий TCP 465. До устранения ошибки не назначать дату. Даже успешный вход не проверяет разрешение на адрес отправителя и доставляемость. На отдельном стенде проверить оба варианта заявки и переход из письма до старта. Повтор после ошибки отправки должен сохранить одну заявку. Тестовые записи нельзя включать в отчёт production.

## 3. Доступ к аналитике

Администратору PostgreSQL в БД `kezekai` проверить `SELECT version_num FROM alembic_version;` (018_merge_pricing либо её потомок). Для новой роли выполнить однократно в psql, задав отдельный пароль через интерактивный запрос из защищённой сессии.

```sql
CREATE ROLE pricing_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
\password pricing_reader
GRANT CONNECT ON DATABASE kezekai TO pricing_reader;
GRANT USAGE ON SCHEMA public TO pricing_reader;
GRANT SELECT ON public.pricing_events, public.pricing_reporting TO pricing_reader;
ALTER ROLE pricing_reader SET default_transaction_read_only = on;
SELECT has_table_privilege('pricing_reader','public.pricing_events','SELECT'),
       has_table_privilege('pricing_reader','public.pricing_reporting','SELECT'),
       has_table_privilege('pricing_reader','public.pricing_leads','SELECT'),
       has_table_privilege('pricing_reader','public.pricing_events','INSERT');
```

Ожидается true, true, false, false. Проверить также права PUBLIC и членства роли. При лишних правах доступ не выдавать. Оператор контактов назначается отдельно. Ограничить сетевой доступ к PostgreSQL, не публиковать порт. В доверенном окружении с зависимостями backend, без production-секретов API и без локального .env передать через менеджер секретов `DATABASE_URL` (SQLAlchemy postgresql+psycopg, роль pricing_reader) и согласованную дату `PRICING_START` только процессу отчёта. Запускать из backend вне Kubernetes с настройками CLI по умолчанию.

```sh
python -m app.pricing
```

Сохранить агрегированный JSON, версию кода и окно. Не сохранять контакты, тела запросов, токены и параметры SQL в логах. До запуска назначить ответственного и согласовать сроки удаления контактов.

## 4. Отдельное решение о запуске

Только после разрешения и проверки доставки, HTTPS, прокси/IP, лимитов ingress и доступа к отчёту заполнить [журнал](../product/sales-experiment-log.md). Указать версию, источники, даты и [критерии](../product/pricing-sales-experiments.md). Команде с первого посещения использовать `/pricing?test=1` во всех профилях. Такой профиль остаётся исключённым.

Для будущего старта задать в Environment variables prod `PRICING_START` в формате YYYY-MM-DD на согласованную будущую дату. Повторить workflow с target `schedule` и теми же флагами до полуночи Алматы. Проверить совпадение даты во всех репликах без печати переменных. Прошедшая дата может открыть приём сразу или сократить окно. Отсчёт идёт от полуночи Asia/Almaty ровно 336 часов. Не менять дату, цены или источники во время теста. При ошибке SMTP заявка может сохраниться без подтверждения. Отслеживать ошибки доставки и долю подтверждений. При сбое зафиксировать HOLD.

После завершения сохранить отчёт с исходной датой. Для согласованной остановки убрать переменную из GitHub, повторить prepare и проверить каждую реплику по шагу 2. Одного удаления переменной в GitHub недостаточно.
