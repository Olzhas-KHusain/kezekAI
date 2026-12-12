# KezekAI V1 — Data Model

Relational ownership and consistency model for PostgreSQL. See [role-access](../../.agents/skills/role-access/SKILL.md), [booking-rules](../../.agents/skills/booking-rules/SKILL.md), and [status-flow](../../.agents/skills/status-flow/SKILL.md).

## Entities

| Entity | Important fields | Ownership / constraints |
|---|---|---|
| User | id, email, password_hash, created_at, active | Email unique, normalized; never store plaintext password. |
| Business | id, name, slug, timezone, address, coordinates, contact, created_at | Slug unique; timezone defaults to `Asia/Almaty`; all mutable business data belongs to one tenant. |
| Membership | id, business_id, user_id, role | Unique `(business_id,user_id)`; role exactly `customer`, `employee`, `admin`. Actor and tenant scope comes from this trusted record. |
| Service | id, business_id, name, description, duration_minutes, buffer_minutes, active | Tenant-owned; duration positive; buffer >= 0 and defaults to 0. |
| WorkingHours | id, business_id, employee_user_id nullable, weekday, opens_at, closes_at | Null employee means business hours; non-null is employee hours; local wall time interpreted in business timezone. |
| Booking | id, business_id, customer_user_id, service_id, employee_user_id, start_at, end_at, buffer_minutes, status, idempotency_key, created_at | `end_at = start_at + selected service duration`; stores buffer snapshot; active intervals must not overlap for one employee. |
| Job | id, business_id, booking_id unique, assigned_employee_user_id, status, created_at | Employee sees only assigned jobs; booking/job tenant IDs must match. |
| StatusEvent | id, business_id, entity_type, entity_id, from_status, to_status, actor_user_id, created_at, request_key | Append-only record of successful transitions; request key prevents duplicate event effects. |
| NotificationOutbox | id, business_id, booking_id, provider, payload_reference, state, attempts, next_attempt_at, created_at | No secrets in payload; unique provider/event key; delivery state does not change booking consistency. |
| ExternalIntegration | id, business_id, kind, provider, enabled, status, external_account_ref | Credentials stored out-of-band; no raw token in DB fields or Git. |

## Booking interval and conflict rule

Occupied interval is `[start_at, end_at + buffer_minutes)`. PostgreSQL should enforce a GiST exclusion constraint on `(employee_user_id =, occupied_range &&)` for statuses `requested` and `confirmed`, backed by `btree_gist`. Database transaction rechecks business and employee schedules before inserting. Cancelled/completed bookings do not reserve slots. Concurrent requests for the same interval yield one success and one conflict response.

`end_at` uses the exact selected service duration. If duration is absent/invalid, reject the booking; never estimate it. The selected buffer is copied to the booking so later service edits do not retroactively change an existing reservation.

## Status values

- Booking: `requested`, `confirmed`, `cancelled`, `completed`.
- Job: `assigned`, `in_progress`, `completed`, `cancelled`.
- Use only transitions and actor rules in `status-flow/SKILL.md`. `cancelled` and `completed` are terminal. Booking completion is conditional on linked job completion.

## Access invariants

- Customer queries always filter by authenticated customer membership/user ID.
- Employee queries always filter by the authenticated employee's assigned job ID.
- Admin reads and writes always filter by authenticated admin's business membership.
- Nested IDs are checked against the same tenant and parent record; client-supplied user/business/employee IDs are never authorization evidence.
- Lists, search, cancellation, assignment, status update, and related records use the same scoping rules.

## Time and deletion

Convert business-local schedule times from `Asia/Almaty` to timezone-aware instants before persistence. Preserve timezone offsets at API boundaries. Prefer soft deactivation for services/users/businesses; booking/status history remains auditable. Exact personal-data retention and account deletion policy remain open.
