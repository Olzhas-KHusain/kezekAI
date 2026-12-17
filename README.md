# KezekAI

Сервис онлайн-записи для малого бизнеса: клиент выбирает услугу и время, администратор подтверждает заявку, сотрудник отмечает выполнение. Клининг, автомойка и барбершоп работают на одном коде: шаблон задаёт только начальные настройки, дальше действуют общие правила.

Интерфейс на русском, казахском и английском, есть тёмная тема. Цены в тенге, время по Алматы. Три роли: `admin`, `customer`, `employee`.

## Живые адреса

| Окружение | Адрес | Состояние |
|---|---|---|
| Production | <https://kezekai.kz/> | Работает на Hetzner + k3s. HTTPS 200 на `/`, 401 на `/api/v1/auth/me` без сессии |
| API production | <https://kezekai.kz/api/v1> | FastAPI за Traefik, PostgreSQL 17 в кластере |
| Dev | <https://dev.kezekai.kz/> | Обновляется из `main` вручную через workflow `Build, scan and deploy` |

## Что работает

- Регистрация владельца, три шага настройки, публикация ссылки `/book/{slug}`.
- Вход по почте на главной `/`, регистрация, сброс пароля кодом через Telegram-бота `@kezekAI_bot`, смена пароля в кабинете и показ пароля по кнопке.
- Публичный каталог `/catalog`: поиск, 10 категорий, 90 городов из справочника владельца, геолокация через 2GIS с локальным запасным поиском.
- Публичная страница компании `/company/{slug}`: описание, фото, контакты, ссылки, часы работы и услуги.
- Серверный расчёт цены и длительности с дополнениями, буфер внутри обеих смен.
- Резервирование одного подходящего сотрудника с запретом пересечений на уровне PostgreSQL.
- Подтверждение, замена исполнителя до начала работы, отмена записи вместе с заданием, начало и завершение задания сотрудником.
- Личные записи владельца, «Мои записи» клиента, приватность адреса клиента.
- Ранний перенос: клиент ждёт более раннее время и получает предложение, когда у того же сотрудника освобождается слот.
- Уведомления в Telegram и письма через Resend на ru/kk/en: заявка, подтверждение, отмена, замена, завершение, перенос, напоминание.
- Оплата и предоплата через Freedom Pay (код и тесты; живой платёж пока не проверен).
- Адаптер WhatsApp Cloud API: подписка по одноразовому коду, подпись webhook, очередь событий и напоминаний, отписка (необязательный канал).
- Три языка интерфейса и тёмная тема.

Чего нет: живой оплаты Freedom Pay (нужны Merchant ID и секрет заведения), живой доставки WhatsApp (нужны Meta-аккаунт и утверждённый шаблон), синхронизации с внешним календарём, AI-функций и мобильного приложения.

## Архитектура

```mermaid
flowchart TB
    Client["Браузер: React + TypeScript"] -->|HTTP /api/v1| Ingress["Traefik + cert-manager"]
    Ingress --> Web["nginx: статика web"]
    Ingress --> API["FastAPI (модульный монолит)"]
    API --> DB[("PostgreSQL 17")]
    API --> Outbox[("Таблица событий уведомлений")]
    TelegramWorker["Telegram worker"] --> Outbox
    TelegramWorker --> Telegram["Telegram Bot API"]
    EmailWorker["Email worker"] --> Outbox
    EmailWorker --> Resend["Resend API"]
    WhatsAppWorker["WhatsApp worker (необязательно)"] --> Outbox
    WhatsAppWorker --> Meta["WhatsApp Cloud API"]
```

- `openapi.yaml` — контракт API и источник типов фронтенда (`npm run typegen`).
- Правила расписания, резервирования и статусов вынесены в модули `backend/app/` и описаны проектными скиллами.
- `docs/specs/ARCHITECTURE.md` и `docs/specs/DATA_MODEL.md` — детали и ограничения.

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
npm.cmd --prefix frontend run build
```

Браузерные сценарии требуют отдельного стенда (`APP_ENV=test`, свой том PostgreSQL) и явного разрешения:

```powershell
$env:WEB_PORT='5181'; $env:API_PORT='8021'; $env:DB_PORT='55436'
docker compose -p kezekai-e2e -f compose.yaml -f compose.e2e.yaml up --build -d
$env:WEB_URL='http://localhost:5181'; $env:E2E_ALLOW_FIXTURES='1'
npm.cmd --prefix frontend run e2e
```

Актуальные результаты проверок и браузерных сценариев — в [PROGRESS.md](PROGRESS.md). Последний полный прогон backend перед аудитом: 110 passed.

## Структура репозитория

| Каталог | Назначение |
|---|---|
| `frontend/src` | React, TypeScript, экраны по ролям |
| `backend/app` | FastAPI, правила расписания, резервирование, доступ, статусы |
| `backend/migrations` | Версии схемы PostgreSQL |
| `backend/tests`, `frontend/e2e` | Серверные и браузерные проверки |
| `openapi.yaml` | Контракт API |
| `k8s` | Манифесты k3s и порядок выкладки |
| `infra` | Terraform, импорт инфраструктуры и настройка CI/CD |
| `.agents/skills` | Инструкции для агентов |
| `docs` | Спецификации, продукт, агенты, QA и деплой |

## Документация

- [SPEC.md](SPEC.md) — правила выпуска и заменённые решения.
- [PLAN.md](PLAN.md) — этапы и роли команды.
- [PROGRESS.md](PROGRESS.md) — что фактически сделано и чем проверено.
- [docs/specs](docs/specs) — PRD, архитектура, модель данных.
- [docs/product](docs/product) — обзоры gstack, скрипт интервью, журнал итераций, unit economics.
- [docs/qa](docs/qa) — приёмка V1/V2 и сценарии.
- [docs/agents](docs/agents) — инвентарь скиллов.
- [docs/deployment](docs/deployment) — production-настройки, интеграции Telegram/2GIS/Resend/Freedom Pay/WhatsApp, чистка демо-данных.
- [presentation](presentation) — защита и сводки по частям.
- [CHANGELOG.md](CHANGELOG.md) — выпуски и циклы обратной связи.

## Границы и честность

- До начала разработки проведено 0 интервью. После начала разработки проведены два интервью. [Прогресс по требованию курса — 2/15](docs/product/cusdev-log.md). Рыночная валидация — HOLD. Внешних пользователей и пилотов нет. Смена владельца каталога и дополнений — обратная связь владельца продукта, а не проверенный спрос.
- Нагрузочные тесты 1K–100K не проводились. Метрики в отчётах не выдумываются.
- Конфигурация Terraform и порядок импорта описаны в [infra/README.md](infra/README.md) (Issue #28). Импорт живого стека, OpenTelemetry и регулярное резервное копирование остаются открытыми. Манифесты HPA и инструкция переключения окружений описаны в [k8s/README.md](k8s/README.md) (Issue #25).
- Секреты хранятся только в окружении и Kubernetes Secret. В репозитории нет `.env`; пример — `.env.example`.

## Команда и курс

Четыре человека; распределение в [PLAN.md](PLAN.md). Дедлайн курса — 17.12.2026, 23:59 Asia/Almaty. Полный список артефактов и отклонений от требований — в [PROGRESS.md](PROGRESS.md) и [docs/OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md).
