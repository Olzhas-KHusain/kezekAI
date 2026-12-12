# KezekAI

KezekAI is a planned operations platform for service businesses. It aims to bring customer bookings, staff schedules, job dispatch, customer communication, and payments into one configurable workspace.

The product direction is broader than cleaning software: it is intended to support appointment-based and field-service teams across multiple service categories. The first target segment and MVP boundaries remain hypotheses and must be confirmed through customer discovery before implementation.

## Product direction

- Let customers request or book a service online.
- Give business owners and staff a shared view of bookings, assignments, and job status.
- Help service providers receive and update work from a phone.
- Keep customer, booking, and payment information connected.
- Support configurable service types, schedules, teams, and business rules.

## Project status

**Status:** Product discovery and project setup. The repository was initialized with planning documents; no production stack or feature implementation has been selected yet.

See [SPEC.md](SPEC.md) for the current product hypothesis, [PLAN.md](PLAN.md) for delivery phases, [PROGRESS.md](PROGRESS.md) for the current status, and [AGENTS.md](AGENTS.md) for repository working rules. Project skills live in `.agents/skills/`; upstream skill source and revision data are recorded in `skills-lock.json`.

## Development principles

- Validate the target user and pain before locking the MVP scope.
- Track project changes through properly labeled GitHub Issues and linked pull requests, as required by the course.
- Keep product, architecture, API, and acceptance criteria documented as they evolve.
- Never commit secrets. Use sanitized `.env.example` templates only.
- Record real evidence and outcomes; do not invent interviews, user counts, revenue, or test results.

## Stack and setup

The implementation stack and local setup instructions are **TBD**. They will be documented here once the team selects the stack and creates the application skeleton.

## Course submission

The course requirements specify a public repository, issue-linked changes, production deployment, product validation evidence, AI-native development artifacts, load testing, and a final defense. See the source requirements supplied by the team for the full rubric. The deadline stated there is **17 December at 23:59**.

