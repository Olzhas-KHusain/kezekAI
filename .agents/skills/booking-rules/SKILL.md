---
name: booking-rules
description: Use when changing booking creation, availability, slot calculation, rescheduling, or cancellation; do not use for unrelated scheduling UI or job-status changes.
---

# Booking Rules

## Workflow

1. Read SPEC.md and the current service, schedule, booking, and persistence definitions. If application code is absent, write requirements only.
2. Resolve availability against both the business schedule and the selected employee schedule. Interpret business-local dates in Asia/Almaty (UTC+5).
3. Use the selected service's configured duration and its post-booking buffer. The buffer defaults to 0 minutes.
4. Require the requested start to be in the future and the service duration to fit in both schedules. For conflict checks, treat the occupied interval as the service duration plus its buffer. If a buffer crosses a schedule boundary or the service duration is missing, ask for policy instead of guessing.
5. Check active bookings for that employee, excluding the booking being edited. A cancelled booking does not block a slot.
6. Recheck and reserve atomically using the project's chosen persistence mechanism; a prior UI or server read alone cannot prevent concurrent double-booking.
7. Cancel the booking and release its reservation within the same consistency boundary. A repeated cancellation must not release twice.

## Rules

- The same employee cannot have overlapping active booking intervals, including concurrent create or reschedule requests.
- Reject bookings in the past, outside business hours, or outside that employee's working hours.
- Never substitute an estimated or global duration for the selected service's duration.
- Apply the service-specific buffer after the service interval; use 0 minutes when unset.
- Use status-flow to determine which booking states can occupy a slot.
- Do not choose a database, lock strategy, or API error contract when the project has not chosen one.

## Checks

For booking changes, add/update tests for future and in-hours requests, both schedule boundaries, service duration and buffer (including 0), conflicts for one employee versus another, cancellation freeing the slot, rescheduling self-exclusion, and simultaneous conflicting requests where at most one succeeds.

If the application or test harness is absent, list these as acceptance checks; do not claim they passed.

## Ready when

Business and employee schedules, timezone, duration, and buffer are applied; concurrent writes cannot double-book an employee; cancellation frees the slot; and relevant tests or planned acceptance checks cover each rule.
