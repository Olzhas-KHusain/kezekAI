---
name: booking-rules
description: Use when changing booking creation, availability, slot calculation, rescheduling, or cancellation; do not use for unrelated scheduling UI or job-status changes.
---

# Booking Rules

## Workflow

1. Read SPEC.md and the current service, schedule, booking, and persistence definitions. If application code is absent, write requirements only.
2. Resolve availability against both the business schedule and the selected employee schedule. Interpret business-local dates in Asia/Almaty (UTC+5).
3. Calculate duration and price from the selected service and its distinct active add-ons on the server. Snapshot the totals, item details and service buffer at creation. The buffer defaults to 0 minutes.
4. Require a future start. The full duration including add-ons plus one buffer must fit both schedules. Reject missing duration. Offer each time once if at least one active employee with the service is free.
5. Check active bookings for that employee, excluding the booking being edited. A cancelled booking does not block a slot.
6. Choose one eligible employee server-side at creation. Reassign only at confirmation or while the linked job is assigned, checking the saved interval and current eligibility. Recheck and reserve atomically using the project's chosen persistence mechanism; a prior UI or server read alone cannot prevent concurrent double-booking.
7. Cancel the booking and release its reservation within the same consistency boundary. A repeated cancellation must not release twice.

## Rules

- The same employee cannot have overlapping active booking intervals, including concurrent create or reschedule requests.
- Reject bookings in the past, outside business hours, or outside that employee's working hours.
- Never substitute an estimated or global duration for the selected service's duration.
- Apply the service-specific buffer after the service interval; use 0 minutes when unset.
- Use status-flow to determine which booking states can occupy a slot.
- Do not choose a database, lock strategy, or API error contract when the project has not chosen one.

## Checks

For booking changes, add/update tests for future and in-hours requests, both schedule boundaries, add-on totals, unchanged snapshots, buffer (including 0 and crossing close), service eligibility, atomic reassignment, conflicts for one employee versus another, cancellation freeing the slot, rescheduling self-exclusion, and simultaneous conflicting requests where at most one succeeds.

If the application or test harness is absent, list these as acceptance checks; do not claim they passed.

## Ready when

Business and employee schedules, timezone, duration, and buffer are applied; concurrent writes cannot double-book an employee; cancellation frees the slot; and relevant tests or planned acceptance checks cover each rule.
