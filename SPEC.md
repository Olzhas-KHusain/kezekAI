# KezekAI Product Specification (Working Draft)

**Status:** Owner-approved product direction and design; unvalidated business hypothesis. Product implementation is proceeding before interviews at the owner's explicit direction. This is a documented deviation from the course validation gate.

## 1. Product summary

KezekAI is a universal, configurable platform for businesses that schedule services or assign work. The owner chose a product flow that is intended to work across industries rather than targeting one trade. This is a product-direction decision, not evidence that buyers across industries share the same needs.

No target-user interviews have been conducted as of 12 December 2026. The first version is being built before interviews at the owner's direction; market demand, target buyer, willingness to pay, and cross-industry fit remain unvalidated.

## 2. Problem hypothesis

Small service teams may manage customer requests, schedules, staff assignments, job details, messages, and payments across separate tools or manual channels. This can cause missed requests, scheduling conflicts, repeated data entry, unclear job ownership, and time spent following up on payments or customers.

This is a hypothesis, not a validated finding. Customer interviews and other demand tests must establish which problems are real and which should shape the product.

## 3. Intended users and roles

- **Business owner/admin:** configures services, staff, availability, business rules, and customer-facing pages; monitors bookings and payments.
- **Business admin:** configures services, staff, availability, and bookings for one business; this role includes dispatcher/manager actions.
- **Employee:** views only assigned work and updates permitted job statuses from a mobile device.
- **Customer:** discovers available services, requests or books a time, receives updates, and manages their booking.

Exactly three account roles are used: `customer`, `employee`, and `admin`. There is no separate dispatcher role. Server authorization and tenant scope follow `.agents/skills/role-access/SKILL.md`.

## 4. Core workflow hypothesis

1. A business configures its service catalog, prices or quote rules, staff, and availability.
2. A customer submits a request or books an available time.
3. The business reviews the request and assigns a staff member or team.
4. The assigned provider receives the job details and updates its status while completing the service.
5. The business records completion and collects or reconciles payment.
6. The customer receives confirmation and can book again or leave feedback.

The exact workflow, payment model, and degree of automation depend on the chosen initial segment.

## 5. Candidate MVP capabilities

The approved V1 vertical slice is: business creates a public booking link → customer signs in → chooses a service or describes a need → receives a recommendation for service/time → books an available slot → the business receives a Telegram notification. The booking must be persisted and server-validated.

The V1 also includes an admin schedule/configuration view and an employee's assigned work view. Employee offline access is read-only; cached information may be stale, and mutations are unavailable until internet returns.

Payments, broad CRM, accounting, payroll, inventory, marketplace/customer acquisition guarantees, route optimization, bespoke industry workflows, and autonomous AI mutations are out of scope.

## 6. Out of scope until validated

- A universal marketplace that guarantees customer acquisition.
- A complete ERP, accounting, payroll, or inventory system.
- Advanced route optimization, multi-country tax handling, or complex franchise management.
- Autonomous AI decisions that can change bookings, prices, or payments without review.
- Supporting every service vertical with bespoke workflows in the first release.

## 7. Initial quality requirements

- Protect tenant and customer data; enforce authorization on every business-owned record.
- Store no credentials or secrets in source control; provide only sanitized configuration examples.
- Make booking and payment operations safe against duplicate requests where applicable.
- Provide traceable status changes for bookings and jobs.
- Keep mobile workflows usable on common phone screen sizes.
- Define measurable response-time and availability targets after architecture and deployment choices are made.

## 8. Integrations and AI

The first-release needs chosen by the owner are account sign-in, an internal booking calendar, maps, and Telegram notifications. Local first-party email/password sign-in is selected. The UI has an internal seven-day calendar and a directions link using a Google Maps URL; external calendar sync, Maps APIs, and Telegram credentials remain TBD. The course requires at least three meaningful external API integrations; provider choices and actual integration state must be recorded honestly. Until credentials/providers are available, local adapters may remain explicit stubs and must not be described as connected.

AI should suggest a service and available time from the configured catalog and schedule; it must not create or change a booking without the customer confirming. The LLM provider is TBD. The UI and API should degrade to a clearly labeled rules-based suggestion when no AI provider is configured, rather than silently calling a heuristic “AI”.

## 9. Acceptance criteria for the first vertical slice

- Russian-speaking customer can create an account and sign in; guest booking is unavailable.
- A business can publish a shareable booking page with its services, staff availability, address, and contact details.
- Customer can select a service or enter a request, view suggested service/time options, and confirm a slot.
- Server checks business and assigned employee hours, future start, service duration and per-service buffer (default 0), and overlapping active bookings.
- Concurrent requests cannot reserve overlapping bookings for the same employee; cancellation releases the slot once.
- Exactly three roles are enforced server-side: customer sees only own bookings, employee only assigned jobs, admin only own-business data.
- Status updates follow `.agents/skills/status-flow/SKILL.md`; invalid and repeated updates do not apply twice.
- Confirmed booking queues/sends a Telegram notification when configured. Calendar and maps adapters are clearly identified as live or unavailable.
- Employee can read a potentially stale cached view offline but cannot create or update records until reconnected.
- Local setup uses Docker Compose PostgreSQL and requires no hosted database or production domain.
- No demand, user, or integration claim is presented without evidence.

## 10. Open decisions

- How will account verification/recovery work, and which external calendar, maps, Telegram, and AI providers will be enabled? See `docs/OPEN_QUESTIONS.md`.
- Where will production be hosted, and what domain/database credentials will be provided? This is deferred.
- Which buyer pays and which pricing unit fits the product? No evidence yet.
- Whether broad cross-industry scope is viable. Current scope is an owner choice, not a validated conclusion.

## 11. Delivery and evidence constraints

- Team has four people and assigned workstreams in `PLAN.md`.
- Deadline: 17 December 2026, 23:59 `Asia/Almaty` (UTC+5).
- The requirements file calls for 15 interviews before implementation and a seven-day walking skeleton. At implementation start on 12 December, no interviews had been conducted and fewer than seven calendar days remained. Owner explicitly directed the team to proceed without waiting. Therefore this delivery cannot claim compliance with the interview-before-code gate or a completed seven-day window unless the instructor approves an exception or evidence establishes an earlier start.
- No interviews, demand experiments, paid APIs, production setup, or third-party integrations are claimed complete unless recorded with verifiable evidence.

