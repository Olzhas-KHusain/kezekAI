Актуальный [отчёт Codex CLI для V2](gstack-v2/ceo-review.md).

# CEO Review — KezekAI V1

> Архив первой редакции. Прежние решения о составе V1, рекомендациях, офлайн-режиме и роли Telegram заменены [редакцией 2](../../SPEC.md). История проверок сохранена.

**Review provenance:** Scope review applying vendored gstack `/plan-ceo-review` guidance (v1.110.3.0). The slash command was not invoked by the current agent runtime; this is a written review, not a gstack transcript. See `gstack-run.md`.

## Decision

Reduce V1 to one outcome: let an authenticated customer book a service through a business's public link, with a server-validated available slot and a business notification. The owner chose a universal product direction; the MVP does not claim that the market has validated one customer segment or one set of cross-industry needs.

## Narrow customer job

“When I need a service, let me choose an appropriate service and a real available time without repeated back-and-forth; let the business receive a reliable request it can act on.” This is the product team's target job statement, not a customer quote.

## Measure the outcome

- Completion rate from public business page to a persisted booking request.
- Conflicting/invalid slot acceptance rate: target 0 by invariant, measure only after real checks.
- Time from booking request to admin confirmation, when instrumented.
- Number of real businesses and repeated bookings only after observed evidence; current values are not known.

## Scope reduction

Retain public link, required login, catalog/time recommendation, atomic booking, internal calendar, admin confirm/assign, employee assigned task, a Google Maps directions link, and configured Telegram notification. Cut payments, marketplace, full CRM/ERP, route optimization, vertical-specific flows, offline mutations, and autonomous AI mutations. External calendar sync and Maps APIs remain provider-dependent; don't describe unconfigured providers as shipped integrations.

## Decision risk

This CEO review cannot prove demand. Interview count is 0 and there is no WTP evidence. Owner has instructed the team to proceed; Product & Growth should continue the interviews and three demand methods in parallel. Report the course-gate deviation and less-than-seven-day build window to the instructor.
