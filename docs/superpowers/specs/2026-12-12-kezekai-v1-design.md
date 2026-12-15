# KezekAI V1 Design Proposal

> Архив первой редакции. Прежние решения о составе V1, рекомендациях, офлайн-режиме и роли Telegram заменены [редакцией 2](../../../SPEC.md). История проверок сохранена.

**Status:** Draft for owner review. No application code, scaffolding, or dependencies are approved by this document until the owner approves the design and the product-validation gate passes.

**Issue:** [#10 — Plan and validate the KezekAI V1 before implementation](https://github.com/Olzhas-KHusain/kezekAI/issues/10)

## Intent

Plan a responsive web product that helps one validated kind of service business move a customer request through scheduling and service delivery. KezekAI may support more service categories over time, but V1 should make one real user workflow reliable end to end.

The buyer, initial segment, exact workflow, and whether a transaction begins with a booking, quote, or dispatch request remain hypotheses pending customer evidence. The course requirements say that product code must not start before this validation.

## Goals

- Identify one reachable target user and verify a repeated, costly problem using past-behavior interviews and demand evidence.
- Design one useful, end-to-end workflow for the selected segment, usable on desktop by an administrator and on a phone by a customer or employee as supported by evidence.
- Preserve the already-confirmed three roles, booking invariants, timezone, and status transitions.
- Keep the hosted domain and production database provider out of the local-development critical path.
- Produce contract-first, testable, tenant-safe software and build evidence required by the assignment.

## Non-goals for V1

- A universal marketplace or custom workflow for every service vertical.
- A full ERP, payroll, inventory, accounting, route-optimization, or franchise suite.
- User-facing AI that changes schedules, prices, or payments without human review.
- Selecting payment, calendar, mapping, or messaging vendors before validating the target segment.
- Production deployment before the owner supplies the domain and hosting/database details.

## Constraints and confirmed rules

- Course source requirements mandate validated market demand before coding, 15 real target-user interviews, three demand/WTP methods, issue-linked changes, a 7-day walking skeleton, OpenAPI 3.1, at least three meaningful external APIs, security/verification, and a production/load-testing trail.
- The repository already confirms three roles: customer, employee, and admin. Authorization must be enforced server-side; admins are limited to their own business, employees to assigned jobs, and customers to their own bookings.
- Business-local scheduling uses `Asia/Almaty` (UTC+5). Service duration comes from the selected service. Buffer is per-service and defaults to 0 minutes.
- Booking creation/rescheduling must prevent overlaps atomically, reject past/out-of-hours requests, and cancellation must release the slot. Use `.agents/skills/booking-rules/SKILL.md` for implementation.
- Use the approved booking/job status table in `.agents/skills/status-flow/SKILL.md`; don't add roles or transitions without owner approval.
- Every change follows a labeled GitHub Issue and linked branch/PR. Do not put secrets or real customer personal data in Git.
- Current date leaves a short window before the deadline in the supplied assignment. Confirm year/timezone and scope feasibility before promising deadline completion; see [OPEN_QUESTIONS.md](../../OPEN_QUESTIONS.md).

## Approaches considered

### Product scope

1. **Build the universal service platform immediately.** Rejected: this contradicts the course validation gate and would require unsupported assumptions across industries.
2. **Pick a vertical from interviews and build one operational workflow.** Recommended: it fits the existing product direction, validates a real pain, and makes a realistic walking skeleton possible.
3. **Build only a marketing page first.** Useful as a smoke-test experiment after target user and offer are defined, but it does not replace the end-to-end product V1 or the discovery requirements.

### Application architecture

1. **One modular monolith with separate web, domain, persistence, and integration modules.** Recommended: one small team can ship and deploy it without microservice operations; explicit modules preserve test seams and later extraction options.
2. **Separate frontend and backend services immediately.** Viable if team skill/hosting needs justify it, but adds deployment and contract overhead before the stack is chosen.
3. **Microservices from the start.** Rejected for V1: no independent scaling/team ownership has been shown, while the extra infrastructure would slow the validated workflow.

The proposed stack direction is TypeScript for the responsive web app and backend, a REST contract in OpenAPI 3.1, and PostgreSQL for relational persistence. These are recommendations, not owner-approved decisions. Frameworks, versions, local Docker setup, and hosted provider remain open in Q-05/Q-06.

## Proposed user experience

### Information architecture

- **Public customer flow:** business/service details → choose service and time → submit booking/request → confirmation and manage/cancel where allowed.
- **Admin workspace:** today's schedule and incoming work → booking/request details → assign employee or confirm → service/customer configuration.
- **Employee phone view:** assigned jobs only → customer instructions → permitted status update → completion.
- **Customer account:** own bookings and their current status only.

These screens are a hypothesis until interviews establish whether booking, quoting, or dispatch is the target workflow.

### Desktop dashboard sketch

```text
┌ KezekAI ─ Business switcher ─────────────── + New request ┐
│ Today   Schedule   Requests   Customers   Team   Services  │
├─────────────────────────────────────┬─────────────────────┤
│ Incoming / confirmed work           │ Selected request    │
│ Time  Customer  Service  Employee   │ Details and notes   │
│ 09:00 ...                           │ Assignment/status   │
│ 10:30 ...                           │ Next permitted step │
└─────────────────────────────────────┴─────────────────────┘
```

### Employee phone sketch

```text
My jobs · Today
09:00  Service and customer
       Address / instructions
       [Start job]
10:30  Next assigned job
```

### Visual system proposal

- **Palette:** ink blue `#183247` for navigation and text; cool mist `#F1F5F7` for the work surface; paper white `#FFFFFF` for focused content; signal teal `#17A98C` for confirmed actions; amber `#E0A638` for attention; red `#C65454` for errors/blocked states.
- **Type:** use a highly legible sans family with complete Cyrillic and Kazakh glyph coverage; evaluate IBM Plex Sans with Noto Sans fallback before implementation. Use a compact but readable type scale for schedules and forms.
- **Layout:** left-align content. Use a fixed navigation rail and a dense schedule/queue as the primary visual structure; details open beside the selected row. On phones, prioritize the next assigned task and one clear action.
- **Principles:** operational clarity over decoration; show who owns the next step; keep status colors consistent; design genuine empty/error states; avoid a generic equal-card dashboard, gradients, and ornamental labels.
- **Accessibility:** responsive behavior, visible keyboard focus, reduced-motion support, accessible contrast, semantic form errors, and touch targets suitable for field use.

## Proposed architecture

```mermaid
flowchart LR
  Customer[Customer browser] --> Web[Responsive web app / PWA]
  Admin[Admin browser] --> Web
  Employee[Employee phone] --> Web
  Web -->|Generated typed client| API[REST API / OpenAPI 3.1]
  API --> Identity[Identity and tenant access]
  API --> Catalog[Services and availability]
  API --> Booking[Bookings and job status]
  API --> CustomerData[Customer records]
  API --> Adapters[External API adapters]
  Identity --> DB[(PostgreSQL)]
  Catalog --> DB
  Booking --> DB
  CustomerData --> DB
  Adapters --> Providers[Chosen payment / calendar / message providers]
  API --> Queue[Async queue, only for validated long-running work]
  Queue --> Adapters
```

The API contract is the shared source of truth between frontend and backend; CI should detect generated-client/schema drift. Keep domain invariants inside modules rather than duplicating them in the UI. Use database transactions/conditional writes for booking conflict protection. The exact locking and uniqueness mechanism depends on the selected persistence schema and must be specified before implementation.

### Data concepts to validate

Candidate entities: Business, Membership (role), User, CustomerProfile, EmployeeProfile, Service (duration/buffer), BusinessHours, EmployeeHours, Booking, Job/Assignment, StatusEvent, and ExternalIntegration. Treat all as proposed names only. Tenant ownership, deletion/retention rules, status history, and personal-data fields are to be finalized in `docs/specs/DATA_MODEL.md` after validation.

## Quality, safety, and operational decisions

- **Authorization:** derive actor and business membership from trusted server-side identity. Test foreign booking, unassigned job, cross-business, nested-ID, list/search, and forged-tenant attempts.
- **Booking:** validate business and employee hours, future start, selected service duration, service buffer, and active conflicts; recheck atomically at write time. Cancellation and slot release are one consistent operation.
- **Status:** validate the approved transition and actor on the server; terminal/repeated requests must not duplicate events or side effects.
- **API/integrations:** timeouts, bounded exponential backoff with jitter, idempotency, signature verification for webhooks, clear failure states, and deterministic mocks/contract checks.
- **Testing:** unit tests for domain invariants; integration tests against local persistence; OpenAPI/client drift checks; role/IDOR server tests; browser E2E for the highest-value flow; responsive/accessibility review; secret/dependency/security scans.
- **Local-first:** use a local provider or local container for development after stack approval. No production domain, managed database endpoint, secret, or live paid API is required for the first implementation cycle. Use `.env.example` only.
- **Production later:** `.kz` DNS/TLS, reverse proxy, container registry/orchestration, IaC, CI/CD, autoscaling, OpenTelemetry, alerts, backups, restore drill, chaos exercises, and documented costs are separate phases.

## Approval gate

Before product code, the owner/team must:

1. Resolve Q-01 through Q-04 and link the actual validation evidence.
2. Approve or revise the visual and architecture proposal (Q-05, Q-07, Q-09).
3. Complete the course-required structured product/engineering reviews, spec, acceptance criteria, OpenAPI 3.1 contract, and data model.

Approval of this proposal does not certify market validation. Once approved, create focused, labeled issues for each implementation slice and use the plan linked from `PLAN.md`.
