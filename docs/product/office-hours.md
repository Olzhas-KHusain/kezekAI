Актуальный [отчёт Codex CLI для V2](gstack-v2/office-hours.md).

# Office Hours — KezekAI V1

> Архив первой редакции. Прежние решения о составе V1, рекомендациях, офлайн-режиме и роли Telegram заменены [редакцией 2](../../SPEC.md). История проверок сохранена.

**Review provenance:** Re-evaluation of the owner-approved V1 using the vendored gstack office-hours guidance (source snapshot v1.110.3.0). The actual `/office-hours` command was not invoked in the current agent runtime; this note is not a command transcript or market research. See `gstack-run.md`.

## Product decision

KezekAI remains universal as a product direction. The first implemented workflow is the reusable booking transaction: business publishes a link → signed-in customer selects/requests a service → sees suggested available time → confirms → business gets Telegram notification when configured.

## Pushback retained

- “Universal” is not validated by the interviews or demand evidence; the current count is zero. One booking workflow may not fit every service business.
- An AI label is not evidence of value. Until a model/provider is configured and evaluated, recommendations must be marked as deterministic catalog/time matching.
- Telegram, calendar, and map provider credentials are not available yet. Do not simulate successful external connections in product copy.
- The deadline does not leave seven full implementation days from the 12 Dec start. This needs instructor clarification; do not hide the schedule gap.

## Scope cuts after review

- Cut payments, quotes/invoicing, and financial workflows.
- Cut CRM beyond the customer and booking records needed for scheduling.
- Cut marketplace/customer acquisition guarantees.
- Cut route optimization, inventory, payroll, and accounting.
- Cut vertical-specific service logic for cleaning, barbers, auto services, tutors, or other sectors.
- Cut guest bookings and offline writes.
- Cut AI actions that create/change bookings, prices, or payments without customer confirmation.
- Cut production hosting/cluster work from the full-stack lead's local code path; teammate 2 owns it separately.

## Next move

Build the common transaction and enforce booking, role, and status invariants on the server. Keep Product & Growth discovery running in parallel and report what evidence exists instead of waiting or inventing it.
