# Agent and Contributor Instructions

## Project context

KezekAI is a planned configurable operations platform for service businesses. Its long-term direction is broad, but the first release must target one validated segment and one high-value workflow. Read README.md, SPEC.md, PLAN.md, and PROGRESS.md; load the relevant project instructions from .agents/skills/<skill-name>/SKILL.md before matching work.

## Product and scope

- Treat statements in SPEC.md as hypotheses until supported by customer evidence.
- Do not expand the MVP across many service verticals without a reviewed issue and evidence.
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

## Verification and reporting

- Run the checks relevant to the change and report exact commands and results.
- Never fabricate test, load, security, revenue, interview, or deployment evidence.
- If a check was not run or a target could not be reached, state that plainly and create or update a follow-up issue when the issue workflow is active.
- Keep user-facing copy separate from internal implementation notes.

## Skills

- Keep project-specific skills in .agents/skills/<skill-name>/SKILL.md and load only the skill relevant to the current task.
- Preserve upstream source and revision data for installed open-source skills in skills-lock.json; record concrete usage evidence in PROGRESS.md and linked issues/PRs.
