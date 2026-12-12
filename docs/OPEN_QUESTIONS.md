# Open Questions and Owner Decisions

This is the project-wide log for decisions, clarifications, evidence requests, and points that need the owner's or team's intervention. Do not silently turn an open item into a product fact. Close an item only after recording the answer and updating the affected spec or issue.

## Needs owner or team input

| ID | Question / decision | Why it matters | Proposed default | Blocks | Status |
|---|---|---|---|---|---|
| Q-01 | Which one service-business segment and buyer can the team reach for the first release? What evidence already exists? | The course forbids starting product code before validating a specific target user and workflow. A universal first release would spread the team across unproven needs. | Pick the segment with direct access to real operators and a frequent, costly workflow; use evidence from the existing [ConvertLabs research issue #4](https://github.com/Olzhas-KHusain/kezekAI/issues/4) and interviews. | Product spec and all product UI/code | Open — owner/team |
| Q-02 | Has the team already conducted any genuine target-user interviews, complaint analysis, pilots, or payment-intent experiments? Where are the raw, anonymized notes? | Existing evidence can change the scope and avoid repeating work. The course requires at least 15 interviews and at least three demand/WTP methods. | Treat all evidence as absent until linked artifacts are provided. | Validation gate | Open — owner/team |
| Q-03 | What is the team size and who owns product research, agent systems, full-stack/API, and platform/SRE? | The course expects distributed ownership and individual contribution evidence; the user has identified as full-stack developer. | Keep the user as full-stack/API owner; assign other roles only after the team confirms members. | Validation schedule and delivery ownership | Open — owner/team |
| Q-04 | Does the stated 17 December 23:59 deadline apply to 17 December 2026, and which timezone does the instructor use? | With the current date of 12 December 2026, the five-day window conflicts with the required seven-day walking skeleton and the discovery quotas unless work/evidence began earlier. | Plan against the stated cutoff, use an earlier internal freeze, and ask the instructor/team to resolve the conflict immediately. | Calendar and scope feasibility | Open — owner/team |
| Q-05 | Is the proposed implementation direction acceptable: TypeScript web app/PWA, REST backend with OpenAPI 3.1 as contract, and PostgreSQL as the relational data store? | The repository has no application stack yet; typed contracts, booking consistency, and available developer skills depend on this choice. | Use a modular monolith to keep one deployable product while separating web, domain, persistence, and external adapters. Exact frameworks and versions remain to be selected after review. | Implementation-ready spec and code | Open — owner |
| Q-06 | For local development while the hosted DB provider is pending, may the team run PostgreSQL locally with Docker Compose? | Booking overlap and tenant access need realistic persistence; production domain and hosted DB credentials are not needed to build locally. | Local-only PostgreSQL with sanitized `.env.example`; use no production credentials or customer data. | Persistence implementation | Open — owner |
| Q-07 | Which languages should V1 support in user-facing screens: Russian, Kazakh, English, or a subset? | Copy, date/number formatting, and accessibility expectations depend on the audience and acquisition market. | Keep interface strings ready for localization; choose initial languages from customer interviews. | UX copy and design | Open — owner/team |
| Q-08 | Which third-party workflows are essential for the selected segment: identity, payments, calendar, messaging, maps, or another integration? | The course requires at least three meaningful external APIs, but choosing integrations before the ICP is known risks building irrelevant flows. | Select three only after interviews; wrap each behind an adapter with timeouts, bounded retries, graceful degradation, and deterministic tests. | Integration design | Open — owner/team |
| Q-09 | Does the owner approve the proposed visual direction and the modular-monolith architecture in the V1 design proposal? | The design skill requires a review gate before product code, and the brainstorming skill requires written-design approval before implementation. | Approve the proposal, request revisions, or provide another direction. | UI design and all application code | Open — owner |
| Q-10 | When available, what production domain, hosting account, and managed database endpoint/provider should be used? | Needed for deployment and production integrations only. | Defer; local development and CI must work without them. Never commit secrets. | Production deployment only |
| Q-11 | Can a customer make or cancel a booking without creating an account, or is sign-in required first? | The public booking proposal and customer-only booking access need one consistent identity and recovery model. | Decide from interview evidence; if guest booking is needed, use a secure, expiring management link rather than weakening server authorization. | Customer flow, authentication, and personal-data design | Open — owner/team |
| Q-12 | Must employee workflows work offline or through unreliable mobile connections? | Offline writes can conflict with assignment and status changes, requiring an explicit sync/conflict policy. | Assume online-first with clear retry behavior unless field research shows offline use is essential. | Employee mobile UX and synchronization architecture | Open — owner/team |
| Q-13 | Which installed upstream skills and versions should be tracked in GitHub? The original OneDrive checkout has 20 upstream skill directories and `skills-lock.json`, but GitHub `main` currently contains only the three custom project skills. | The assignment requires 10+ GitHub-sourced skills and usage evidence; future clean worktrees otherwise cannot load the user's installed upstream skill files. | Bring the owner-approved installed skills and lock file into the repository under the existing skills issue, after confirming licensing/source metadata. | Reproducible skill use and skills issue #1 | Open — owner/repository hygiene |

## Confirmed project decisions

These were explicitly confirmed earlier and should not be reopened unless new evidence requires a change:

- Use exactly three roles: `customer`, `employee`, and `admin`; enforce access on the server and scope admin access to one business.
- Interpret business-local dates in `Asia/Almaty` (UTC+5).
- Booking duration comes from the selected service; the per-service post-booking buffer defaults to 0 minutes.
- Keep the three booking/job status skills' approved transition table as the source for allowed status changes.
- The product direction is a configurable service-business operations platform, but V1 is limited to one evidence-backed segment.
- The user is the full-stack developer. Domain and hosted database details will arrive later and should not block local development after the product gate.

## How to update this log

For each answer, record the date, decision, owner, evidence/link, and affected docs/issues. Move resolved items to `Resolved decisions` below rather than deleting the history.

### Resolved decisions

_No new decisions from this planning pass have been approved yet._
