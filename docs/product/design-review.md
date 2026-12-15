Актуальный [отчёт Codex CLI для V2](gstack-v2/design-review.md).

# Design Review — KezekAI V1

> Архив первой редакции. Прежние решения о составе V1, рекомендациях, офлайн-режиме и роли Telegram заменены [редакцией 2](../../SPEC.md). История проверок сохранена.

**Review provenance:** Updated design review using the vendored gstack `/plan-design-review` source rubric at v1.110.3.0. No slash-command run or design-binary result is claimed. Owner approved the visual + modular-monolith proposal on 2026-12-12. See `gstack-run.md`.

## Approved hierarchy

1. Public page: business identity and address → customer request/service → available date/time → confirmation.
2. Admin: pending requests and today's schedule first; service and team setup as secondary tasks; integration readiness visible without implying it is connected.
3. Employee: today's assigned work and one permitted next action; offline stale data is clearly marked and all changes disabled.
4. Customer account: own booking state and cancellation control only.

## Visual direction retained

Use a restrained forest-green, warm-neutral palette, clear operational typography, one primary action per step, and a responsive layout. Public booking must work at phone widths; desktop admin can show schedule and selected-booking details together. Empty, loading, error, selected, pending, success, and offline-stale states are explicit. Visible focus and form error text are required.

## Concrete changes from the prior sketch

- Replaced a generic service-business dashboard concept with the approved public booking flow and separate admin/employee/customer workspaces.
- Kept a visible indication when recommendation output is a rules-based fallback rather than AI.
- Replaced ambiguous “confirmed” customer copy with “request sent” until an admin takes the approved confirmation transition.
- Added login before booking and a public but non-guest booking page.
- Added offline stale-cache status for the employee view; no queued writes.
- Added an admin weekly business/employee-hours editor and a direct map route link from a saved address. These are implementation additions, not findings from user research.
- Added a seven-day bookings calendar in the admin workspace. External calendar synchronization remains unconfigured and is shown separately.

## Remaining design questions

- Identity recovery and verification flow.
- Provider-specific calendar/map setup and what a connected state looks like.
- How an employee receives a schedule refresh when connectivity returns.
- The business onboarding path from blank account to first shareable link.

These remain open because provider/security behavior is not yet specified. Don't present a visual prototype as user-tested; there have been no interviews.
