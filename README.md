# KezekAI

Сервис онлайн-записи для малого бизнеса: клиент выбирает услугу и время, администратор подтверждает заявку, сотрудник отмечает выполнение. Клининг, автомойка и барбершоп работают на одном коде: шаблон задаёт только начальные настройки, дальше действуют общие правила.

Интерфейс на русском, цены в тенге, время по Алматы. Три роли: `admin`, `customer`, `employee`.

## Живые адреса

| Окружение | Адрес | Состояние |
|---|---|---|
| Production | <https://kezekai.kz/> | Работает на Hetzner + k3s. Сборка `ed3896a`: HTTPS 200 на `/`, 401 на `/api/v1/auth/me` без сессии |
| API production | <https://kezekai.kz/api/v1> | FastAPI за Traefik, PostgreSQL 17 в кластере |
| Dev | — | Отдельное dev-окружение не поднято. Локальный стенд — Docker Compose |

Текущий `main` новее production-сборки: публичный каталог, WhatsApp-адаптер, справочник городов владельца и миграции 008–010 на сервере ещё не развёрнуты.

## Что работает

- Регистрация владельца, три шага настройки, публикация ссылки `/book/{slug}`.
- Вход в аккаунт на главной `/`; после входа открывается каталог.
- Публичный каталог `/catalog`: поиск, 10 категорий, 90 городов из справочника владельца, геолокация как предложение с подтверждением.
- Серверный расчёт цены и длительности с дополнениями, буфер внутри обеих смен.
- Резервирование одного подходящего сотрудника с запретом пересечений на уровне PostgreSQL.
- Подтверждение, замена исполнителя до начала работы, отмена записи вместе с заданием, начало и завершение задания сотрудником.
- Личные записи владельца, «Мои записи» клиента, приватность адреса клиента.
- Адаптер WhatsApp Cloud API: подписка по одноразовому коду, подпись webhook, очередь событий и напоминаний, отписка.

Чего нет: оплаты (решение записано, реализация отложена), живого WhatsApp-подключения (нужны Meta-аккаунт, шаблон и секреты), внешних интеграций календаря и карт, AI-функций, мобильного приложения.

## Архитектура

```mermaid
flowchart TB
    Client["Браузер: React + TypeScript"] -->|HTTP /api/v1| Ingress["Traefik + cert-manager"]
    Ingress --> Web["nginx: статика web"]
    Ingress --> API["FastAPI (модульный монолит)"]
    API --> DB[("PostgreSQL 17")]
    API --> Outbox[("Таблица событий уведомлений")]
    Worker["WhatsApp worker"] --> Outbox
    Worker --> Meta["WhatsApp Cloud API"]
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

Фактические результаты последнего прогона: 48 серверных тестов и 7 браузерных сценариев, см. [PROGRESS.md](PROGRESS.md).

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
- [docs/deployment](docs/deployment) — production-настройки, WhatsApp, чистка демо-данных.
- [presentation](presentation) — защита и сводки по частям.
- [CHANGELOG.md](CHANGELOG.md) — выпуски и циклы обратной связи.

## Границы и честность

- Интервью с целевыми пользователями: 0. Внешних пользователей и пилотов нет. Смена владельца каталога и дополнений — обратная связь владельца продукта, а не проверенный спрос.
- Нагрузочные тесты 1K–100K не проводились. Метрики в отчётах не выдумываются.
- Конфигурация Terraform и порядок импорта описаны в [infra/README.md](infra/README.md) (Issue #28). Импорт живого стека, OpenTelemetry и регулярное резервное копирование остаются открытыми. Манифесты HPA и инструкция переключения окружений описаны в [k8s/README.md](k8s/README.md) (Issue #25).
- Секреты хранятся только в окружении и Kubernetes Secret. В репозитории нет `.env`; пример — `.env.example`.

## Команда и курс

Четыре человека; распределение в [PLAN.md](PLAN.md). Дедлайн курса — 17.12.2026, 23:59 Asia/Almaty. Полный список артефактов и отклонений от требований — в [PROGRESS.md](PROGRESS.md) и [docs/OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md).
