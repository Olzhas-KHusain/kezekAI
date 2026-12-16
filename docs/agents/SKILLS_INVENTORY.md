# Agent Skills Inventory

## Overview

KezekAI contains 24 skill directories:

- 20 owner-approved external skills.
- 3 custom project skills.
- 1 gstack source snapshot.

Nineteen external skills have been matched against upstream
GitHub revisions. Their sources, revisions, licenses,
and local paths are recorded in `skills-lock.json`.

Matching revisions were identified by comparing Git
objects. The original installation revisions remain unknown.

## Verified External Skills

| Skill | GitHub source | License | Purpose |
|---|---|---|---|
| agent-browser | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | Apache-2.0 | Browser automation and UI verification |
| brainstorming | [obra/superpowers](https://github.com/obra/superpowers) | MIT | Explore requirements and design alternatives |
| code-review | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Review implementation quality |
| codebase-design | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Improve codebase architecture |
| domain-modeling | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Define domain concepts and relationships |
| frontend-design | [anthropics/skills](https://github.com/anthropics/skills) | Apache-2.0 | Design frontend interfaces |
| grill-me | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Clarify requirements through questions |
| grill-with-docs | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Clarify decisions and document them |
| implement | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Implement specifications with tests and review |
| research | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Research primary sources and document findings |
| systematic-debugging | [obra/superpowers](https://github.com/obra/superpowers) | MIT | Diagnose root causes of software defects |
| tdd | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Test-driven development |
| verification-before-completion | [obra/superpowers](https://github.com/obra/superpowers) | MIT | Verify results before reporting completion |
| webapp-testing | [anthropics/skills](https://github.com/anthropics/skills) | Apache-2.0 | Browser-based web application testing |
| writing-plans | [obra/superpowers](https://github.com/obra/superpowers) | MIT | Create structured implementation plans |
| skill-creator | [anthropics/skills](https://github.com/anthropics/skills) | Apache-2.0 | Skill creation and evaluation |
| subagent-driven-development | [obra/superpowers](https://github.com/obra/superpowers) | MIT | Independent implementation and review |
| to-spec | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Specification preparation |
| triage | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Issue classification and preparation |

Exact matching commits and upstream paths are recorded
in [skills-lock.json](../../skills-lock.json).

## Provenance Verification

Verification performed on 2026-12-15 for Issue #1:

- Compared fifteen SKILL.md files against upstream Git blobs.
- Compared all 47 files across fifteen skill directories.
- Twelve directory trees matched upstream exactly.
- Three directory trees differed only in executable permissions
  at their selected matching upstream revisions.
- Restored executable permissions for four scripts:
  - brainstorming/scripts/start-server.sh
  - brainstorming/scripts/stop-server.sh
  - systematic-debugging/find-polluter.sh
  - webapp-testing/scripts/with_server.py
- Matched the existing webapp-testing copyright notice
  against a newer upstream revision.
- Preserved original upstream license texts.
- Validated skills-lock.json after updating fifteen entries.

Content verification does not establish successful
runtime execution or actual historical usage.

### Additional verification on 2026-12-16

- Verified four additional external skills and 40 files.
- Restored eleven executable permissions.
- Total: 19 verified external skills and 87 files.
- Automated verification completed successfully.
- Independently matched the Vercel guidelines reference
  against its pinned upstream revision.

## License Files

- [Agent Browser — Apache-2.0](licenses/agent-browser-LICENSE.txt)
- [Superpowers — MIT](licenses/superpowers-LICENSE.txt)
- [Matt Pocock Skills — MIT](licenses/mattpocock-skills-LICENSE.txt)
- [Frontend Design — Apache-2.0](../../.agents/skills/frontend-design/LICENSE.txt)
- [Webapp Testing — Apache-2.0](../../.agents/skills/webapp-testing/LICENSE.txt)

- [Skill Creator - Apache-2.0](../../.agents/skills/skill-creator/LICENSE.txt)

The copied upstream license texts are preserved without
modification. Full redistribution compliance has not
been independently established.

## Documented Actual Usage Evidence

The following usage records combine historical evidence from
[PROGRESS.md](../../PROGRESS.md) and new Issue #1 evidence reports.

| Skill | Recorded application | Evidence |
|---|---|---|
| brainstorming | Observability planning | [Issue #30](https://github.com/Olzhas-KHusain/kezekAI/issues/30), observability plan |
| frontend-design | V1 interfaces and public catalog | [Issue #12](https://github.com/Olzhas-KHusain/kezekAI/issues/12), [Issue #18](https://github.com/Olzhas-KHusain/kezekAI/issues/18) |
| writing-plans | V1 and observability implementation plans | Issues #12 and #30 |
| verification-before-completion | Build and implementation verification | Issues #12 and #30 |
| tdd | Booking rules and PostgreSQL tests | Issue #12 |
| webapp-testing | Browser acceptance testing | Issue #12 |
| systematic-debugging | FastAPI route compatibility diagnosis | Issue #30 |
| code-review | Independent Standards and Spec reviews using parallel Codex sub-agents | [Issue #1 Code Review Report](evidence/issue-1-code-review.md) |
| codebase-design | Architecture review and comparison of three independently proposed interfaces | [Issue #1 Codebase Design Report](evidence/issue-1-codebase-design.md) |
| agent-browser | Public website smoke testing and mobile viewport verification | [Issue #1 Agent Browser Report](evidence/issue-1-agent-browser.md) |
| research | OpenTelemetry incident diagnosis research using a fresh background agent and primary sources | [Issue #1 Research Report](evidence/issue-1-research.md) |

### Supporting artifacts

- [V1 implementation plan](../superpowers/plans/2026-12-12-kezekai-booking-v1.md)
- [Observability plan](../superpowers/plans/2026-12-14-observability.md)
- [V1 UI decisions](../product/v1-ui.md)
- [V1 QA report](../qa/v1.md)
- [V2 QA report](../qa/v2.md)
- [PR #14](https://github.com/Olzhas-KHusain/kezekAI/pull/14)

Eleven external skills have documented usage evidence:

- Seven historical usage records are project-reported.
- Three skills were directly exercised on 2026-12-15:
  code-review, codebase-design, and agent-browser.

The research skill was directly exercised on 2026-12-16.

Eight other provenance-verified external skills do not yet
have complete usage evidence.

### Partial usage evidence

The domain-modeling skill was used for domain analysis and
glossary preparation. Final domain decisions remain unresolved.
This skill is not included in the eleven completed usage records.

- [Domain Modeling Report](evidence/issue-1-domain-modeling.md)
- [Proposed Glossary](evidence/proposed-glossary.md)

## Runtime Dependencies and Limitations

| Skill | Dependency | Status |
|---|---|---|
| grill-me | grilling | Missing from project skill directories |
| grill-with-docs | grilling, domain-modeling | grilling missing; domain-modeling present |
| implement | tdd, code-review | Both present; execution not verified |
| research | Background agent with fresh context | Execution documented in Issue #1 Research Report |

Agent Browser CLI 0.45.1 and Chrome 159.0.8154.59
were installed locally for public UI smoke testing.
No new project runtime dependencies were added.

## Remaining External Skills

| Skill | Provenance status |
|---|---|
| web-design-guidelines | Bundled reference independently verified; wrapper provenance and license pending |

## Custom Project Skills

| Skill | Purpose | Documented usage |
|---|---|---|
| booking-rules | Booking, scheduling and reservation rules | Issue #12 |
| role-access | Authorization and tenant isolation | Issue #12; updated in Issue #19 |
| status-flow | Booking and job status transitions | Issue #12 |

All three skills are project-authored and stored under
`.agents/skills/`.

## gstack

The full upstream source snapshot is vendored at
`.agents/skills/gstack/`.

- Source: https://github.com/garrytan/gstack
- Version: 1.110.3.0
- Revision: dcd1627d952db2312b8102c971fa62ad8815a705
- License: MIT
- Status: vendored source snapshot; successful Codex setup
  subsequently reported by the project.
- Four V2 reviews are documented through read-only Codex CLI:
  office-hours, plan-ceo-review, plan-design-review,
  and plan-eng-review.

The original failed setup remains historical evidence.
Native slash-command execution and pre-code timing
are not independently verified.

See [gstack execution report](../product/gstack-run.md).

gstack is excluded from the external skill count.

## Remaining Work

- Verify provenance for the remaining external skills.
- Resolve missing runtime dependencies.
- Extend usage evidence beyond the eleven documented skills.
- Resolve outstanding domain-modeling decisions.
- Address the remaining skill categories requested in Issue #1.
- Verify remaining license and notice obligations.
- Keep Issue #1 open until its acceptance criteria
  are satisfied.

## Thematic Coverage Audit — 2026-12-16

Eight additional external skill candidates have been identified
for the remaining categories in Issue #1.

See [External Skills Candidate Audit](SKILLS_CANDIDATE_AUDIT.md)
for upstream revisions, estimated sizes, license findings,
and integration limitations.

The candidates are not installed and are excluded from
the verified external skill count.
