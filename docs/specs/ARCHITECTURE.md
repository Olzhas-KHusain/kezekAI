# KezekAI V1 — Architecture

**Decision status:** owner-approved stack and modular-monolith direction, 2026-12-12. Production domain, hosted database, and third-party providers are deferred.

## System shape

```mermaid
flowchart LR
  Customer[Customer browser] --> Web[React + TypeScript]
  Admin[Admin browser] --> Web
  Employee[Employee phone / cached read-only view] --> Web
  Web -->|Generated client| API[FastAPI REST / OpenAPI 3.1]
  API --> Identity[Identity and tenant access]
  API --> Catalog[Business, services and schedules]
  API --> Booking[Availability, booking and jobs]
  API --> Recommender[Recommendation service]
  API --> Adapters[Calendar / maps / Telegram adapters]
  Identity --> DB[(PostgreSQL)]
  Catalog --> DB
  Booking --> DB
  API --> DB
  Adapters --> Providers[External providers, pending selection]
```

One deployable backend and one web client. Keep domain rules in backend modules. Do not introduce microservices, a broker, or a separate AI agent service in the first vertical slice. A transactional outbox can deliver Telegram notifications with retries without coupling provider failure to booking creation.

## Repository structure

```text
backend/
  app/
    api/          # routes, dependencies, error mapping
    core/         # configuration, auth and trusted actor context
    db/           # async engine, transaction/session wiring
    domain/       # services, availability, booking/status rules
    integrations/ # calendar, map, Telegram, and AI provider interfaces
  pyproject.toml
frontend/
  src/
    api/          # OpenAPI-generated client/types
    components/   # shared UI
    features/     # auth, public booking, admin schedule, employee jobs
    routes/
  package.json
openapi.yaml
compose.yaml
```

## Data and consistency

- PostgreSQL stores identity, business memberships, services, hours, bookings, jobs, and notification outbox rows.
- Use one database transaction for booking/status changes plus associated job/event/outbox writes.
- Prevent overlapping active reservations at the database boundary (PostgreSQL exclusion constraint over employee ID and occupied time range, including service buffer) so simultaneous API calls cannot race between read and write.
- Interpret business schedule input as `Asia/Almaty`; serialize stored instants with timezone offsets. Keep service duration and buffer as integer minutes.
- Enforce tenant scoping on every query and nested resource using the actor's authenticated membership; never accept a business ID as proof of authorization.
- Status transition, actor authorization, event write, and idempotency behavior are one consistency boundary.

## Identity and sessions

Initial local implementation: first-party email/password with hashed password storage and signed expiring access tokens. Signup is customer-only. Admin/staff accounts are provisioned by an authorized setup action. Refresh/reset and production identity integrations remain open. Do not commit real signing keys.

## API and generated types

- Root `openapi.yaml` is the contract. Backend serves the same operation shapes through FastAPI.
- Generate TypeScript client/types from the contract; do not hand-maintain duplicate request/response types.
- Keep consistent error codes for unauthenticated, forbidden, not found, invalid transition, and slot conflict responses.
- Use request idempotency for booking creation and external side effects where retries may occur.

## AI recommendation boundary

`RecommendationProvider` accepts sanitized service catalog, available slots, and customer text, then returns a shortlist. It has no write permission. The customer chooses and confirms; backend rechecks availability and rules at booking time. Provider/model is not selected. The no-credential fallback is clearly labeled as catalog matching, not AI.

## Integrations

Each integration has an interface, timeout, bounded retry policy, explicit unavailable status, and redacted logs. Calendar and map vendors plus Telegram configuration are TBD. Local startup works without provider credentials. Telegram delivery runs after commit, preferably through an outbox worker. Provider errors are visible/retryable and do not silently drop a booking.

## Offline employee behavior

Cache only the signed-in employee's assigned-job snapshot. Display its synchronization timestamp. Offline mode permits reads only; all changes are disabled and rejected by server rules if attempted. Reconnection refreshes the snapshot rather than replaying offline mutations.

## Local setup and deployment boundary

Docker Compose runs PostgreSQL for local work. `.env.example` contains placeholders only. No production host, DNS, certificates, domain, or hosted DB is assumed. Teammate 2 owns infrastructure work; credentials and purchases remain with them.

## Security and privacy

- Hash passwords, sign sessions with an environment-provided key, set expiry, and avoid logging credentials/tokens.
- Use HTTPS in hosted environments; secure cookie/token storage policy is to be finalized for deployment.
- Scope admin data by tenant and employee data by assignment at the service/query layer.
- Validate status transitions server-side and make repeated commands idempotent.
- Redact addresses/contact values from routine logs; use synthetic seed data only.

## Architecture decisions still open

1. Identity recovery/verification and whether to adopt an external auth API.
2. Calendar, maps, Telegram, and AI providers/credentials.
3. Production host/database and final session transport.
4. Exact migration/CI and generated-client commands after dependency versions are pinned.
