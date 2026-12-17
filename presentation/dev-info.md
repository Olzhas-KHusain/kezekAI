# KezekAI — часть 2: разработка

## Стек

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic (последняя миграция
  `021_feedback`), PostgreSQL 17.
- **Frontend:** React 18, TypeScript, Vite, без UI-фреймворка и без сборки на
  сервере — статика отдаётся nginx.
- **Контракт:** `openapi.yaml` (OpenAPI 3.1) — единственный источник типов.
  `npm run typegen` генерирует `frontend/src/api/generated.d.ts`; расхождение
  ловится в CI через `git diff --exit-code`.
- **Проверки:** pytest с отдельной тестовой базой, Playwright для браузерных
  сценариев, Gitleaks для секретов, Trivy для CVE образов.
- **Инфраструктура:** Docker Compose локально, k3s на Hetzner в production.

## Архитектура

Модульный монолит. Слои разделены по ответственности:

```
backend/app/
  api/            роуты FastAPI, валидация запросов
  booking.py, reservations.py, workflow.py   слоты, резервирование, статусы
  early_slots.py, payments.py, pricing.py    ранний перенос, оплата, тарифы
  product_analytics.py, analytics*.py        аналитика и отчёты
  integrations/   Telegram, Resend, WhatsApp, Freedom Pay, notices
  telemetry.py    OTel-инструментация, X-Trace-Id, JSON-логи
  data/           справочник городов (90 записей), шаблоны
  workers/        воркеры уведомлений из таблиц доставки
```

Ключевые решения:

1. **Сервер — источник истины.** Клиент присылает услугу, дополнения и время;
   цену, длительность, буфер и исполнителя определяет сервер.
2. **Резерв без гонок.** Пересечение интервалов запрещено exclusion constraint
   PostgreSQL (`btree_gist` + `tsrange`, миграция `001_base`), а не только
   проверкой в коде.
3. **Снимок заказа.** Название услуги, цена и длительность копируются в запись,
   поэтому изменение прайса не переписывает историю.
4. **Очереди уведомлений.** `telegram_deliveries` и `email_deliveries` пишутся
   в той же транзакции, что и запись; отдельные worker'ы отправляют через
   Telegram Bot API и Resend. У WhatsApp отдельный необязательный адаптер.
   Подпись webhook проверяется, ключи не логируются.
5. **Время.** В базе UTC, на выдаче — Asia/Almaty.

Архитектурные решения и компромиссы зафиксированы в
[docs/adr](../docs/adr/README.md).

## Процесс

| Шаг | Инструмент |
|---|---|
| Фиксация требования | GitHub Issue + метки (`product`, `spec`, `feature`, `bug`, `infra`, …) |
| Спецификация | `SPEC.md`, `docs/specs/`, `docs/adr/`, план в `docs/plans/` |
| Реализация | Ветка → код → миграция → контракт |
| Проверка | pytest, typegen diff, `tsc`, Playwright на отдельном стенде, Gitleaks |
| Выпуск | PR со ссылкой на Issue → merge → CHANGELOG |

Исключение: последние коммиты редизайна (`bc00ec4`, `970e6f8`, `8061836`)
не ссылаются на Issue — это нарушение правила курса, его нужно закрыть
ретроспективным Issue или признать отклонением.

В репозитории 20 внешних снимков скиллов и 3 собственных проекта
(`booking-rules`, `role-access`, `status-flow`). Происхождение и фактическое
использование описаны в [docs/agents/SKILLS_INVENTORY.md](../docs/agents/SKILLS_INVENTORY.md).
Полный источник подтверждён только для `web-design-guidelines` и вендоренного
`gstack`; у остальных снимков URL и ревизия не записаны. gstack установлен как
исходники, slash-команды не запускались (`docs/product/gstack-run.md`).

## Что проверяется автоматически

- `.github/workflows/contract.yml` на push/PR: pytest, typegen drift, сборка
  фронтенда, Gitleaks по всей истории Git (`.gitleaks.toml`, 8.28.0).
- `.github/workflows/deploy.yml`: сборка amd64, Trivy (блокирует CRITICAL),
  публикация в GHCR, деплой с бэкапом PostgreSQL и авто-rollback.
- `.github/workflows/load.yml`: ручной запуск k6 только против dev.
- `integrations.yml`, `email-test.yml`, `cluster-report.yml`: секреты,
  тест Resend, read-only отчёт кластера.

Локально:

```powershell
docker compose -p kezekai-v1 build api
docker compose -p kezekai-v1 run --rm --no-deps -T api sh -c 'TEST_DATABASE_URL="${DATABASE_URL}_test" python -m pytest -q'

npm.cmd --prefix frontend run typegen
git diff --exit-code -- frontend/src/api/generated.d.ts
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
```

Последний локальный прогон 17.12.2026: **151 passed, 2 warnings**;
typegen без расхождений, typecheck и build успешны. Документированный полный
прогон Playwright на изолированном стенде TEST/SYNTHETIC — 28 passed
(17.12.2026); на текущем HEAD полный e2e не перезапускался.

## Проверенные компоненты (отдельные ветки и PR)

- **Оркестратор (PR #46, Draft):** граф Intake → PM → Architect → Dev → QA/Security, durable state и execution trace в PostgreSQL, ограничения повторов и бюджета; 64/64 локальных тестов. Режим fixture-only: реальные вызовы агентов, публикация PR и деплой в dev не реализованы, token/cost симулированы.
- **Mobile Text-to-Dev (Issue #76, #81; PR #85):** Issue #81 создан с физического телефона, метка `phone-triggered`, три скриншота и JSON-отчёт в `docs/agents/evidence/mobile-pipeline/`. Локальный intake проверяет snapshot по SHA-256; 7/7 тестов. Автоматический handoff и деплой из телефона не реализованы.
- **AI On-Call Responder (Issue #30, #72, #115; PR #74, #123):** локальные тесты с mock-провайдерами; deployment context — 18/18 на синтетических Git-данных. Живая доставка в кластер и реальный Git diff не подтверждены.
- **Skills (Issue #1; PR #66):** 19 внешних skills с проверенным происхождением, 3 собственных (`booking-rules`, `role-access`, `status-flow`); происхождение и использование описаны в `docs/agents/SKILLS_INVENTORY.md`.

## Технический долг и честные ограничения

- Managed-оркестратор графа агентов не реализован; есть локальный прототип
  intake с симуляцией PM/Dev/QA (Issue #85). Автономной цепочки
  «телефон → Issue → dev» нет.
- Телефонный пайплайн (текст/голос → фича) не реализован.
- Нагрузочные скрипты k6 покрывают `smoke`, `load`, `stress`, `spike`, `soak`,
  `ratelimit` и `browser`, но не параметризованы семью уровнями 1K–100K и
  персонами; матрица в `docs/load-testing/REPORT.md` — проекция по закону
  Литтла, замерен только dev.
- AI On-Call Responder проверен локально: 21 тест, 18 passed и 3 известных
  пропуска на дефекты (см. `docs/qa/oncall-responder.md`); живая доставка в
  кластер и реальные ответы провайдеров не проверялись.
- Нет Semgrep/CodeQL, обязательного lint-гейта и виртуализации длинных списков.
- Реальное независимое ревью разработчиком не проводилось; `code-review` —
  внутренняя самопроверка.

Эти пункты перечислены в [docs/OPEN_QUESTIONS.md](../docs/OPEN_QUESTIONS.md),
а не спрятаны в презентации.
