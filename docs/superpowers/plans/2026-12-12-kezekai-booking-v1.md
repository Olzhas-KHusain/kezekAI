# KezekAI Booking V1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Владелец публикует бизнес за три шага, клиент создаёт заявку с точным итогом, админ назначает одного исполнителя, сотрудник завершает задание.

**Architecture:** Модульный монолит с серверной авторизацией. PostgreSQL хранит снимок заказа и защищает резерв. Интерфейс использует типы из целевого контракта.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, psycopg, PostgreSQL 17, React 18, TypeScript, Docker Compose, OpenAPI 3.1.

**Spec:** [SPEC](../../../SPEC.md) · [PRD](../../specs/PRD.md) · [архитектура](../../specs/ARCHITECTURE.md) · [модель](../../specs/DATA_MODEL.md) · [API](../../../openapi.yaml) · [вопросы](../../OPEN_QUESTIONS.md)

## Приёмка V2

Подробные результаты по каждому этапу и командам приведены в [проверке V2](../../qa/v2.md). Сверка старых маршрутов вынесена в `scripts/check-refactor.py`, чтобы актуальный API мог развиваться независимо от исторического снимка.

## Состояние до приёмки V2

[Результаты и команды](../../qa/v1.md) · [История по этапам](../../../PROGRESS.md). Отметки ниже отражают выполненные проверки и функции. Формулировки команд и имена некоторых файлов в исходном плане отличаются от реализации. Этапы 1–2 сначала пройдены без Docker. После восстановления доступа финальная версия проверена в Compose. Перенос произвольных прежних данных и полная эквивалентность генерируемого Swagger отдельному YAML не подтверждены. Два сотрудника проверены на автомойке и в API.

## Global Constraints

- Этап 0. Предложение от 12.12.2026 в `feature/v1-scope-gstack-spec`. Владелец подтвердил план. Этапы 1–4 разрешены.
- Родительская задача [#12](https://github.com/Olzhas-KHusain/kezekAI/issues/12), [draft PR #14](https://github.com/Olzhas-KHusain/kezekAI/pull/14). Каждая пронумерованная задача ниже — отдельный проверяемый шаг и коммит. До начала проверить актуальность и метку Issue, для отдельной новой задачи сначала открыть тематический Issue и добавить его номер к `Refs #12`.
- Интерфейс на русском от 360 px. `Asia/Almaty` (UTC+5). Только customer, employee, admin. Один сотрудник, оба графика, длительность с дополнениями, буфер услуги по умолчанию 0 минут. Применять booking-rules, role-access и status-flow.
- Только онлайн. Оплата, повторы записей, AI-рекомендации, группы, бригады и аренда исключены. Telegram опционален. Нет реальных адресов, секретов или данных клиентов в репозитории.
- Порядок каждого шага изменения поведения — написать тест, запустить до реализации и проверить ожидаемую причину отказа, реализовать минимум, повторить тот же тест и пройти регрессию. Для чистого рефакторинга тесты зелёные до и после. Использовать tdd для правил бронирования, ролей и переходов.
- После каждого шага проверить `git diff --cached --check` перед коммитом и отправить `git push origin HEAD:feature/v1-scope-gstack-spec`. В конце этапа с verification-before-completion записать команды, результаты, пропуски, проблемы и ссылки в PROGRESS.md и PR. Не закрывать Issue без проверенных критериев.

## Review Focus

1. Браузер получил ответ о старых дополнениях позже нового — оставить актуальную сумму и время (3.6).
2. Буфер заканчивается ровно на границе смены или минутой позже — разрешить только первый вариант (3.5).
3. Изменение прайса между выбором и отправкой — запросить новое подтверждение без записи по скрытой цене (3.6).
4. Назначение сменилось, а бывший исполнитель открыл старую карточку — запретить чтение и изменение (3.8).
5. Клиент отменяет, когда сотрудник начинает работу — зафиксировать один согласованный результат (3.9).

---

## Карта файлов и проверок

Относительные пути от корня. `B` = `backend/app`, `F` = `frontend/src`, `T` = `backend/tests`. Роутеры в `B/api`, общие формы и состояния в `F/components`, страницы в `F/features`. Новые DTO соответствуют одноимённым schemas из OpenAPI. Основные таблицы и ограничения описаны в DATA_MODEL.md.

Для этапов 2–4 ниже **API(имя)** означает `docker compose run --rm api python -m pytest -q tests/test_имя.py` с подстановкой имени. **WEB** — `npm --prefix frontend run typecheck` и `npm --prefix frontend run build`. **E2E(имя)** — `npm --prefix frontend run e2e -- e2e/имя.spec.ts`. Добавить эти команды и тестовую БД в 1.2. Команды проходят при коде 0 и выполнении целевых тестов без пропуска. В конце этапа выполнить полный набор доступных проверок. Дальше указаны будущие результаты, которые предстоит подтвердить.

## Этап 1. Воспроизвести текущий каркас

### 1.1. Чистый запуск в Compose
- [x] С systematic-debugging проверить `docker info`, `docker compose config --quiet` и занятость 5173, 8000 и 5432. Сохранить локальное превью и данные. Использовать отдельный проект Compose и при необходимости переопределить порты, API URL и CORS. Не останавливать чужие сервисы.
- [x] Запустить `docker compose up --build -d`, `docker compose ps` и `docker compose logs --tail 100 api`. При сбое изолировать первую причину. Проверить известный отказ `FastAPI(..., openapi_version=...)` при 0.168.0 и содержимое контекста сборки web. Отдельный коммит на воспроизведённый дефект в `backend/pyproject.toml`, `B/main.py`, `frontend/Dockerfile` или `compose.yaml` по факту.
- [x] Повторить чистую сборку. Проверить `Invoke-RestMethod http://localhost:8000/health` → `status=ok` и загрузку `/book/{slug}` после seed. Сохранить команды и фактические порты в README.md. Коммит `fix: reproduce and stabilize Compose startup (Refs #12)`.

### 1.2. Зафиксировать исходное поведение
- [x] Подготовить `backend/pyproject.toml`, `backend/Dockerfile`, `T/conftest.py`, `frontend/package.json`, `frontend/playwright.config.ts`. Тестовый запуск должен видеть tests внутри контейнера и отдельную PostgreSQL. Защитить фикстуры от подключения к рабочей базе. Добавить Playwright и команду e2e.
- [x] Выполнить `docker compose run --rm api python -m app.seed_demo` с локальными переменными. В `T/test_baseline.py` и `frontend/e2e/baseline.spec.ts` провести клиента через вход, заявку, подтверждение админом, старт и завершение сотрудником. Проверить `assert booking.status == "completed"` и одно задание. Регистрация бизнеса на этом этапе отсутствует, указать это явно.
- [x] API(baseline), WEB и E2E(baseline). Записать несовпадения с целевой версией отдельно от дефектов каркаса. До перехода к 2 получить проверяемый исходный сценарий. Коммит `test: capture current booking lifecycle (Refs #12)`.

## Этап 2. Разделить большие файлы без изменения поведения

### 2.1. API
- [x] API(baseline). В `T/test_routes.py` зафиксировать реальные методы, пути, статусы и формы ответов каркаса, включая временные рекомендации. Сравнить экспорт FastAPI до и после переноса.
- [x] Вынести в `B/api/{auth,public,bookings,admin,employee}.py` по `router: APIRouter`, зависимости в `B/api/deps.py`, отправку в `B/integrations/telegram.py`. В `B/main.py` оставить создание приложения, middleware, startup, health и подключение роутеров.
- [x] API(routes), API(baseline), E2E(baseline). Ожидается неизменный набор операций и эффектов. Коммит `refactor: split FastAPI routes (Refs #12)`.

### 2.2. Интерфейс
- [x] Снять исходные состояния страниц через E2E(baseline). Вынести `Workspace.tsx`, `features/auth/AuthForm.tsx`, `features/public/PublicBooking.tsx`, `features/admin/AdminPage.tsx`, `features/employee/EmployeePage.tsx` и `features/customer/CustomerPage.tsx` под F. Общие Brand, Empty, StatusPill и BookingRow перенести в `F/components/`.
- [x] Сохранить URL, классы CSS, тексты, вложенность форм, запросы и обработчики. `F/App.tsx` выбирает публичную страницу или Workspace. Сравнить WEB и E2E(baseline) с исходным состоянием. Коммит `refactor: isolate screens by role (Refs #12)`.

## Этап 3. Добавлять по одной возможности

### 3.1. Миграции
- [x] `T/test_migrations.py`, API(migrations). Проверить `assert "ex_booking_employee_time_overlap" in constraints` на чистой БД и сохранность исходной брони при обновлении копии каркаса.
- [x] Ввести `backend/alembic.ini`, `backend/migrations/env.py` и начальную ревизию схемы. Заменять create_all на `alembic upgrade head` только после проверки пустой и существующей схемы. Добавлять миграцию к каждому следующему изменению `B/models.py`. Не заполнять старые цены и квалификации догадками.
- [x] Повторить API(migrations) и API(baseline). Коммит `feat: version PostgreSQL schema (Refs #12)`.

### 3.2. Владелец и профиль (A1, A2)
- [x] `T/test_owner.py`, API(owner). Повтор email/slug → 409 без второго бизнеса, обычная регистрация с ролью → 422, чужое управление → 403/404. `assert owner.role == "admin"`.
- [x] `B/onboarding.py`, `B/api/auth.py` и `B/api/admin.py`. `register_owner(db: Session, data: OwnerInput) -> SessionView` создаёт одну транзакцию регистрации. Добавить профиль, режим, график и черновик бизнеса. В `F/features/onboarding/Setup.tsx` реализовать шаг 1 и возврат к настройке после входа.
- [x] API(owner), WEB. Коммит `feat: register owner and scoped business (Refs #12)`.

### 3.3. Каталог, дополнения и шаблоны (A2, A3, C1)
- [x] `T/test_catalog.py`, API(catalog). `assert (quote.total_price_kzt, quote.duration_minutes) == (15000, 120)` для 12000/90 + 3000/30. Проверить без дополнений, повторы ID, чужие ID и арифметику при изменении прайса.
- [x] `B/catalog.py` реализует `quote(db: Session, business_id: UUID, service_id: UUID, addon_ids: list[UUID]) -> Quote`. В `B/templates.py` хранить три редактируемые конфигурации. Подключить шаблоны на шаге 1, каталог на шаге 2 и `F/features/admin/Services.tsx`. Сверить `ServiceInput`, `AddonInput` и публичную выдачу. Проверить независимость копий шаблона.
- [x] API(catalog), WEB. Коммит `feat: price services and optional extras from templates (Refs #12)`.

### 3.4. Команда, графики и публикация (A2–A3)
- [x] `T/test_team.py`, API(team). Чужой сотрудник или услуга → 404, повтор дня → 422. `assert draft.status_code == 404` для публичной ссылки до публикации.
- [x] `B/api/admin.py`, `B/onboarding.py`, `F/features/admin/Team.tsx` и Setup. Добавить `set_employee_services(db, business, employee, service_ids) -> TeamMember`, шаг 3 и публикацию после проверки адреса, каталога и пересекающихся смен подходящего сотрудника. Скопированная ссылка открывает именно этот бизнес.
- [x] API(team), WEB. Коммит `feat: configure staff eligibility and publish booking link (Refs #12)`.

### 3.5. Свободные слоты (C2)
- [x] `T/test_slots.py`, API(slots). Для 90 + 30 минут с буфером 15 при старте 10:00 проверить `assert fits("12:15") and not fits("12:14")` для каждого графика. Покрыть прошлое, отсутствие смены или квалификации, два исполнителя с одним стартом, выход за полночь и отсутствие свободных мест.
- [x] `B/booking.py`, `B/api/public.py`. `available_slots(db, business, quote, day) -> AvailabilityResult` возвращает расчёт и уникальные времена. Обновить `F/features/public/PublicBooking.tsx`. Синхронно убрать старые рекомендации из API, настроек, UI и тестовых ожиданий. Ввести выбор без employee_user_id в коде расчёта. Переключить публичное API и форму вместе с отправкой в 3.6, чтобы прежняя форма не потеряла обязательное поле посреди миграции.
- [x] API(slots), WEB. Коммит `feat: show distinct qualified booking times (Refs #12)`.

### 3.6. Создание, снимок и адрес (C1–C4)
- [x] `T/test_reserve.py`, API(reserve). На независимых соединениях и с барьером `assert sorted(codes) == [201, 409]` для одного подходящего сотрудника. При двух ожидаются две разные резервации. Проверить неверный адрес, подмену цены, устаревший расчёт, сохранность снимка и один результат для двух повторов ключа.
- [x] Подключить новый формат слотов и `CreateBookingInput` одновременно. `B/booking.py`, `B/api/bookings.py`. `reserve(db, customer, data: CreateBookingInput, key: str) -> Booking`. Применить порядок блокировок ARCHITECTURE.md. Отдельно проверить конфликт с буфером и старт ровно после буфера.
- [x] `F/features/public/PublicBooking.tsx` и `F/features/customer/CustomerPage.tsx`. Четыре шага, адрес по режиму, вход без потери выбора, «Ожидает подтверждения», «Мои записи». В `frontend/e2e/checkout.spec.ts` задержать первый ответ, поменять дополнения, вернуть старый ответ последним. На экране актуальная сумма. При 409 перечитать и запросить подтверждение.
- [x] API(reserve), E2E(checkout), WEB. Коммит `feat: reserve one employee and snapshot checkout (Refs #12)`.

### 3.7. Подтверждение и календарь (A4)
- [x] `T/test_confirm.py`, API(confirm). `assert job_count == 1` при двух подтверждениях. Проверить единственный эффект, сохранение резерва, выбор другого свободного и отказ при чужом ID. Проверить отсутствие отправки при ненастроенном Telegram.
- [x] `B/workflow.py`, `B/api/admin.py`, `B/integrations/telegram.py`. `confirm(db, admin, booking_id, employee_user_id, key) -> AdminBooking`. В `F/features/admin/Bookings.tsx` и `Calendar.tsx` связать список, календарь и карточку с выбором кандидатов. Убрать автоматический выбор первого участника команды.
- [x] API(confirm), WEB. Коммит `feat: confirm bookings from the business calendar (Refs #12)`.

### 3.8. Замена исполнителя (A4, E1)
- [x] `T/test_reassign.py`, API(reassign). `assert before.job_id == after.job_id`. Старый исполнитель не видит задания и получает 404 при изменении. Новый видит его. Занятый кандидат и начатая работа → 409 без потери прежнего резерва.
- [x] `B/booking.py`, `B/workflow.py`, `F/features/admin/Bookings.tsx`. `reassign(db, admin, booking_id, employee_user_id, key) -> AdminBooking` меняет резерв и назначение одной транзакцией. Проверить конкуренцию с бронированием и началом.
- [x] API(reassign), WEB. Коммит `feat: move an assigned job without losing the reservation (Refs #12)`.

### 3.9. Отмена, исполнение и роли (C4, E1–E2)
- [x] `T/test_workflow.py` и `T/test_access.py`, API(workflow), API(access). Параметризовать все разрешённые и запрещённые пары статусов из SPEC, роли, терминальные и повторные действия. Гонка отмены и старта даёт только `(cancelled,cancelled)` или `(confirmed,in_progress)`. После отмены слот свободен. Завершение задания завершает бронь один раз.
- [x] Проверить без сессии каждый защищённый метод, чужие списки, ID и мутации от двух клиентов, сотрудников и бизнесов, подставленные actor/tenant, повтор ключа с отличающимся телом. `assert foreign_address not in response.text`. Результаты — 401/403/404/409/422 согласно контракту.
- [x] `B/workflow.py`, `B/api/{bookings,employee,admin}.py`. `cancel(db, actor, booking_id, key) -> Booking` и `advance(db, employee, job_id, status, key) -> Job`. В `F/features/employee/EmployeePage.tsx` показывать свои задания за сегодня, адрес и разрешённое действие. На клиентской и админской страницах синхронизировать разрешённую отмену. Удалить регистрацию кэша из `F/main.tsx` и хранение заданий. В `frontend/public/sw.js` предусмотреть очистку старого кэша KezekAI и снятие регистрации без удаления чужих данных.
- [x] API(workflow), API(access), E2E(baseline) с актуальными формами и прежним итогом, WEB. Проверить отсутствие данных прошлого пользователя после смены сессии. Коммит `feat: enforce atomic cancellation and assigned job lifecycle (Refs #12)`.

### 3.10. Согласовать контракт и реализацию
- [x] `T/test_contract.py`, API(contract). Сравнить 30 операций `/api/v1`, схемы запросов, примеры ответов и ошибки, включая 422 и поля start_at/end_at. Проверить, что искусственное изменение поля ломает тест. Включить доступ к openapi.yaml в тестовом контейнере.
- [x] `npm --prefix frontend run typegen`. Подключить `F/api/generated.d.ts` через `F/api.ts` вместо ручного дублирования. По мере изменения API в 3.2–3.9 сверять изменённые маршруты сразу. В `.github/workflows/contract.yml` добавить генерацию, `git diff --exit-code -- frontend/src/api/generated.d.ts`, тесты миграций и API, WEB.
- [x] Запустить `docker compose run --rm api python -m pytest -q`, генерацию повторно без разницы, WEB. Коммит `test: enforce contract and migration parity (Refs #12)`.

## Этап 4. Дизайн и браузерная приёмка

### 4.1. Мобильный интерфейс
- [x] С frontend-design осмотреть экраны при 360 px и на десктопе. `frontend/e2e/layout.spec.ts` и E2E(layout). Проверить `scrollWidth <= clientWidth`, длинные названия, русские даты, клавиатуру, фокус и доступное основное действие.
- [x] В `F/styles.css`, `F/components/` и `F/features/` сохранить зелёную палитру, сделать пошаговые формы, мобильный список по дням вместо широкого календаря. Реальные числа, загрузка, отсутствие данных, разрыв сети, повтор запроса, ошибки полей и успех. Удалить декоративные кнопки без действия.
- [x] WEB, E2E(layout). Коммит `style: make booking and workspaces usable from 360px (Refs #12)`.

### 4.2. Два полных прохода
- [x] В `B/seed_demo.py` и `frontend/e2e/journey.spec.ts` использовать синтетические казахские имена и локальные даты. С webapp-testing пройти без заранее созданного владельца A1–E2 из PRD на клининге и барбершопе при 360 и 1280 px. Отдельные сессии для ролей. Проверить шаблон автомойки при регистрации.
- [x] Сравнить 15 000 ₸, окончание 12:00 и занятость до 12:15 у клининга. Для барбершопа проверить 5 000 ₸, 45 минут, адрес заведения и два параллельных мастера. После перезагрузки всех сессий запись и задание completed. Дополнительной заявкой проверить отмену и повторное появление времени.
- [x] E2E(journey), `npm --prefix frontend run e2e`, полный pytest, WEB, typegen и проверка чистой генерации. Зафиксировать реальные версии, команды, обезличенные скриншоты и оставшиеся ошибки в `docs/qa/v1.md` и PROGRESS.md. Коммит `test: verify two V1 business journeys in browsers (Refs #12)`.
- [x] Сверить опубликованную ветку с локальным HEAD и критерии каждого Issue. Описать отдельно непроверенные сервисы, вопросы, риски курса и фактическое состояние PR.
