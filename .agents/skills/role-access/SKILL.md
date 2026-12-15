---
name: role-access
description: Use when changing authorization for customer bookings, employee assignments, business records, or protected server actions; do not use for visual-only role presentation.
---

# Role Access

Use exactly three roles: customer, employee, and admin. Enforce authorization on the server; hidden controls and filtered pages are not security boundaries.

## Workflow

1. Read SPEC.md and inspect the current identity, business ownership, route/API, and data model. If code or the final identity model is absent, record requirements without inventing an implementation.
2. Resolve actor identity and business membership from trusted server-side state. Do not treat client-supplied actor or business IDs as proof of access.
3. Scope every record and nested resource: customers to their own bookings, employees to tasks assigned to them, and admins to data for their own business.
4. Apply the same scope to reads, writes, lists, search, bulk operations, exports, related records, and background actions wherever present.
5. Allow mutations only under an approved rule. Use status-flow for status permissions; visibility does not imply permission to mutate.
6. Preserve established API error semantics. If no contract exists, ask before choosing externally visible behavior.

## Rules

- Do not introduce a dispatcher role; business-side management is part of admin under the current decision.
- Employee access does not extend to the whole business task list.
- Admin access never extends across business tenants.
- Check ownership again for nested identifiers and related resources.

## Checks

Add server-side tests for each restriction, including foreign-access attempts:

- Customer A reading or mutating Customer B's booking.
- Employee A reading or mutating an unassigned job or Employee B's job.
- Business A's admin accessing Business B's records.
- Nested IDs, lists/search, bulk operations, and forged actor/business IDs where those surfaces exist.
- Unauthenticated requests at each protected boundary, using existing API response semantics.

Test the server/API seam; frontend-only tests do not verify authorization. If there is no test harness, record planned checks and do not claim they passed.

## Ready when

All protected operations derive tenant and record scope from trusted identity, all three roles match their approved scope, and applicable foreign-access tests cover reads and mutations.

## Уточнение владельца · #19 · 14.12.2026

Админ может создавать личную запись только в собственном бизнесе, используя существующий аккаунт. /bookings/mine и личная отмена показывают/изменяют только записи с customer_user_id текущего пользователя. Чужие бизнесы не доступны админу для личного бронирования; сотрудники не получают дополнительных прав. Отдельный экран /my-bookings не меняет рабочий кабинет.
