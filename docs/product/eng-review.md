Актуальный [отчёт Codex CLI для V2](gstack-v2/eng-review.md).

# Engineering Review — KezekAI V1

> Архив первой редакции. Прежние решения о составе V1, рекомендациях, офлайн-режиме и роли Telegram заменены [редакцией 2](../../SPEC.md). История проверок сохранена.

**Review provenance:** Written review applying vendored gstack `/plan-eng-review` guidance and the project's `booking-rules`, `role-access`, and `status-flow` skills (gstack source v1.110.3.0). The slash command was not run by the current runtime. See `gstack-run.md`.

## Approved baseline

FastAPI + PostgreSQL + React/TypeScript with OpenAPI 3.1 as the contract, one modular monolith, local Docker Compose, and a responsive web client. Use an HttpOnly signed session cookie. Do not trust client-supplied business, user, or employee IDs as authority.

## Required consistency and access rules

- A PostgreSQL exclusion constraint must prevent overlap per employee over service interval plus buffer, including concurrent inserts. Recheck business and employee hours at write time.
- Service duration is required; buffer is service-specific and defaults to 0. Reject past and out-of-hours slots in `Asia/Almaty`.
- Cancellation releases a slot once. Booking confirmation and job assignment should be committed together. External notification is after commit and must not roll back a valid booking.
- Customer reads/cancels only own bookings; employee reads/updates assigned jobs only; admin only records for its tenant. Scope lists and nested resource IDs.
- Use only the approved booking/job transitions. Repeat requests cannot duplicate transitions or side effects.
- Offline employee reads are user-scoped and timestamped. No offline writes are replayed.

## Integration boundary

External calendar sync, Maps APIs, Telegram, and AI providers are not selected. The UI includes an internal booking calendar and a Google Maps directions link from an address; these do not claim provider API synchronization. Telegram has an outbox and optional send code requiring bot/chat credentials; delivery retries/worker and operations UI are still incomplete. Recommendation is labeled `deterministic_fallback`, not AI.

## Build gaps before calling this a complete V1

- Add and execute server-side foreign-access, booking conflict/race, cancellation, boundary, idempotency, and transition checks.
- Add Alembic migrations; current `create_all` startup is only a local scaffold, not the production migration strategy.
- Generate the TypeScript client from `openapi.yaml`, and verify schema/client drift.
- Exercise Compose startup and real browser workflows; automated acceptance checks have not been run in this branch.
- Add booking reschedule UI/API only if it remains in the approved acceptance scope; the current customer flow can cancel and create a new booking.
- Finish calendar/maps provider adapters and Telegram delivery retry path after provider selection.
- Add account recovery/verification and production cookie/CORS settings before hosted use.

## Test and release evidence

The checks listed above are requirements, not passed results. The React production build and OpenAPI TypeScript generation passed on 2026-12-12; automated acceptance tests, backend runtime, Compose startup, browser workflow, and deployment have not been executed.
