# Agent and Contributor Instructions

## Project context

KezekAI is a universal, configurable scheduling and operations platform for different kinds of businesses. The owner chose a universal first version before customer interviews; keep this decision explicit and do not describe it as market-validated. Read README.md, SPEC.md, PLAN.md, and PROGRESS.md; load relevant project instructions from .agents/skills/<skill-name>/SKILL.md before matching work.

## Product and scope

- Treat statements in SPEC.md as hypotheses until supported by customer evidence.
- The owner chose a universal product direction on 2026-12-12; this does not satisfy the course requirement for a validated beachhead segment. Keep the first implementation limited to the approved common scheduling flow; do not add industry-specific workflows without evidence and an issue.
- Do not claim that a feature, integration, user interview, deployment, or test exists unless there is evidence in the repository or linked project records.
- Preserve decisions and rationale in the appropriate specification or ADR.

## GitHub workflow

- Every project change must be tracked in a properly labeled GitHub Issue, in line with the course requirements.
- Work in a feature branch and link the issue from its PR/commit (Closes #N or Refs #N). Avoid direct pushes to the default branch for product changes.
- Keep PRs focused and include the relevant specification change, implementation summary, verification evidence, and security notes.
- Update PROGRESS.md with completed work and links to evidence.

## Engineering

- Keep API contracts, data models, frontend types, migrations, and acceptance criteria aligned.
- Validate authorization and tenant isolation for every business-owned resource.
- Handle integration failures explicitly; use bounded retries and idempotency where needed.
- Do not place secrets, personal customer data, or credentials in code, documentation, logs, or screenshots.
- Add only sanitized .env.example files; never add .env files.
- Prefer small, reviewable changes with clear acceptance criteria.
- First-release decisions: FastAPI, PostgreSQL, React/TypeScript, OpenAPI 3.1, Russian UI, required sign-in, local PostgreSQL through Docker Compose, and Asia/Almaty (UTC+5). The customer-booking core flow must use the three project skills.
- V1 revision 2 supersedes the initial recommendation and employee cache decisions. Keep the app online-only. The owner subsequently requested payments through an API and WhatsApp notifications in Issue #16. The owner selected Freedom Pay with a separate merchant account for each business, payment before admin confirmation, per-service none/full/fixed-deposit modes, and no automatic refunds. Kaspi is deferred until API access is available. Payment implementation is still pending. AI suggestions, recurring bookings, groups, crews and rentals remain outside scope.
- Use the internal calendar. On 2026-12-15 the owner chose Telegram as the primary notification channel (Issue #70); the WhatsApp adapter stays optional. Never describe an adapter or placeholder as a live integration.
- Use the current SPEC.md and docs/specs/ for the target. Run the contract tests and regenerate frontend types after changes to openapi.yaml. One employee per booking. Templates are configuration only.

## Verification and reporting

- Run the checks relevant to the change and report exact commands and results.
- Never fabricate test, load, security, revenue, interview, or deployment evidence.
- If a check was not run or a target could not be reached, state that plainly and create or update a follow-up issue when the issue workflow is active.
- Keep user-facing copy separate from internal implementation notes.

## Skills

- Before starting any task, list .agents/skills/ and read in full every .agents/skills/<skill-name>/SKILL.md that matches the work. Use the matching skill for each task; do not skip it because the task looks small.
- Examples: writing-plans for plans, tdd for behavior changes, systematic-debugging for defects, verification-before-completion before reporting done, code-review for reviews, brainstorming for design choices, and booking-rules, role-access, status-flow for the booking flow.
- Keep project-specific skills in .agents/skills/<skill-name>/SKILL.md and load only the skills relevant to the current task.
- Preserve upstream source and revision data for installed open-source skills in skills-lock.json; record concrete usage evidence (skill names and how they were applied) in PROGRESS.md and linked issues/PRs.
