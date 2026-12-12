# Project Plan

This plan maps the course requirements into delivery phases. The team should execute through properly labeled GitHub Issues and linked pull requests. Keep the scope narrow: a configurable platform can have a broad long-term direction, but the first release needs one validated target segment and one end-to-end workflow.

The issue-specific, step-by-step V1 roadmap is [docs/superpowers/plans/2026-12-12-kezekai-v1.md](docs/superpowers/plans/2026-12-12-kezekai-v1.md). The current design proposal is [docs/superpowers/specs/2026-12-12-kezekai-v1-design.md](docs/superpowers/specs/2026-12-12-kezekai-v1-design.md); it is not approved for implementation yet. Owner decisions and blockers are tracked in [docs/OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md). All three documents are tracked by [Issue #10](https://github.com/Olzhas-KHusain/kezekAI/issues/10).

## Phase 0 — Repository and team setup

- Confirm team size and each member's primary ownership.
- Create GitHub labels, issue templates, and PR conventions before feature work.
- Ensure every project change has an appropriately labeled issue and linked PR/commit (`Closes #N` or `Refs #N`).
- Keep this documentation current; add stack-specific setup once the stack is selected.
- Store approved project skills in `.agents/skills/<skill-name>/`; keep upstream source and revision data in `skills-lock.json` where applicable, and record actual use in `PROGRESS.md` and linked issues/PRs.

**Exit condition:** team ownership and issue workflow are clear; repository contains no secrets.

## Phase 1 — Select and validate a beachhead segment

- Compare three relevant products, including ConvertLabs, by audience, workflow, pricing, onboarding, and gaps.
- Choose one service-business segment the team can reach directly (for example, independent repair services, pet-care providers, or small appointment-based businesses).
- Define explicit pivot/kill criteria.
- Run the course-required structured product review workflow before application coding.
- Conduct at least 15 genuine interviews using past behavior and real examples; document anonymized notes and synthesis.
- Complete at least three AI-era demand/WTP validation methods and preserve evidence.
- Validate a narrow first workflow and document what changed based on evidence.

**Exit condition:** evidence-backed target user, problem statement, MVP, and validation artifacts in `docs/product/`.

## Phase 2 — Specify and design the first vertical slice

- Write the PRD, architecture, data model, acceptance criteria, and ADRs.
- Define OpenAPI 3.1 as the frontend/backend contract and establish schema-drift checks.
- Create repository agent instructions and a bounded implementation/verification loop.
- Define authorization, tenant boundaries, error cases, and integration contracts.

**Exit condition:** implementation-ready specification and reviewable architecture decisions.

## Phase 3 — Build and release the walking skeleton

- Select and document the stack.
- Implement the single highest-value user flow end to end.
- Connect at least three meaningful external APIs with timeouts, retries, graceful failure, and deterministic test doubles.
- Add unit, integration, contract, and browser E2E verification as appropriate.
- Deploy an early version to a development environment and test it with real target users.

**Exit condition:** the selected user can complete the core workflow in a deployed build.

## Phase 4 — AI-native engineering workflow

- Keep approved open-source and custom skills under `.agents/skills/`; retain upstream source/revision data in `skills-lock.json` where applicable and record concrete usage evidence in `PROGRESS.md` and linked issues/PRs.
- Implement a state-persisted agent orchestrator with explicit stages, retry/cost limits, isolated branches, logs, QA, and human approval before production.
- Implement a phone text or voice request path through a labeled GitHub Issue to development deployment.
- Add read-only AI-assisted incident diagnosis connected to observability data and deploy history.

**Exit condition:** reproducible workflow traces and linked issue/PR/deployment evidence.

## Phase 5 — Production infrastructure and operations

- Provision infrastructure as code and deploy to the selected Kubernetes or approved equivalent platform.
- Configure the `.kz` domain, HTTPS, ingress/reverse proxy, security headers, rate limits, and separate development/production environments.
- Add container scanning, secrets management, CI/CD, readiness/liveness/startup probes, autoscaling, and safe rollback.
- Instrument traces, metrics, and structured logs; build RED/USE dashboards and phone alerts.
- Configure database connection pooling, backups, restoration drill, migrations, runbooks, and cost alerts.
- Conduct two controlled failure drills and document postmortem evidence.

**Exit condition:** production deployment and operational evidence are accessible and documented.

## Phase 6 — Load tests, product iteration, and defense

- Build a configurable realistic user-interaction simulator, not a health-endpoint-only benchmark.
- Run and report all required tiers: 1K, 5K, 10K, 25K, 50K, 75K, and 100K users. Record achieved results honestly, including limitations.
- Diagnose bottlenecks, make fixes, and provide before/after measurements.
- Reach the course targets for external users or pilot teams and record funnel/retention evidence.
- Document unit economics and at least three post-launch feedback-to-release cycles.
- Prepare the seven-minute presentation, one-feature demo, defense deck, and three grading summaries.
- Audit the full Git history for secrets and ensure all counted changes are linked to issues and completed before the course cutoff.

**Exit condition:** complete repository checklist, public repo link submitted as a `.txt` file, and defense materials ready.

## Course deadline

The supplied course requirements state **17 December at 23:59** and say commits after that cutoff will not count. Confirm the applicable year and course timezone with the team/instructor and plan internal cutoffs earlier than the stated deadline.

