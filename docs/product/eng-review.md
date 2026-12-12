# Engineering Review — KezekAI V1

**Status:** Equivalent architecture review using the installed `codebase-design`, `booking-rules`, `role-access`, and `status-flow` skills. Stack and data model remain proposals. Tracked in [Issue #10](https://github.com/Olzhas-KHusain/kezekAI/issues/10).

## Recommended shape

Use a modular monolith with a responsive TypeScript web application, REST backend, OpenAPI 3.1 contract, and PostgreSQL relational persistence. Keep identity/tenant access, catalog/availability, bookings/jobs, customer records, and third-party integrations behind small, testable module interfaces. Exact frameworks, versions, and persistence adapter are open in Q-05/Q-06.

## Risks to resolve in the specification

- Read-before-write availability checks do not prevent concurrent double booking; booking reservations must be checked atomically at persistence time.
- Client-side filters do not enforce customer, employee, or business isolation; scope every server read and write using trusted identity and membership.
- Booking status and job status are separate state machines; don't add transitions or actors outside the approved table.
- Retry paths must be idempotent for booking creation/cancellation, status events, webhook processing, and notifications.
- Local development must be reproducible without production domain, cloud account, hosted DB credentials, or live metered APIs.
- At least three real external APIs are required by the course, but selecting them before ICP evidence creates integration waste.

## Required proof before feature approval

- OpenAPI contract review and schema/client drift gate.
- Tests at the server/API seam for foreign bookings, unassigned jobs, cross-business admin access, and forbidden status transitions.
- Atomic booking concurrency test, service-specific duration/buffer checks, and cancellation/retry idempotency tests.
- Deterministic adapter contracts/mocks, security/secret scanning, and a real browser flow after the app exists.

No code or tests exist in the repository yet; these are planned checks, not passing results.
