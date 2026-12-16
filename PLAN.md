# План KezekAI

[Подробный план V1 и проверки по шагам](docs/superpowers/plans/2026-12-12-kezekai-booking-v1.md) · [Решения и вопросы](docs/OPEN_QUESTIONS.md) · [Прогресс](PROGRESS.md)

## Текущая версия от 12 декабря 2026

[Issue #12](https://github.com/Olzhas-KHusain/kezekAI/issues/12) · [PR #14](https://github.com/Olzhas-KHusain/kezekAI/pull/14) · `feature/v1-scope-gstack-spec`. Редакция 2 заменяет прежний план запуска с рекомендациями и автономным режимом. Владелец одобрил план после этапа 0. [Результаты проверок](docs/qa/v1.md).

| Этап | Что сделать | Условие перехода |
|---|---|---|
| 0. Спецификация | Описать путь от регистрации до выполнения, согласовать правила, модель, OpenAPI и шаги | Документы и контракт проверены, владелец одобрил план |
| 1. Текущий проект | Поднять Compose, локализовать ошибки, зафиксировать текущий сценарий с демобизнесом | Воспроизводимый запуск и исходные проверки либо отчёт о блокировке |
| 2. Модули | Разделить FastAPI и React по областям ответственности | Исходный API и поведение в браузере сохранены |
| 3. Функции | Миграции, регистрация и три шага настройки, каталог, команда, свободное время, резерв, подтверждение, замена, отмена, выполнение | Серверные тесты на PostgreSQL, включая конкуренцию, изоляцию и повторы. Контракт совпадает с приложением |
| 4. Интерфейс | Русские экраны от 360 px и браузерные сценарии клининга и барбершопа | Обе цепочки пройдены с чистой регистрации. Приложены фактические результаты |

План описывает локальную V1. Интервью, интеграции по заданию, инфраструктура и защита остаются отдельными обязательствами команды. [Issue #10](https://github.com/Olzhas-KHusain/kezekAI/issues/10) отслеживает валидацию. Ниже сохранено распределение задач команды и исходная программа курса. Нумерация её фаз независима от этапов V1.

## Four-person ownership

| Owner / role | Workstream and deliverables |
|---|---|
| User — Full-Stack & AI Agent Lead | gstack review artifacts, PRD/architecture/data model/OpenAPI, FastAPI + PostgreSQL + React/TypeScript vertical slice, typed API client, and later phone text/voice → labeled GitHub issue → isolated Codex worktree workflow. |
| Teammate 2 — Platform, SRE & Load Lead | [Issue #13](https://github.com/Olzhas-KHusain/kezekAI/issues/13); domain purchase by teammate; VPS/Terraform/k3s/DNS/HTTPS/dev environment, deployment, observability, and load evidence. Do not make purchases on their behalf. |
| Teammate 3 — Product & Growth Lead | Existing Issue #4; competitor screenshots/research, Mom Test script, interviews in Almaty/Kaskelen, anonymized interview log and validation synthesis. The team may run discovery in parallel; implementation is not waiting on it per owner decision. |
| Teammate 4 — QA, Skills & Presentation Lead | [Issue #1](https://github.com/Olzhas-KHusain/kezekAI/issues/1); 10+ approved GitHub-sourced skills, source/license/version tracking, QA evidence, and defense presentation. |

Use separate focused issues/PRs for independently reviewable work. Owner names/handles for teammates 2–4 are not provided; issues should not be assigned to guessed accounts.

## Deadline and course deviation

Deadline is 17 Dec 2026, 23:59 `Asia/Almaty` (UTC+5). The owner confirmed zero interviews and instructed the team to proceed without them. Because requirements call for 15 interviews before coding and a seven-day walking skeleton, starting on 12 Dec cannot satisfy both gates by this cutoff. Product & Growth should continue the discovery tasks, and the owner/team should immediately disclose the deviation to the instructor and request an explicit interpretation/exception. Do not claim course compliance, verified demand, or a full seven-day build without evidence.

## Phase 0 — Repository and team setup

- Confirm team size and each member's primary ownership.
- Create GitHub labels, issue templates, and PR conventions before feature work.
- Ensure every project change has an appropriately labeled issue and linked PR/commit (`Closes #N` or `Refs #N`).
- Keep this documentation current; add stack-specific setup once the stack is selected.
- Store approved project skills in `.agents/skills/<skill-name>/`; keep upstream source and revision data in `skills-lock.json` where applicable, and record actual use in `PROGRESS.md` and linked issues/PRs.

**Exit condition:** team ownership and issue workflow are clear; repository contains no secrets.

## Phase 1 — Select and validate a beachhead segment

- Compare three relevant products, including ConvertLabs, by audience, workflow, pricing, onboarding, and gaps.
- Choose one service-business segment the team can reach directly (for example, independent repair services, pet-care providers, or small appointment-based businesses).
- Define explicit pivot/kill criteria.
- Run the course-required structured product review workflow before application coding.
- Conduct at least 15 genuine interviews using past behavior and real examples; document anonymized notes and synthesis.
- Complete at least three AI-era demand/WTP validation methods and preserve evidence.
- Validate a narrow first workflow and document what changed based on evidence.

**Exit condition:** evidence-backed target user, problem statement, MVP, and validation artifacts in `docs/product/`.

## Phase 2 — Specify and design the first vertical slice

- Write the PRD, architecture, data model, acceptance criteria, and ADRs.
- Define OpenAPI 3.1 as the frontend/backend contract and establish schema-drift checks.
- Create repository agent instructions and a bounded implementation/verification loop.
- Define authorization, tenant boundaries, error cases, and integration contracts.

**Exit condition:** implementation-ready specification and reviewable architecture decisions.

## Phase 3 — Build and release the walking skeleton

- Select and document the stack.
- Implement the single highest-value user flow end to end.
- Connect at least three meaningful external APIs with timeouts, retries, graceful failure, and deterministic test doubles.
- Add unit, integration, contract, and browser E2E verification as appropriate.
- Deploy an early version to a development environment and test it with real target users.

**Exit condition:** the selected user can complete the core workflow in a deployed build.

## Phase 4 — AI-native engineering workflow

- Keep approved open-source and custom skills under `.agents/skills/`; retain upstream source/revision data in `skills-lock.json` where applicable and record concrete usage evidence in `PROGRESS.md` and linked issues/PRs.
- Implement a state-persisted agent orchestrator with explicit stages, retry/cost limits, isolated branches, logs, QA, and human approval before production.
- Implement a phone text or voice request path through a labeled GitHub Issue to development deployment.
- Add read-only AI-assisted incident diagnosis connected to observability data and deploy history.

**Exit condition:** reproducible workflow traces and linked issue/PR/deployment evidence.

## Phase 5 — Production infrastructure and operations

- Provision infrastructure as code and deploy to the selected Kubernetes or approved equivalent platform.
- Configure the `.kz` domain, HTTPS, ingress/reverse proxy, security headers, rate limits, and separate development/production environments.
- Add container scanning, secrets management, CI/CD, readiness/liveness/startup probes, autoscaling, and safe rollback.
- Instrument traces, metrics, and structured logs; build RED/USE dashboards and phone alerts.
- Configure database connection pooling, backups, restoration drill, migrations, runbooks, and cost alerts.
- Conduct two controlled failure drills and document postmortem evidence.

**Exit condition:** production deployment and operational evidence are accessible and documented.

## Phase 6 — Load tests, product iteration, and defense

- Build a configurable realistic user-interaction simulator, not a health-endpoint-only benchmark.
- Run and report all required tiers: 1K, 5K, 10K, 25K, 50K, 75K, and 100K users. Record achieved results honestly, including limitations.
- Diagnose bottlenecks, make fixes, and provide before/after measurements.
- Reach the course targets for external users or pilot teams and record funnel/retention evidence.
- Document unit economics and at least three post-launch feedback-to-release cycles.
- Prepare the seven-minute presentation, one-feature demo, defense deck, and three grading summaries.
- Audit the full Git history for secrets and ensure all counted changes are linked to issues and completed before the course cutoff.

**Exit condition:** complete repository checklist, public repo link submitted as a `.txt` file, and defense materials ready.


## Следующий выпуск · задача №16

Владелец запросил подготовку к полноценному использованию и оплату через API. 15.12.2026 владелец выбрал Telegram основным каналом уведомлений (Issue #70), WhatsApp остаётся необязательным адаптером. [Текущее подключение и условия запуска](docs/deployment/integrations.md). Согласован Freedom Pay с отдельным кабинетом каждого заведения. Клиент платит заведению до подтверждения админом. Для каждой услуги доступны без онлайн-оплаты, полная стоимость с дополнениями или фиксированная предоплата. Без требуемой оплаты подтверждение запрещено. Автоматических возвратов нет. Kaspi отложен до подключения API. Реализация платежей добавлена (#24), живой провайдер не проверялся. Также реализованы 2GIS, Telegram, ранний перенос (#107) и Resend (#111, живая отправка ждёт подтверждения домена).
