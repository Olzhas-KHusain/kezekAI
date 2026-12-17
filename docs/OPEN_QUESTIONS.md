# Open Questions and Owner Decisions

This log records decisions, evidence gaps, and interventions. Do not silently turn an unresolved item into a product fact. Each resolved answer below is recorded with the date and affected project documents.

## Open questions

| ID | Question / intervention | Why it matters | Owner / status |
|---|---|---|---|
| Q-01 | Which buyer and segment has validated demand for V1? | The product is universal by owner choice, but the course requires an evidence-backed segment before code. | Product & Growth; no segment validated; continue discovery |
| Q-02 | Complete the 15 interviews and three demand/WTP methods required by the assignment. | At implementation start the count was 0. The owner directed the team to proceed without them; this is a course-compliance gap. | Product & Growth; ongoing; never fabricate |
| Q-03 | What are teammates 2–4's GitHub handles and names for issue assignment? | Needed to assign issues to the correct accounts. | Team; unassigned until provided |
| Q-04 | Ask the instructor how to handle the course validation gate and seven-day walking-skeleton requirement given the confirmed 17 Dec 2026 deadline. | Starting implementation 12 Dec leaves less than seven days and no time for the required pre-code interview gate. | Owner/team; urgent external clarification |
| Q-05 | Which external calendar, maps, and optional Telegram bot providers should be enabled, and how should account recovery/verification work? | Needed to move optional provider integrations and account recovery from local/unconfigured to connected. | Owner/team; providers and secrets pending; local email/password sign-in is selected |
| Q-06 | Домен и сервер приобретены. Команда развернула kezekai.kz на Hetzner, k3s и PostgreSQL. | [PR №15](https://github.com/Olzhas-KHusain/kezekAI/pull/15) содержит манифесты и отчёт. | Решено для первой установки. Версия образов привязана к отдельному развёртыванию. |
| Q-07 | How should signup verification and account recovery work? | Account security and user recovery; email/SMS provider has not been selected. | Owner/team; keep local development provider-neutral |
| Q-08 | What product pricing/buyer model is supported by evidence? | No interviews or willingness-to-pay tests yet. | Product & Growth; evidence pending |

## Confirmed decisions (owner, 2026-12-12)

## Каталог услуг · Issue #18 (2026-12-14)

- Подтверждено: общий каталог опубликованных бизнесов, поиск, фиксированные категории, город из справочника, ручной выбор и геолокация, до выбора показывать весь Казахстан, существующий поток записи сохраняется.
- Подтверждены все 10 предложенных категорий и открытый источник городов. Реализован GeoNames snapshot; геолокация вычисляет ближайший пункт локально с подтверждением. Детали в `docs/plans/public-marketplace.md`.

- Product is universal across service and appointment-based businesses. This is not proof of shared needs or a validated market.
- Work proceeds without waiting for interviews; none have been conducted yet (count 0).
- Team size is four. Workstream assignments and responsibilities are in `PLAN.md`.
- Deadline: 17 December 2026, 23:59, `Asia/Almaty` (UTC+5).
- Stack: FastAPI, PostgreSQL, React/TypeScript, OpenAPI 3.1. Use Docker Compose for a local PostgreSQL database.
- UI language: Russian. Customer login is required; guest booking is not allowed.
- V1 includes sign-in, the internal calendar and a public business directions link. Telegram is optional. Integration providers/configuration are not yet known. Account login may be first-party and does not by itself satisfy the course requirement for three external APIs.
- Visual direction and modular monolith in the V1 proposal are approved.
- Superseded in revision 2. Remove offline snapshots and recommendations. Require a live connection.
- Owner registration creates a separate business. Templates supply configuration only. Server totals include add-ons. The full buffer must fit both schedules.
- Admin may change the reserved employee at confirmation and while assigned. Customer or admin cancellation of a confirmed booking must also cancel the assigned job. Starting work blocks both actions.
- Hosted domain/server/database information will arrive later and does not block local development.
- Existing role, booking, timezone, buffer, and status-transition decisions remain as defined by `.agents/skills/role-access/SKILL.md`, `.agents/skills/booking-rules/SKILL.md`, and `.agents/skills/status-flow/SKILL.md`.

## Решения из согласованного плана

| ID | Предложение для V1 | Статус |
|---|---|---|
| Q-09 | Цена услуги в целых ₸ от нуля. Дополнение добавляет положительные цену и минуты, выбирается один раз. Никакого списания денег. | Включено в согласованный план |
| Q-10 | При изменении суммы, длительности, адреса или буфера после показа клиенту вернуть 409 и заново показать условия. | Включено в согласованный план |

## Evidence and course constraints

The assignment calls for 15 real target-user interviews before application coding, three demand/WTP methods, a seven-day walking skeleton, three meaningful external API integrations, later production/load evidence, and a final defense. The owner authorized work before interviews, with interview count 0. Mark the discovery gate as not met until actual records are present. The confirmed deadline is only five calendar days after work begins, so the seven-day requirement cannot fit absent an earlier approved start. Report this to the instructor/team and document any response; do not claim an exception until one is received.

## Decision history

| Date | Decision | Owner | Updated references |
|---|---|---|---|
| 2026-12-12 | Universal product direction; proceed without interviews; four-person team; deadline 17 Dec 2026 Asia/Almaty; stack, language and auth confirmed. Initial offline and recommendation decisions superseded below. | Product owner | `SPEC.md`, `PLAN.md`, `README.md`, `docs/specs/`, Issue #12 |
| 2026-12-12 | Revision 2. Online-only booking through completion, one qualified employee, cancellation and reassignment only before work starts, buffer inside both shifts, optional Telegram. | Product owner | `SPEC.md`, `docs/specs/PRD.md`, project skills, #12 |


## Подключения для рабочего запуска · #16

- Оплата — решения записаны в [плане платежей](plans/payments.md), работа приостановлена по просьбе владельца 14.12.2026. Статус на 16.12.2026: 50/50 по оценке владельца, живой провайдер не проверен. Ранее согласованы 15 минут удержания, без автоматического возврата, фиксация поздней оплаты, депозит до базовой цены услуги. Freedom Pay merchant credentials потребуются при возобновлении. Kaspi отложен до API.
- WhatsApp — 16.12.2026 владелец решил не реализовывать WhatsApp к дедлайну 17.12.2026; адаптер в коде остаётся необязательным и не подключённым.
- Resend — 16.12.2026 владелец подтвердил получение тестового письма на `240103101@sdu.edu.kz`.
- Демоданные — определить ID существующих тестовых бизнесов и аккаунтов перед изменением рабочей базы.
- Развёртывание — сверить и перенести прежнюю базу PR №15 после резервного копирования. Публикация ветки не обновляет сервер.
