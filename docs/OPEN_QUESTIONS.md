# Open Questions and Owner Decisions

This log records decisions, evidence gaps, and interventions. Do not silently turn an unresolved item into a product fact. Each resolved answer below is recorded with the date and affected project documents.

## Open questions

| ID | Question / intervention | Why it matters | Owner / status |
|---|---|---|---|
| Q-01 | Which buyer and segment has validated demand for V1? | The product is universal by owner choice, but the course requires an evidence-backed segment before code. | Product & Growth; no segment validated; continue discovery |
| Q-02 | Complete the 15 interviews and three demand/WTP methods required by the assignment. | At implementation start the count was 0. The owner directed the team to proceed without them; this is a course-compliance gap. | Product & Growth; ongoing; never fabricate |
| Q-03 | What are teammates 2–4's GitHub handles and names for issue assignment? | Needed to assign issues to the correct accounts. | Team; unassigned until provided |
| Q-04 | Ask the instructor how to handle the course validation gate and seven-day walking-skeleton requirement given the confirmed 17 Dec 2026 deadline. | Starting implementation 12 Dec leaves less than seven days and no time for the required pre-code interview gate. | Owner/team; urgent external clarification |
| Q-05 | Which external calendar, maps, Telegram bot, and LLM providers should be enabled, and how should account recovery/verification work? | Needed to move optional provider integrations and account recovery from local/unconfigured to connected. | Owner/team; providers and secrets pending; local email/password sign-in is selected |
| Q-06 | Production domain, VPS, and hosted database provider/credentials? | Needed for deployment, not local development. | Owner will send later |
| Q-07 | How should signup verification and account recovery work? | Account security and user recovery; email/SMS provider has not been selected. | Owner/team; keep local development provider-neutral |
| Q-08 | What product pricing/buyer model is supported by evidence? | No interviews or willingness-to-pay tests yet. | Product & Growth; evidence pending |

## Confirmed decisions (owner, 2026-12-12)

- Product is universal across service and appointment-based businesses. This is not proof of shared needs or a validated market.
- Work proceeds without waiting for interviews; none have been conducted yet (count 0).
- Team size is four. Workstream assignments and responsibilities are in `PLAN.md`.
- Deadline: 17 December 2026, 23:59, `Asia/Almaty` (UTC+5).
- Stack: FastAPI, PostgreSQL, React/TypeScript, OpenAPI 3.1. Use Docker Compose for a local PostgreSQL database.
- UI language: Russian. Customer login is required; guest booking is not allowed.
- First-release needs include sign-in, calendar, maps, and a Telegram notification for the core booking flow. Integration providers/configuration are not yet known. Account login may be first-party and does not by itself satisfy the course requirement for three external APIs.
- Visual direction and modular monolith in the V1 proposal are approved.
- Employee can view a cached offline snapshot which may be stale; mutations require internet.
- Hosted domain/server/database information will arrive later and does not block local development.
- Existing role, booking, timezone, buffer, and status-transition decisions remain as defined by `.agents/skills/role-access/SKILL.md`, `.agents/skills/booking-rules/SKILL.md`, and `.agents/skills/status-flow/SKILL.md`.

## Evidence and course constraints

The assignment calls for 15 real target-user interviews before application coding, three demand/WTP methods, a seven-day walking skeleton, three meaningful external API integrations, later production/load evidence, and a final defense. The owner authorized work before interviews, with interview count 0. Mark the discovery gate as not met until actual records are present. The confirmed deadline is only five calendar days after work begins, so the seven-day requirement cannot fit absent an earlier approved start. Report this to the instructor/team and document any response; do not claim an exception until one is received.

## Decision history

| Date | Decision | Owner | Updated references |
|---|---|---|---|
| 2026-12-12 | Universal product direction; proceed without interviews; four-person team; deadline 17 Dec 2026 Asia/Almaty; stack, language, auth, integrations, design, and offline policy confirmed above. | Product owner | `SPEC.md`, `PLAN.md`, `README.md`, `docs/specs/`, Issue #12 |
