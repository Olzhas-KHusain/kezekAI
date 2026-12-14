# KezekAI — часть 3: инфраструктура

## Production сегодня

Один узел с k3s, домен `kezekai.kz`, HTTPS от Let's Encrypt. Развёртывание
описано в [k8s/README.md](../k8s/README.md), доказательства — в
[PROGRESS.md](../PROGRESS.md).

```mermaid
flowchart LR
    User[Браузер] -->|443| Traefik[Traefik в k3s]
    Traefik --> Web[web: nginx + React]
    Traefik --> API[api: FastAPI]
    API --> PG[(PostgreSQL 17)]
    PG --- PVC[(PVC 10 GiB local-path)]
    Cert[cert-manager] -->|HTTP-01| Traefik
```

| Объект | Что это |
|---|---|
| `Deployment/postgres` | PostgreSQL 17, один экземпляр, PVC 10 GiB, init-скрипт создаёт роль и базу |
| `Deployment/api` | FastAPI, `Recreate`, init-контейнер ждёт готовности базы |
| `Deployment/web` | Статика React, собранная с `VITE_API_BASE_URL=/api/v1` |
| `Ingress` | Traefik, HTTPS, редирект с 80 на 443 |
| `ClusterIssuer/kezekai-letsencrypt` | Let's Encrypt, HTTP-01 |
| `Secret/settings` | Пароль БД, JWT-ключ, параметры приложения; генерируется bootstrap-скриптом |

## Что фактически проверено на узле

- `sh -n k8s/bootstrap.sh` — синтаксис; `sh k8s/bootstrap.sh` — создание
  Secret и PVC без перезаписи существующих данных.
- `kubectl apply --dry-run=server -f k8s/` и `kubectl apply -f k8s/`.
- `kubectl rollout status` для `postgres`, `api`, `web`: три пода `Running`,
  `1/1`, без рестартов.
- Каталог PostgreSQL: расширение `btree_gist` установлено, роль приложения
  без прав суперпользователя.
- Ограничение `ex_booking_employee_time_overlap` присутствует и использует
  `EXCLUDE USING gist` — двойная бронь отклоняется на уровне базы.
- `curl https://kezekai.kz/` → 200, `/api/v1/auth/me` без сессии → 401,
  неизвестный публичный slug → 404, порт 80 → 301 на HTTPS.
- Сертификат Let's Encrypt в состоянии `Ready`.

## Особенность, которая стоила времени

Ubuntu-ядро под профилем AppArmor containerd по умолчанию запрещало сигналы
между процессами PostgreSQL, и база не стартовала. Решение — отдельный
enforcing-профиль только для PostgreSQL с точным правилом из
[containerd PR #14487](https://github.com/containerd/containerd/pull/14487).
Профиль лежит в `k8s/kezekai-postgres.apparmor` и применяется на узле до
запуска пода.

## Ограничения, которые нужно называть вслух

| Чего нет | Следствие |
|---|---|
| Terraform / IaC | Кластер собран вручную, воспроизведение — по runbook |
| Отдельное dev-окружение | Разработка идёт на локальном Compose, production один |
| Резервное копирование и restore drill | Данные защищены только снапшотами провайдера |
| OpenTelemetry, метрики, алерты | Инцидент виден только по жалобе |
| HPA и второй узел | Один под API, перезапуск — короткий простой |
| Нагрузочные тесты | Нет цифр p95/p99 и точки насыщения |
| Автоматический деплой | Production отстаёт от `main`; выкладка вручную |

Развёрнутая сборка `ed3896a` создаёт схему через SQLAlchemy `create_all` при
старте FastAPI, а не через Alembic. В текущем `main` API уже применяет миграции
Alembic при старте, но эта сборка на узел не выкатывалась: прежде чем
обновлять production, нужно прогнать миграции 008–010 на существующей базе
отдельным согласованным шагом.

## Стоимость

Модель на одного арендатора инфраструктуры: узел shared vCPU, том 10 ГБ,
публичный IPv4, снапшоты и домен `.kz` — около **5 800 ₸/мес** при курсе
600 ₸/€ (допущение). На 1K бизнесов это ~5,8 ₸ на бизнес, на 10K — около
31 000 ₸/мес с отдельным узлом БД, на 100K — около 210 000 ₸/мес с
управляемой PostgreSQL и балансировщиком. Цифры выше 1K — планировочная
модель, не замер. Подробности и источники цен — в
[docs/product/unit-economics.md](../docs/product/unit-economics.md).

## Ближайшие шаги по инфраструктуре

1. IaC для узла и кластера, чтобы восстановление не зависело от памяти.
2. Резервное копирование PostgreSQL с проверенным restore.
3. OpenTelemetry + базовые алерты (5xx, latency, диск).
4. Нагрузочный прогон и публикация фактических чисел.
5. CI/CD: сборка образа по тегу `main`, автоматический rollout.

Пункты 1–5 остаются открытыми в [Issue #13](https://github.com/Olzhas-KHusain/kezekAI/issues/13).
