---
name: status-flow
description: Use when changing booking or job status mutations, transition validation, or status tests; do not use for unrelated states or display styling.
---

# Status Flow

Use the approved status transitions below. Reject invalid transitions on the server and apply role boundaries from role-access.

## Approved transitions

| Entity | From | To | Actor or condition |
|---|---|---|---|
| Booking | requested | confirmed | Admin |
| Booking | requested | cancelled | Owning customer or admin |
| Booking | confirmed | cancelled | Owning customer or admin, only while the job is assigned |
| Booking | confirmed | completed | Only after its linked job is completed |
| Job | assigned | in_progress | Employee assigned to the job |
| Job | in_progress | completed | Employee assigned to the job |
| Job | assigned | cancelled | System, in the same transaction as authorized cancellation of its confirmed booking |

No standalone job cancellation. Release the reservation in that transaction. Only an admin can replace the employee at confirmation or while the job is assigned. Update the reservation and the same job atomically. Once in_progress, reject cancellation and reassignment. Test both races against job start.

For both entities, cancelled and completed are terminal. No other transition is approved. Do not add a separate booking-completion actor or endpoint without user approval.

## Workflow

1. Read SPEC.md, the existing booking/job model, API contract, and current status code.
2. Keep booking and job state machines separate.
3. On the server, validate current state, requested next state, role, ownership or assignment, and linked-job condition.
4. Apply a transition only if the record is still in the expected source state, using the project's established transaction or conditional-write pattern.
5. Make retries safe: repeated requests must not create a second state change, audit entry, notification, payment action, or other side effect. Preserve existing response semantics; ask if they are undefined.
6. Preserve existing status history and consistency behavior for related booking/job records.

## Rules

- Allow only transitions in the approved table; reject all others server-side.
- Customers cancel only their own booking; admins only act within their business; employees advance only their assigned jobs as listed.
- Keep booking completion gated on completion of its linked job.
- Do not add roles, statuses, transitions, or cancellation paths without approval.

## Checks

Add/update server-side tests for every allowed transition and representative forbidden transitions, terminal-state attempts, customer cancellation of another customer's booking, employee attempts on another employee's job or a system-only cancellation, admin access outside its business, completion before/after linked-job completion, repeated requests without duplicate effects, and competing writes where supported.

If no app/test harness exists, list these as acceptance checks; do not claim they passed.

## Ready when

The two state machines match this table; role and linked-job conditions are enforced server-side; invalid, terminal, repeated, and concurrent requests are safe; and allowed/forbidden transitions have tests or documented planned checks.
