# Project Progress

**Last updated:** 2026-12-12 (Asia/Almaty)  
**Active issue:** [#12 — V1 scope and public-booking vertical slice](https://github.com/Olzhas-KHusain/kezekAI/issues/12)  
**Working branch:** `feature/v1-scope-gstack-spec`  
**Deadline:** 2026-12-17 23:59 Asia/Almaty (UTC+5)

## Current phase

Approved product direction and first implementation scaffold. The application is being built in a clean repository clone on a feature branch. Production domain/hosted database and provider credentials remain pending.

## Owner decisions recorded

- Product direction is universal, not tied to cleaning or another one industry.
- No interviews have been conducted. Owner instructed work to proceed without waiting; count remains 0 and is not presented as demand evidence.
- Team size four with owners/tasks in `PLAN.md`.
- Stack: FastAPI, PostgreSQL, React/TypeScript, OpenAPI 3.1; local database through Docker Compose.
- Russian UI, required login, no guest booking.
- Calendar, maps, Telegram notifications are initial needs; providers and credentials pending.
- Visual + modular-monolith proposal approved.
- `Asia/Almaty` (UTC+5), three roles, service duration/buffer defaults, and status transitions follow the three custom project skills.
- Employee offline mode is a potentially stale read-only cache.
- Hosted domain/database details later.

## Completed in this branch

- Published the initial scaffold in [commit e2e148a](https://github.com/Olzhas-KHusain/kezekAI/commit/e2e148a22f258e6098940dab2e739211405c81bc) and opened [draft PR #14](https://github.com/Olzhas-KHusain/kezekAI/pull/14) for #12.
- Aligned weekly schedule labels with Python weekday numbers (Monday = 0, Sunday = 6). The frontend production build passed again with `npm --prefix frontend run build`.
- Updated the PostgreSQL exclusion expression to use UTC timestamps before buffer arithmetic. Creation on a fresh database and concurrent requests remain unverified.
- The login page rendered in the local Vite preview. Sign-in and booking against a running API remain unverified.

- Created GitHub Issue #12 with scope, owner decisions, execution acceptance criteria, and course deviations.
- Created GitHub Issue #13 for the Platform/SRE/Load workstream; purchase tasks remain assigned to the teammate, with no guessed GitHub handle.
- Updated README, SPEC, PLAN, AGENTS, and open-question log to the owner decisions.
- Added PRD, architecture, data model, OpenAPI 3.1 contract, Mom Test script and empty interview-log template.
- Added FastAPI/PostgreSQL backend structure for signup/login cookie, public business/catalog, slot listing and deterministic fallback recommendations, booking requests, admin service/team/hours, confirmation/cancellation, employee job status, notification outbox and integration-state endpoint.
- Added React/TypeScript responsive interface for sign-in, public booking, admin overview/records/calendar/business and employee hours/services/team/integrations, customer bookings, and employee tasks.
- Added admin weekly-hours editor for the business and each employee, and external map directions links from saved business addresses.
- Added local PostgreSQL/API/web Docker Compose shape, synthetic demo seeding, service-worker shell cache, and per-employee read-only cached job snapshot.
- Read and applied the project skills for booking rules, role access, and status flow. Implementation covers basic boundaries, but tests and review are outstanding.
- Copied the 20 owner-approved upstream skill directories and three custom project skills into `.agents/skills/`; `docs/agents/SKILLS_INVENTORY.md` records unresolved upstream provenance. Vendored the complete gstack source snapshot.
- Installed frontend dependencies, produced a successful production build (`npm run build`), and generated `frontend/src/api/generated.d.ts` from `openapi.yaml` (`npm run typegen`). No backend runtime or automated acceptance tests were run.

## Not yet verified or complete

- Automated acceptance tests, backend execution, local Docker run, and end-to-end browser flow have not been executed in this branch. Docker Desktop's Linux engine is unavailable (`docker ps` cannot connect to `dockerDesktopLinuxEngine`); the frontend production build and type generation did pass.
- No Alembic migration history yet; current startup table creation is for the early local scaffold only.
- No actual AI provider; recommendations are explicitly labeled deterministic fallback.
- Telegram sends only when bot/chat credentials are configured; otherwise outbox remains pending. No delivery worker/retry UI yet.
- Internal seven-day booking calendar and address-to-Google-Maps directions link exist in the UI. Google Calendar sync and Maps APIs remain unchosen and unconnected.
- No real customer interviews, demand tests, pilot, real API account, production deployment, or load/security evidence.
- gstack source is present as a complete checkout snapshot at v1.110.3.0 / commit `dcd1627d952db2312b8102c971fa62ad8815a705`. Official setup failed because Git Bash could not initialize its private named object (`NtCreateDirectoryObject(...): 0xC0000022`); Bun is also unavailable. No slash command is claimed as executed. See `docs/product/gstack-run.md`.
- 20 owner-approved upstream skills and three custom project skills have been copied. Source URL/revision/license verification is still pending for most upstream copies; keep Issue #1 open.
- Teammate workstreams reference existing research Issue #4, skills Issue #1, and platform Issue #13.

## Evidence policy

Progress describes files/code actually present, not acceptance. Record exact commands and outcomes when checks are run. Never invent interview, API connection, deployment, load, security, or revenue evidence. Do not close #10 or #12 until each relevant acceptance criterion is evidenced.
