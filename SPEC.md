# KezekAI Product Specification (Working Draft)

**Status:** Hypothesis, pending customer discovery and team review.

## 1. Product summary

KezekAI is intended to help service businesses coordinate the work from customer request through scheduling, service delivery, and payment. Unlike a tool designed for one trade only, the product direction is a configurable platform that can support multiple kinds of appointment-based and field-service businesses.

The initial product segment is not yet locked. The team must choose a beachhead segment based on access to genuine target users, interview evidence, urgency of the problem, and a feasible end-to-end project scope.

## 2. Problem hypothesis

Small service teams may manage customer requests, schedules, staff assignments, job details, messages, and payments across separate tools or manual channels. This can cause missed requests, scheduling conflicts, repeated data entry, unclear job ownership, and time spent following up on payments or customers.

This is a hypothesis, not a validated finding. Customer interviews and other demand tests must establish which problems are real and which should shape the product.

## 3. Intended users and roles (hypotheses)

- **Business owner/admin:** configures services, staff, availability, business rules, and customer-facing pages; monitors bookings and payments.
- **Dispatcher/manager:** reviews incoming work, assigns providers, resolves schedule changes, and tracks job status.
- **Service provider/field worker:** views assigned work, customer instructions, and job details from a mobile device; updates job status.
- **Customer:** discovers available services, requests or books a time, receives updates, and manages their booking.

## 4. Core workflow hypothesis

1. A business configures its service catalog, prices or quote rules, staff, and availability.
2. A customer submits a request or books an available time.
3. The business reviews the request and assigns a staff member or team.
4. The assigned provider receives the job details and updates its status while completing the service.
5. The business records completion and collects or reconciles payment.
6. The customer receives confirmation and can book again or leave feedback.

The exact workflow, payment model, and degree of automation depend on the chosen initial segment.

## 5. Candidate MVP capabilities

These are candidates for prioritization, not a commitment to build all of them.

- Business profile and configurable service catalog.
- Customer request or booking flow with availability.
- Shared schedule and booking/job management for business staff.
- Provider assignment and mobile-friendly job status updates.
- Customer and booking records with communication history.
- Payment status tracking and, if feasible and validated, payment-provider integration.
- Basic notifications and operational reporting.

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

Specific third-party integrations and any user-facing AI features are **TBD**. Select them after confirming the first user segment and core workflow. The course requires at least three meaningful external API integrations and deterministic mocks/contract tests for integrations. If the product includes AI behavior, maintain evaluation cases before changing prompts or models.

## 9. Acceptance criteria for the first vertical slice

To be finalized after interviews. At minimum, the selected workflow should allow a real target user to complete one meaningful service transaction end to end, with persisted records, appropriate access controls, clear status feedback, and evidence from automated checks.

## 10. Open decisions

- Which initial service segment will be validated first?
- Is the core job an appointment, a quote/request, or dispatch of a field job?
- Who pays for the product and which pricing unit fits the segment?
- Which local payment, messaging, mapping, calendar, or identity integrations matter?
- Which functions require AI, and what measurable improvement should AI provide?
- Which stack and hosting provider will the team use?

