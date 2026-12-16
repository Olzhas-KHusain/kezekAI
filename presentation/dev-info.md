# KezekAI — Part 2: AI-Native Development

## 1. Архитектура и стек

- Backend: Python 3.12, FastAPI, SQLAlchemy, Alembic, PostgreSQL 17.
- Frontend: React 18, TypeScript, Vite, nginx.
- API: OpenAPI 3.1, генерация типов frontend и проверка расхождений.
- QA: pytest, Playwright, TypeScript, GitHub Actions.
- Infrastructure: Docker Compose, Hetzner, k3s, Traefik.

Универсальный V1 выбран владельцем до интервью; рыночная валидация отсутствует.
Модульный монолит: API, бизнес-логика, модели данных и workers.
Сервер определяет цену, длительность и исполнителя.
PostgreSQL exclusion constraint запрещает пересечение requested/confirmed
записей одного сотрудника с учётом буфера услуги.
Снимки заказов сохраняют исторические цены и длительность.
Уведомления используют transactional outbox.
Telegram — основной канал (Issue #70, merged PR #73).
WhatsApp опционален; живая доставка требует активации.
Время хранится в UTC, отображается в Asia/Almaty.

## 2. AI-Native Development Process

GitHub Issue → Specification → Skills → Feature Branch →
Implementation → Automated QA → Code Review → PR → CI/CD.

- Context Engineering: AGENTS.md, SPEC.md, PLAN.md.
- Specification: docs/specs/, openapi.yaml, acceptance criteria.
- Loop Engineering: TDD, bounded retries, verification.
- Graph Engineering: отдельный Orchestrator в PR #46.

## 3. Skills Ecosystem — Section 2.2

| Показатель | Результат |
|---|---|
| Внешние Skills с проверенным происхождением | 19 |
| Проверенные upstream-файлы | 87 |
| Документированные случаи использования | 11 |
| Custom Skills | 3 |

Custom Skills: booking-rules, role-access, status-flow.
Из 11 записей использования 7 исторические и 4 непосредственно проверенные.
Полное подтверждение использования остальных Skills отсутствует.

Evidence: [Issue #1](https://github.com/Olzhas-KHusain/kezekAI/issues/1),
[PR #66](https://github.com/Olzhas-KHusain/kezekAI/pull/66).

## 4. Orchestrator — Section 2.3

Intake → PM → Architect → Developer → QA/Security.
QA failure → bounded repair или human escalation.

- Durable state и execution trace в PostgreSQL.
- Валидация заявок, уточнения и восстановление после остановки.
- Изолированные локальные candidate trees.
- Ограничения повторов, времени и симулированного бюджета.
- 64/64 локальных тестов, включая integration tests.

Режим fixture-only: реальные вызовы coding agents,
автоматическая публикация PR и DEV deployment не реализованы.
Token/cost values симулированы. Lease и settlement durability
остаются открытыми ограничениями Stage 2.

Evidence: [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9),
[PR #46](https://github.com/Olzhas-KHusain/kezekAI/pull/46).

## 5. Mobile Text-to-Dev — Section 2.4

Physical phone → GitHub Issue → Manual Snapshot → Local Intake →
Validation → Human Approval → Simulated PM/Dev/QA.

- Issue #81 создан с физического телефона.
- Метка phone-triggered, три скриншота и JSON-отчёт.
- SHA-256 digest связывает одобрение с точным ручным snapshot.
- 7/7 локальных тестов.
- Контракт интеграции документирован; стоимость симулирована.

Автоматический handoff, реальная разработка, DEV deployment
и ответ на телефон с preview URL не реализованы.

Evidence: [Issue #76](https://github.com/Olzhas-KHusain/kezekAI/issues/76),
[Phone Issue #81](https://github.com/Olzhas-KHusain/kezekAI/issues/81),
[PR #85](https://github.com/Olzhas-KHusain/kezekAI/pull/85).

## 6. AI On-Call Responder — Section 2.4

Alertmanager → Read-only Responder → Diagnostics → Telegram.

- Диагностика на основе Kubernetes и observability-данных.
- Проверены обработка ошибок, fallback и минимизация данных.
- Исправлены три ошибки обработки некорректных ответов.
- 21/21 тестов с mock-провайдерами; PR #74 merged.
- Deployment Context: 18/18 тестов на синтетических Git-данных.

Есть исторический Telegram-алерт; live delivery PR #74 не проверена.
Офлайн-прототип сравнивает SHA и число изменённых файлов.
Реальный Git diff и deployment history не подключены.
Live AI-диагностика и точность рекомендаций не подтверждены.

Evidence: [Issue #30](https://github.com/Olzhas-KHusain/kezekAI/issues/30),
[Issue #72](https://github.com/Olzhas-KHusain/kezekAI/issues/72),
[PR #74](https://github.com/Olzhas-KHusain/kezekAI/pull/74),
[Issue #115](https://github.com/Olzhas-KHusain/kezekAI/issues/115), [PR #123](https://github.com/Olzhas-KHusain/kezekAI/pull/123).

## 7. Verification Summary — 16.12.2026

| Component | Local tests | PR | CI |
|---|---:|---|---|
| Orchestrator | 64/64 | #46 | 2/2 |
| Skills audit | 19 skills verified | #66 | 2/2 |
| On-Call Responder | 21/21 | #74 | 2/2 |
| Mobile Intake | 7/7 | #85 | 2/2 |
| Deployment Context | 18/18 | #123 | 2/2 |
| Final Documentation | Docs only | #110 | 2/2 |
| Total | 110/110 tests | 6 PRs | 12/12 |

Результаты относятся к отдельным проверенным feature branches,
а не к единому интеграционному прогону приложения.

## 8. Status and limitations

Проверка 16.12.2026: CI 12/12 на опубликованных ревизиях.
PR #74 merged; остальные открыты, #46 остаётся Draft.
Одобрение команды и актуальная mergeability ожидаются.

Исходный baseline: 2731acd; синхронизация: 910a806.
Результаты открытых PR не считаются объединёнными или развёрнутыми.

Сведения об инфраструктуре и нагрузочных экспериментах:
[infra-info.md](infra-info.md).
Полное прохождение семи уровней нагрузки 1K–100K не подтверждено
данной сводкой. Последняя production-ревизия отдельно не проверялась.
