# Agent Skills Inventory

**Updated:** 2026-12-17 (Asia/Almaty)

The repository contains 20 upstream skill snapshots (copied from the owner's
approved local installation), 3 original project skills in `.agents/skills/`,
and one vendored source snapshot of `garrytan/gstack`. Machine-readable entries
are in [`skills-lock.json`](../../skills-lock.json) at the repository root.
A directory being present does not verify its upstream origin, revision, license
or successful execution. Where a source is unknown, it stays explicit below.

## Custom project skills

| Skill | Purpose | Evidence of use |
|---|---|---|
| [`booking-rules`](../../.agents/skills/booking-rules/SKILL.md) | Availability, price/duration/buffer, atomic reservation and reassignment rules | `PROGRESS.md` 16–17.12: early slot (#107), pricing (#102), analytics (#130); tests `test_early_slot.py`, `test_booking*.py`, `test_pricing.py`; `backend/app/booking.py`, `reservations.py` |
| [`role-access`](../../.agents/skills/role-access/SKILL.md) | Server-side tenant and role boundaries for customer, employee, admin | `PROGRESS.md` 16–17.12: #19, #102, #107, #130; foreign-access tests in `backend/tests/`; `backend/app/security.py` |
| [`status-flow`](../../.agents/skills/status-flow/SKILL.md) | Booking and job status transitions, cancellation and start races | `PROGRESS.md` 16–17.12: #107, #130; `backend/app/workflow.py`, `test_workflow.py` |

All three are owner-approved, project-authored skills (
`source: "custom project skill"`, `license: "project-authored"` in
`skills-lock.json`).

## Upstream snapshots

Source URL, revision and license are recorded only where the snapshot contains
that metadata. "Not recorded" means the information was not found in the copy
and must not be guessed.

| Skill | Purpose (from SKILL.md) | Source / revision / license | Evidence of use in this repo |
|---|---|---|---|
| `agent-browser` | Browser automation CLI for agents | Not recorded | No recorded use |
| `brainstorming` | Explore intent before creative work | Not recorded | Used for `docs/superpowers/plans/2026-12-14-observability.md` plan (`PROGRESS.md`, 15.12) |
| `code-review` | Two-axis review: standards and spec | Not recorded | Internal self-review for #130 and local review of `docs/qa/oncall-responder.md`; no independent developer review |
| `codebase-design` | Deep-module design vocabulary | Not recorded | No recorded use |
| `domain-modeling` | Domain model, glossary and ADR discipline | Not recorded | No recorded use |
| `frontend-design` | Visual direction and UI design | Not recorded; `LICENSE.txt` in skill folder | #92 company page, #95 dark theme, #102 pricing UI, redesign passes (`PROGRESS.md`, `docs/redesign-report.md`) |
| `grill-me` | Structured questioning of a plan | Not recorded | No recorded use |
| `grill-with-docs` | Question a plan against project docs | Not recorded | No recorded use |
| `implement` | Bounded implementation workflow | Not recorded | #93 Telegram password reset (`PROGRESS.md`, 16.12) |
| `research` | Evidence lookup and synthesis | Not recorded | #127 CusDev synthesis matched against code/spec (`PROGRESS.md`, 17.12) |
| `skill-creator` | Create and refine skills | Not recorded; `LICENSE.txt` in skill folder | No recorded use |
| `subagent-driven-development` | Plan execution with isolated sub-agents | Not recorded | Referenced in `docs/superpowers/plans/2026-12-12-kezekai-booking-v1.md`; no recorded execution evidence |
| `systematic-debugging` | Reproduce and trace root causes | Not recorded | #102 Alembic/import conflict, observability routing fix, #130 rate-limit/E2E ordering (`PROGRESS.md`) |
| `tdd` | Test-first implementation | Not recorded | #24 payments, #102 pricing, #107 early slot, #111 email, #130 analytics, #135 profiles (`PROGRESS.md`) |
| `to-spec` | Turn a request into a spec | Not recorded | No recorded use |
| `triage` | Triage incoming issues and feedback | Not recorded | No recorded use |
| `verification-before-completion` | Run checks before reporting completion | Not recorded | Many entries in `PROGRESS.md` (#102, #107, #111, #130, #135) and `docs/qa/oncall-responder.md` |
| `web-design-guidelines` | Web interface guidelines | <https://github.com/vercel-labs/web-interface-guidelines/blob/434b7f91364665f2f733b310ec54809bf8f37937/command.md>, revision `434b7f91364665f2f733b310ec54809bf8f37937`, version 1.1.0, license not recorded in SKILL.md | Read during logo work; UI audit not required (`PROGRESS.md`, 16.12) |
| `webapp-testing` | Browser testing of web apps | Not recorded; `LICENSE.txt` in skill folder | #102 navigation/pricing checks, #130 browser paths, redesign checks (`PROGRESS.md`) |
| `writing-plans` | Write implementation plans | Not recorded | Plans `docs/plans/resend-email.md`, `early-slot-offer.md`, `2026-12-14-observability.md`, translations (#100) (`PROGRESS.md`) |

The `.agents/skills/` directory also contains `gstack`, described separately
below; it is not counted as one of the 20 upstream snapshots.

## gstack

The full upstream source snapshot is vendored at `.agents/skills/gstack/` from
`garrytan/gstack`, version `1.110.3.0`, revision
`dcd1627d952db2312b8102c971fa62ad8815a705`, MIT. This is source, not a
successfully generated Codex installation. Official setup was attempted and
blocked by a Git Bash initialization error; the four requested gstack slash
commands (`/office-hours`, `/plan-ceo-review`, `/plan-design-review`,
`/plan-eng-review`) were not run. The files in `docs/product/office-hours.md`,
`ceo-review.md`, `design-review.md`, `eng-review.md` and
`docs/product/gstack-retrospective/` are retrospective outputs, not evidence of
skill execution. See `docs/product/gstack-run.md`.

## Next verification work

1. Find original metadata for each local snapshot without changing files or
   assuming a likely same-name repository.
2. Verify source license/revision and retain notices before redistributing an
   upstream copy.
3. Record concrete skill use and checks in linked issues/PRs; keep QA evidence
   separate from instructions in a skill.
4. Add missing evidence for skills with no recorded use, or remove unused
   snapshots from the approved install.
5. Keep Issue #1 open until its acceptance criteria are verified.
