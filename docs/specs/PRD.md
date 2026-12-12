# KezekAI V1 — Product Requirements

**Status:** implementation baseline approved by the owner on 2026-12-12. Market validation is incomplete (0 interviews at start); this is a universal product choice, not validated demand. See [open questions](../OPEN_QUESTIONS.md) and [Issue #12](https://github.com/Olzhas-KHusain/kezekAI/issues/12).

## Outcome

Let a business share one booking link, help a signed-in customer choose an appropriate service and available time, save the booking without conflicts, and notify the business through Telegram when configured.

## Users and roles

- **Customer:** creates an account, browses a public business page, requests a service/time, and sees/cancels only their own bookings.
- **Employee:** sees only assigned jobs, can update permitted job statuses while online, and can read a potentially stale cached snapshot offline.
- **Admin:** manages schedule, services, staff assignment, and bookings for one business only. The admin role includes dispatcher duties; there is no fourth role.

All authorization happens on the backend. The UI is not a security boundary.

## Core journey

1. Admin configures a business profile, services, service duration, service buffer, employees, and working hours.
2. Admin shares a stable public URL for that business.
3. Customer signs in (guest booking is not supported), chooses a service or enters a short request, and asks for a recommendation.
4. The system returns a clearly identified AI recommendation only when an AI provider is configured; otherwise it returns an explicitly labeled deterministic fallback based on the catalog and availability.
5. Customer selects and confirms a slot.
6. Backend checks business hours, employee hours, future time, exact service duration, per-service buffer (default 0), tenant scope, and conflicts. Database consistency prevents concurrent double booking.
7. Booking starts in `requested`; admin confirms it and assigns an employee. The confirmed booking creates/links an assigned job.
8. Telegram notification is queued/sent through an adapter when configured. Failure is visible and retryable; it does not roll back a valid booking.
9. Customer can cancel their own requested/confirmed booking. Admin can cancel within their business. Cancellation releases availability once.
10. Assigned employee advances their own job from `assigned` to `in_progress` to `completed`. Booking can be marked completed only after its linked job is completed.

## Functional requirements

### Identity and access

- Email/password account login for local-first implementation; signup creates a customer account. Admin creation is a trusted provisioning operation, not open public signup.
- Exactly three roles: `customer`, `employee`, `admin`.
- Business membership is derived from authenticated server-side state; never trust client-provided actor or tenant IDs.
- Customers can only list/read/cancel their own bookings. Employees can only read/update jobs assigned to them. Admins can access only the business they administer.

### Services, schedules, booking

- Business publishes name, slug, time zone, location/address, contact and public booking page.
- Service duration is required and stored in minutes. Post-booking buffer is service-specific, defaults to 0 minutes, and is included when checking employee overlap.
- Availability is evaluated in `Asia/Almaty` (UTC+5) for business and employee working hours.
- Reject past or out-of-hours starts, a missing service duration, or an overlapping active booking.
- At most one concurrent booking can occupy an employee's interval. Cancellation and slot release happen atomically.
- Rescheduling excludes the booking itself from overlap checks and uses the same atomic reservation boundary.
- Use only booking/job transitions in `.agents/skills/status-flow/SKILL.md`; no other transition is implied.

### Recommendations and integrations

- Recommendation input is a customer's free-text description and optional preferred date/time range.
- Recommendation results include service ID, proposed slot, human-readable reason, and whether the source is configured AI or deterministic fallback.
- Customer must confirm a suggested slot before booking is created.
- V1 includes an internal seven-day booking calendar and a direct map-directions link for a business address. External calendar synchronization and map APIs are separate integration seams; providers, credentials, and live connection status remain to be decided. Do not call a placeholder or link a completed provider integration.
- A business address can be displayed as text; the current directions link opens Google Maps from its public URL. Map tiles and a Maps API adapter need a later provider decision.

### Offline employee view

- A service worker or app cache may retain read-only assigned-job data.
- Clearly show the last synchronization time and warn that the snapshot may be stale.
- Hide/disable mutations while offline; do not queue offline writes.

## Non-functional requirements

- Russian UI at launch, responsive from 360 px wide through desktop, semantic forms and visible focus.
- API contract uses OpenAPI 3.1 and drives generated TypeScript types.
- PostgreSQL is the source of truth; local DB uses Docker Compose. The production domain/DB is deferred.
- External integration timeouts and failures must not corrupt booking state.
- No secrets, customer PII, or real interview notes in Git.
- Never claim interviews, demand validation, connected APIs, security checks, deployment, or load results unless evidence is linked.

## Acceptance criteria

See [Issue #12](https://github.com/Olzhas-KHusain/kezekAI/issues/12). Required checks include allowed/forbidden booking cases, conflict race, slot release, customer/employee/admin foreign-access attempts, all allowed/forbidden status transitions, repeat requests, and OpenAPI/client alignment. These are acceptance requirements; a requirement is not evidence that its check has passed.

## Out of scope

Payments, marketplace acquisition, CRM beyond records needed for bookings, accounting/payroll/inventory, routing optimization, custom vertical workflows, guest booking, offline writes, and autonomous AI changes to bookings.

## Product and course risks

- Product-market fit and willingness to pay are unknown.
- Universal scope is explicitly unvalidated and can overgeneralize requirements.
- Requirements call for 15 interviews before code and a seven-day walking skeleton. Owner chose to proceed with zero interviews; the deadline leaves less than seven days from start. Instructor interpretation is unresolved.
- Local email/password identity is selected; account recovery/verification, AI, calendar sync, Maps API, and Telegram provider choices remain open.
