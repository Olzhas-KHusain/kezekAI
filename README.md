# KezekAI

Сервис онлайн-записи для малого бизнеса: клиент выбирает услугу и время, администратор подтверждает заявку, сотрудник отмечает выполнение. Клининг, автомойка и барбершоп работают на одном коде: шаблон задаёт только начальные настройки, дальше действуют общие правила.

Интерфейс на русском, казахском и английском, есть тёмная тема. Цены в тенге, время по Алматы. Три роли: `admin`, `customer`, `employee`.

## Живые адреса

| Окружение | Адрес | Состояние |
|---|---|---|
| Production | <https://kezekai.kz/> | Работает на Hetzner + k3s. HTTPS 200 на `/`, 401 на `/api/v1/auth/me` без сессии |
| API production | <https://kezekai.kz/api/v1> | FastAPI за Traefik, PostgreSQL 17 в кластере |
| Dev | <https://dev.kezekai.kz/> | Обновляется из `main` вручную через workflow `Build, scan and deploy` |
| Наблюдаемость | <https://obs.kezekai.kz/> | Grafana, Prometheus, Loki, Tempo; закрыта авторизацией |

## Что работает

- Регистрация владельца, три шага настройки, публикация ссылки `/book/{slug}`.
- Вход по почте на главной `/`, регистрация, сброс пароля кодом через Telegram-бота `@kezekAI_bot`, смена пароля в кабинете и показ пароля по кнопке.
- Публичный каталог `/catalog`: поиск, 10 категорий, 90 городов из справочника владельца, геолокация через 2GIS с локальным запасным поиском.
- Публичная страница компании `/company/{slug}`: описание, фото, контакты, ссылки, часы работы и услуги.
- Серверный расчёт цены и длительности с дополнениями, буфер внутри обеих смен.
- Резервирование одного подходящего сотрудника с запретом пересечений на уровне PostgreSQL.
- Подтверждение, замена исполнителя до начала работы, отмена записи вместе с заданием, начало и завершение задания сотрудником.
- Личные записи владельца, «Мои записи» клиента, история записей и клиентов, приватность адреса клиента.
- Профили клиентов с фото, описанием, контактами, настройкой видимости и публичной страницей `/client/{id}`.
- Личный чат `/chat`: поиск людей по имени или почте, диалоги, непрочитанные сообщения; уведомление в Telegram без текста сообщения.
- Ранний перенос: клиент ждёт более раннее время и получает предложение, когда у того же сотрудника освобождается слот.
- Уведомления в Telegram и письма через Resend на ru/kk/en: заявка, подтверждение, отмена, замена, завершение, перенос, напоминание.
- Оплата и предоплата через Freedom Pay (код и тесты; живой платёж не проверен, статус по оценке владельца 50/50).
- Страница тарифов `/pricing` с заявками на демо и пилот. Smoke-test спроса не запускался, коммерческая валидация — HOLD.
- Product Analytics: события `page_view`, `booking_started`, `user_active`, воронки и отчёт CLI (`docs/product/analytics.md`).
- Адаптер WhatsApp Cloud API остаётся в коде как необязательный канал. 16.12.2026 владелец решил не подключать WhatsApp к дедлайну.
- Три языка интерфейса и тёмная тема.

Чего нет: живого платежа Freedom Pay (нужны Merchant ID и секрет заведения), подключённого WhatsApp (нужны Meta-аккаунт и утверждённый шаблон), синхронизации с внешним календарём, AI-функций в продукте и мобильного приложения. Внешних пользователей и пилотов нет.

## Архитектура

```mermaid
flowchart TB
    Client["Браузер: React + TypeScript"] -->|HTTP /api/v1| Ingress["Traefik + cert-manager"]
    Ingress --> Web["nginx: статика web"]
    Ingress --> API["FastAPI (модульный монолит)"]
    API --> DB[("PostgreSQL 17")]
    API --> Deliveries[("Очереди уведомлений: telegram_deliveries, email_deliveries")]
    TelegramWorker["Telegram worker"] --> Deliveries
    TelegramWorker --> Telegram["Telegram Bot API"]
    EmailWorker["Email worker"] --> Deliveries
    EmailWorker --> Resend["Resend API"]
    WhatsAppWorker["WhatsApp worker (необязательно)"] --> Deliveries
    WhatsAppWorker --> Meta["WhatsApp Cloud API"]
    API -->|OTLP| OTel["OTel Collector"]
    OTel --> LGTM["Prometheus, Loki, Tempo, Grafana"]
    LGTM -->|алерты| Responder["AI On-Call Responder (read-only)"]
    Responder --> Telegram
```

- `openapi.yaml` — контракт API и источник типов фронтенда (`npm run typegen`).
- Правила расписания, резервирования и статусов вынесены в модули `backend/app/` и описаны проектными скиллами.
- `docs/specs/ARCHITECTURE.md` и `docs/specs/DATA_MODEL.md` — детали и ограничения.
- `docs/adr/` — принятые архитектурные решения и их последствия.

## Быстрый старт

Нужны Docker Desktop с Linux-контейнерами и Docker Compose v2. Команды для PowerShell из корня проекта:

```powershell
$env:WEB_PORT='5180'
$env:API_PORT='8020'
$env:DB_PORT='55435'
$env:JWT_SECRET=[Guid]::NewGuid().ToString("N")+[Guid]::NewGuid().ToString("N")
docker compose config --quiet
docker compose -p kezekai-v1 up --build -d
docker compose -p kezekai-v1 ps
Invoke-RestMethod http://localhost:8020/health
```

API применяет миграции Alembic при старте. Дождитесь `{"status": "ok"}`. Сайт — <http://localhost:5180/>, документация API — <http://localhost:8020/docs>.

## Как пройти сценарий

1. `/setup`: создайте бизнес, выберите шаблон и режим, задайте график и владельца.
2. Добавьте услуги, дополнения, цены и сотрудника с его услугами и сменами.
3. Откройте `/book/{slug}` в отдельном профиле браузера, выберите услугу и время, зарегистрируйтесь и отправьте заявку.
4. В кабинете владельца подтвердите заявку и при необходимости замените исполнителя.
5. Войдите сотрудником, начните и завершите задание; результат появится в «Моих записях» клиента.

Один профиль браузера = одна сессия. Для трёх ролей используйте независимые профили.

## Проверки

```powershell
docker compose -p kezekai-v1 build api
docker compose -p kezekai-v1 run --rm --no-deps -T api sh -c 'TEST_DATABASE_URL="${DATABASE_URL}_test" python -m pytest -q'
npm.cmd --prefix frontend run typegen
git diff --exit-code -- frontend/src/api/generated.d.ts
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
```

Последний локальный полный прогон backend 17.12.2026 на PostgreSQL 17 в Docker: **151 passed, 2 warnings**. Typegen без расхождений, `typecheck` и `build` проходят.

CI (`.github/workflows/contract.yml`) на каждый push и PR запускает pytest, проверку дрейфа OpenAPI-типов, сборку фронтенда и скан секретов Gitleaks по всей истории Git (`.gitleaks.toml`, версия 8.28.0). Другие workflow:

| Workflow | Назначение |
|---|---|
| `deploy.yml` (`Build, scan and deploy`) | Push в `main` собирает образы, блокирует критические CVE через Trivy, публикует в GHCR и выкладывает в prod с бэкапом PostgreSQL и авто-rollback. Ручной запуск может выложить в dev |
| `load.yml` (`Load tests (dev)`) | Ручной запуск k6-сценариев только против `dev.kezekai.kz` |
| `integrations.yml` (`Integrations secret`) | Синхронизация секретов Telegram/Resend и флагов worker |
| `email-test.yml` (`Resend test`) | Ручная проверка отправки письма через Resend |
| `cluster-report.yml` (`Cluster report`) | Read-only диагностика кластера через SSH |

Браузерные сценарии требуют отдельного стенда (`APP_ENV=test`, свой том PostgreSQL) и явного разрешения:

```powershell
$env:WEB_PORT='5181'; $env:API_PORT='8021'; $env:DB_PORT='55436'
docker compose -p kezekai-e2e -f compose.yaml -f compose.e2e.yaml up --build -d
$env:WEB_URL='http://localhost:5181'; $env:E2E_ALLOW_FIXTURES='1'
npm.cmd --prefix frontend run e2e
```

Документированный полный прогон Playwright на изолированном стенде TEST/SYNTHETIC — 28 passed (17.12.2026, перед добавлением чата и профилей клиентов). Полный прогон на текущем HEAD не выполнялся: более поздние изменения проверялись профильными API-тестами, `typegen`, `typecheck` и `build`. Актуальные результаты — в [PROGRESS.md](PROGRESS.md).

## Структура репозитория

| Каталог | Назначение |
|---|---|
| `frontend/src` | React, TypeScript, экраны по ролям |
| `backend/app` | FastAPI, правила расписания, резервирование, доступ, статусы |
| `backend/migrations` | Версии схемы PostgreSQL (последняя — `021_feedback`) |
| `backend/tests`, `frontend/e2e` | Серверные и браузерные проверки |
| `openapi.yaml` | Контракт API |
| `k8s` | Манифесты k3s, edge и стек наблюдаемости |
| `k8s/observability` | Grafana LGTM, алерты и AI On-Call Responder |
| `infra` | Terraform для Hetzner и инструкция импорта |
| `load` | Сценарии k6 и k6/browser |
| `.github/workflows` | CI/CD, нагрузочные тесты, секреты |
| `.agents/skills` | Инструкции для агентов |
| `docs` | Спецификации, ADR, продукт, агенты, QA, инфраструктура и нагрузка |

## Документация

- [SPEC.md](SPEC.md) — правила выпуска и заменённые решения.
- [PLAN.md](PLAN.md) — этапы и роли команды.
- [PROGRESS.md](PROGRESS.md) — что фактически сделано и чем проверено.
- [docs/specs](docs/specs) — PRD, архитектура, модель данных.
- [docs/adr](docs/adr) — Architecture Decision Records.
- [docs/product](docs/product) — обзоры gstack, скрипт интервью, журнал итераций, unit economics, аналитика.
- [docs/qa](docs/qa) — приёмка V1/V2, On-Call Responder.
- [docs/agents](docs/agents) — инвентарь скиллов.
- [docs/load-testing](docs/load-testing) — сценарии и отчёт по нагрузке.
- [docs/infra](docs/infra) — runbooks, postmortem, backup-restore drill, FinOps, TLS-доказательство.
- [docs/deployment](docs/deployment) — production-настройки, интеграции, чистка демо-данных.
- [presentation](presentation) — защита и сводки по частям.
- [CHANGELOG.md](CHANGELOG.md) — выпуски и циклы обратной связи.

## Инфраструктура и наблюдаемость

- Один узел Hetzner CX23 (2 vCPU, 4 GB RAM), k3s, Traefik, cert-manager (Let's Encrypt HTTP-01). SSL Labs на 14.12.2026 — **A+** (`docs/infra/tls-proof.png`), TLS 1.2/1.3, HSTS.
- `kezekai-prod` (HPA 2–3 реплики API и web, PDB), `kezekai-dev` (1 реплика API), `observability`. PostgreSQL 17 в кластере, отдельные базы и PVC для prod и dev.
- OTel Collector собирает traces, metrics и logs и передаёт в Prometheus, Loki, Tempo и Grafana. Есть дашборды RED и USE, алерты Alertmanager → Telegram и AI On-Call Responder с read-only доступом к Kubernetes и Loki/Tempo (локальный набор тестов: 21 тест, 18 passed и 3 известных пропуска на дефекты).
- Перед каждым деплоем `scripts/deploy-k3s.sh` снимает `pg_dump -Fc`, проверяет дамп через `pg_restore -l` и сохраняет SHA-256. При неуспешном rollout скрипт возвращает предыдущие ревизии.
- Terraform в `infra/` описывает сервер, SSH-ключ, firewall, DNS-инвентарь, namespaces, cert-manager и права CI. Живой стек ещё не импортирован, remote backend и блокировка state не настроены (Issue #28).

## Границы и честность

- До начала разработки проведено 0 интервью. После начала разработки проведены две реальные переписки (клининг и барбершоп). [Прогресс по требованию курса — 2/15](docs/product/cusdev-log.md). Рыночная валидация — HOLD, готовность платить не проверена. Внешних пользователей и пилотов нет. Четыре цикла «сообщение → Issue → спецификация → код → проверка → main» — обратная связь владельца продукта, а не проверенный спрос.
- Нагрузочные тесты измерены только на dev (Hetzner CX23, один pod API с лимитом `400m` CPU): `load` 15 rps — p95 382 мс, 0% ошибок; браузерный сценарий k6/browser — 2 VU, p95 LCP 1.66 с. Матрица 1K–100K в [docs/load-testing/REPORT.md](docs/load-testing/REPORT.md) — аналитическая проекция, не замер. PgBouncer, Redis и WAF не внедрялись.
- Chaos game day не проводился. `docs/infra/postmortem-01.md` описывает реальный инцидент с AppArmor и PostgreSQL, а не намеренный эксперимент. Runbooks и восстановление из дампа описаны в `docs/infra/`.
- Оркестратор агентов и телефонный пайплайн не реализованы (есть локальный прототип в Issue #85). Автодеплой работает по push в `main` в prod, а не по цепочке «телефон → Issue → dev».
- Semgrep/CodeQL, OIDC для CI и менеджер секретов (Vault/External Secrets) не подключены. Секреты хранятся в GitHub Secrets и Kubernetes Secret; в репозитории нет `.env`, только `.env.example`. Gitleaks проверяет историю в CI.
- Коммиты редизайна `bc00ec4`, `970e6f8`, `8061836` были сделаны без ссылки на Issue в сообщении; для них создан ретроспективный Issue #150. Последующие изменения ссылаются на Issue (`Closes #…`).

## Команда и курс

Четыре человека; распределение в [PLAN.md](PLAN.md). Дедлайн курса — 17.12.2026, 23:59 Asia/Almaty. Полный список артефактов и отклонений от требований — в [PROGRESS.md](PROGRESS.md) и [docs/OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md).
