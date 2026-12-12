# KezekAI

KezekAI is a universal, configurable platform for businesses that accept bookings or assign service work. V1 targets business signup, a shared booking link, priced services with add-ons, a single reserved employee, confirmation and job completion.

The owner chose a universal product direction and authorized implementation before customer interviews. This is not market validation: no interviews have been conducted yet, and the course requirement for pre-code validation is a documented risk.

## Product direction

- Let customers request or book a service online.
- Give business owners and staff a shared view of bookings, assignments, and job status.
- Help service providers receive and update work from a phone.
- Show server-calculated prices and duration before a customer submits a request.
- Keep Telegram optional. Revision 2 drops recommendations and offline access.
- Support configurable services, schedules, teams, and business rules.

The initial interface includes an internal seven-day booking calendar, separate weekly hours for the business and each employee, and a Google Maps directions link when the business has an address. Google Calendar sync and Maps APIs remain unconnected pending provider decisions and credentials.

## Project status

**Status** — V1 revision 2 is planned. The current scaffold predates this spec. The root contract describes the target. Generated types and app code will follow after plan approval. Interviews: 0. No demand validation, production hosting, or live external API connections are claimed.

See [SPEC.md](SPEC.md) for the current product hypothesis, [PLAN.md](PLAN.md) for delivery phases, [PROGRESS.md](PROGRESS.md) for the current status, and [AGENTS.md](AGENTS.md) for repository working rules. Project skills live in `.agents/skills/`; upstream skill source and revision data are recorded in `skills-lock.json`.

## Development principles

- Validate the target user and pain before locking the MVP scope.
- Track project changes through properly labeled GitHub Issues and linked pull requests, as required by the course.
- Keep product, architecture, API, and acceptance criteria documented as they evolve.
- Never commit secrets. Use sanitized `.env.example` templates only.
- Record real evidence and outcomes; do not invent interviews, user counts, revenue, or test results.

## Stack and local setup

- Backend: FastAPI / Python.
- Frontend: React + TypeScript.
- Contract: OpenAPI 3.1.
- Local persistence: PostgreSQL via Docker Compose.
- UI language: Russian; business timezone: `Asia/Almaty` (UTC+5).
- Hosted database/domain: pending owner-provided details.

## Run locally

Docker Desktop with Compose is required for the planned baseline check. The commands below remain unverified in Compose. The initial scaffold has a known FastAPI version compatibility risk (see PROGRESS.md). From the repository root in PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
```

Before creating demo accounts, set these values in the current PowerShell session to credentials you choose (never commit them): `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD`, `SEED_EMPLOYEE_EMAIL`, `SEED_EMPLOYEE_PASSWORD`, `SEED_BUSINESS_NAME`, and `SEED_BUSINESS_SLUG`. Passwords must be at least 12 characters. Then run:

```powershell
docker compose run --rm api python -m app.seed_demo
```

The local web app is at <http://localhost:5173>, API documentation at <http://localhost:8000/docs>, and a demo booking URL is shown by the seed command as `/book/<slug>`. Customer accounts can register from the UI. Demo data is synthetic. Local Compose uses a local-only database password; replace development secrets and database policy before any hosted deployment.

OpenAPI types can be generated with `cd frontend; npm install; npm run typegen`. First-release UI contains an internal bookings calendar and a directions link into Google Maps; external Google Calendar sync and map API integrations are not connected. Production domain, hosted DB credentials, auth recovery, and provider keys are not included.

## Course submission

The deadline is **17 December 2026 at 23:59 Asia/Almaty**. The owner authorized proceeding without interviews; this means the interview-before-code course gate is not satisfied. Track the rest of the rubric and resulting risks without inventing evidence.
