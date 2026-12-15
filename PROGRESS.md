# Project Progress

**Last updated:** 2026-12-15

## Current phase

V1 planning and product discovery. The web application has not started because the course requires customer validation and an approved design before product code.

## Completed

- Created the public GitHub repository `Olzhas-KHusain/kezekAI`.
- Added initial repository documentation: README.md, SPEC.md, PROGRESS.md, PLAN.md, and AGENTS.md.
- Recorded the product direction as a configurable service-business operations platform.
- Recorded that the initial target segment, stack, integrations, and feature scope still need decisions and validation.
- Installed 20 approved upstream skills under .agents/skills/; source and revision data are recorded in skills-lock.json.
- Removed the obsolete root SKILLS.md placeholder in [PR #3](https://github.com/Olzhas-KHusain/kezekAI/pull/3), closing [Issue #2](https://github.com/Olzhas-KHusain/kezekAI/issues/2).
- Added booking-rules, role-access, and status-flow project skills under .agents/skills/ in [PR #6](https://github.com/Olzhas-KHusain/kezekAI/pull/6), closing [Issue #5](https://github.com/Olzhas-KHusain/kezekAI/issues/5).
- Created [Issue #10](https://github.com/Olzhas-KHusain/kezekAI/issues/10) to track the V1 roadmap, owner-intervention log, and design/validation gates.
- Drafted the V1 design and roadmap and created equivalent office-hours, CEO, design, and engineering reviews using installed project skills; these remain unapproved and make no claim of market validation.

## In progress

- Review the V1 roadmap and respond to the blockers in `docs/OPEN_QUESTIONS.md`.
- Confirm the first segment and collect genuine customer evidence before product coding.
- Approve/revise the V1 design and select the stack before implementation.

## Not started

- No application features or production infrastructure have been implemented.
- No customer interviews, demand experiments, or pilot results are recorded yet.
- No third-party APIs have been integrated.
- Planning artifacts have used the `brainstorming`, `frontend-design`, `writing-plans`, and project `booking-rules`, `role-access`, and `status-flow` skills; the product application code and product test harness are not present.
- The V1 design proposal is draft only; owner approval and product-validation evidence are pending.
- The 20 approved upstream skills are installed in the original local checkout but are not all tracked on GitHub `main`; review/integration remains open in [Issue #1](https://github.com/Olzhas-KHusain/kezekAI/issues/1).
- No load tests or deployment evidence exist yet.

## Issue #9 Stage 1 durable graph

- Implemented on `feature/9-orchestrator` for [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9). See the [approved specification](docs/agents/issue-9-stage-1-durable-graph.md) and [setup and verification commands](tools/orchestrator/README.md).
- `npm test` on Node 26.13.0 and `node --test dist/test/unit.test.js` on Node 24.24.0 each passed 9 tests. `npm run test:integration` on Node 26.13.0 and `node --test dist/test/integration.test.js` on Node 24.24.0 each passed 8 tests with PostgreSQL 17.12. Final runs had zero failures and zero skips. The initial sandboxed registry and loopback requests failed, and initial build and CLI test-harness errors were corrected before the passing runs.
- The process-kill demo completed runs `2427daa5-3e6f-4777-8331-e58d50e1a410` on Node 26 and `56bf2d63-0abe-48ad-adea-65c7b55f83b6` on Node 24. Both local audit traces recorded lease recovery at event 16, one QA repair at event 23, and completion with the second synthetic candidate at event 29. Each trace recorded 9 attempts, 2,500 simulated tokens, and $0.025 simulated cost. These figures come from the mock budget ledger.
- Applied the final migration with `psql -X -v ON_ERROR_STOP=1` to a fresh disposable local database and verified all five tables. `docker port kezekai-issue9-postgres-1 5432/tcp` reported `127.0.0.1:55439`. Integration tests verified runtime privilege restrictions, stale-worker fencing, and rollback. `npm audit --audit-level=high` reported zero known dependency vulnerabilities.
- Execution in this stage used deterministic mocks and a local database only. Real agent usage, product features, release automation, and deployment evidence remain outside Stage 1.

### Stage 1 QA remediation (2026-12-14)

- Fixed the reported budget-policy, credential isolation, escalation, Unicode, interrupted-run, and whitespace findings on `feature/9-orchestrator`. The [Stage 1 implementation and operator guide](tools/orchestrator/README.md) records the hardened local bootstrap and fresh-volume setup.
- Node 24.24.0 ran `npm test` with 10 passes and `npm run test:integration` twice against the same PostgreSQL 17.12 test database, with 18 passes per run and zero failures or skips. Regressions exercised denied policy writes and cross-database logins, setup-environment isolation, all four execution budgets independently, denial after one operator retry, Architect clarification, and invalid Unicode.
- Applied `001_durable_graph.sql` with `psql -X -v ON_ERROR_STOP=1` to both databases in a new Compose project. PostgreSQL rejected a changed token limit even under the setup identity. The local instance reported `127.0.0.1:55439` and kept the previous test volume intact.
- Restart demos `8150c0f6-7c72-4c7e-81ef-87ee70672515` and `bec41829-a26a-4f98-95e2-ad39ea85b1ce` recovered a worker killed after its Developer claim. Both ignored a separate expired lease, recorded recovery at event 16, one repair at event 23, and completion at event 29. Each recorded 9 attempts, 2,500 simulated tokens, and $0.025 simulated cost. No provider calls were made.
- `npm audit --audit-level=low` reported zero known vulnerabilities. `git diff --check`, the changed-file whitespace and common secret-pattern scan, launcher shell syntax, and Compose configuration validation passed.

### Stage 1 bootstrap log remediation (2026-12-14)

- Bootstrap now passes runtime passwords only to psql's client-side SCRAM password prompts. PostgreSQL receives verifiers, and both runtime roles are created in one transaction. Repeating bootstrap preserves the original credentials and checks both logins over TCP SCRAM.
- On Node 24.24.0 with a fresh disposable PostgreSQL 17.12 Compose instance, `npm run test:bootstrap` passed all 4 cases. Statement and error logging remained enabled. The tests covered invalid input, a database-side failure after both password writes, successful setup, and repeated setup with original and replacement credentials. The first run revealed a loopback trust rule and a log assertion that expected `ALTER ROLE` instead of the PostgreSQL client’s `ALTER USER`. After correcting the authentication setup and assertion, a final full-log scan found no plaintext disposable runtime passwords and printed only the result.
- Fresh `001_durable_graph.sql` migrations succeeded in both isolated databases. `npm test` passed 10 unit tests and `npm run test:integration` passed 18 integration tests with zero failures or skips. Restart trace `f230c27f-3763-4221-a345-c3279f2c59ae` recovered at event 16, repaired once at event 23, and completed at event 29. It recorded 2,500 simulated tokens and $0.025 simulated cost. No real agent execution was used.
- `npm audit --audit-level=low` reported zero known vulnerabilities. Git and changed-file whitespace checks, the common secret-pattern scan, shell syntax, and Compose validation passed. The disposable PostgreSQL instance was stopped and its evidence retained for independent QA.

### Independent Stage 1 QA approval

- The third-round independent QA and Security Review returned **PASS** for [Issue #9 Stage 1](https://github.com/Olzhas-KHusain/kezekAI/issues/9). The owner reported 32 passing tests, zero failures, zero skips, and no remaining security or functional findings in the reviewed scope. The owner approved committing and pushing Stage 1 to the feature branch.
- The final local verification used Node.js 24.24.0 and PostgreSQL 17.12 with SCRAM. It passed 10 unit, 4 bootstrap log regression, and 18 integration tests with zero failures or skips. Node.js 26.13.0 was also tested during the earlier Stage 1 compatibility pass recorded above.
- The restart and QA repair workflows used deterministic mock agents. The final demo recorded 2,500 simulated tokens and $0.025 simulated cost. There were zero real agent executions, provider tokens, or provider charges.

## Issue #9 Stage 2 fixture implementation

- Implemented the [Stage 2 execution contracts](docs/agents/issue-9-stage-2-real-execution.md) on `feature/9-orchestrator`. Added a read-only GitHub intake adapter, versioned fixture routing, immutable issue and base snapshots, an additive request-budget ledger, and isolated Git tree creation with independent verification. Stage 1 runs retain their existing simulated route and database controls.
- On Node.js 24.24.0 and fresh disposable PostgreSQL 17.12 with SCRAM, migrations 001 and 002 applied to both local databases. The Stage 1 baseline passed all 32 tests using `npm test`, `npm run test:bootstrap`, and `npm run test:integration`. Stage 2 passed 7 unit and 7 database integration tests using `npm run test:stage2` and `npm run test:stage2:integration`. No test failed or was skipped in these final suites.
- Stage 2 fixture run `6d9b4a0a-bf3b-491e-8cc8-309e1c7c97ed` completed after one independent QA repair on Git tree `b28386b19f11d270b906c61f95db180bc52ea849`. The six fake requests recorded 480 **simulated tokens** and $0.00162 **simulated cost**. Recovery tests held unresolved reservations, prevented stale settlement and replay, and rejected direct database writes that would bypass the budget or rewrite settlement evidence.
- Confirmed installed Codex CLI 0.177.3 and its supported options using local help. The matching Linux build passed the loopback Responses probe in a non-root, network-disabled container with no credentials. It sent a schema and produced the expected final output and usage events. The public Issue #9 intake adapter passed an anonymous GET. CLI fixture smoke run `fa59351b-0227-4f66-aec2-2dac8ff69538` then completed with one repair and the same Git tree and simulated usage. The initial smoke attempt stopped at GitHub intake. A clean-environment read and the full retry passed. The dependency audit reported zero known vulnerabilities. The final disposable PostgreSQL log scan verified SCRAM evidence with no plaintext runtime passwords. The test container was stopped with its evidence retained.
- Live execution is disabled. The offline probe did not run generated code or prove the isolation, request-level enforcement, or cancellation behavior of a live gateway. No billable requests, real agent execution, provider tokens, or provider charges occurred. Independent QA and approval of the live prerequisites remain pending.

### Stage 2 independent QA remediation

- The independent review returned **FAIL**. Added three tests that reproduced the findings before the fixes: the runtime role settled an expired request without an audit event, an approved candidate carried a Git-ignored extra file, and a fixture result advanced the run after its deadline.
- PostgreSQL now owns fixture request settlement and its audit write. The function checks the original lease owner, epoch, state version, private capability, and execution and lease deadlines. Tests deny direct writes, forged settlement audits, stale or mismatched leases, and settlement delayed past expiry. Workspace validation compares filesystem contents and modes before and after the edit, including Git-ignored paths. Timeout tests verify escalation and preserve observed elapsed milliseconds separately from the budget charge.
- Applied migrations 001 and the amended 002 to fresh local databases with PostgreSQL 17.12 and SCRAM. On Node.js 24.24.0 all five suites passed with zero failures or skips: `npm test` (10), `npm run test:bootstrap` (4), `npm run test:integration` (18), `npm run test:stage2` (8), and `npm run test:stage2:integration` (12), for 52 total. An intermediate run exposed old permission expectations in the regression harness; the corrected run used runtime-allowed row locks for contention.
- Fixture run `b3f383bc-b208-48f8-9aff-82d5b00d76f8` completed with one repair, 480 simulated tokens, and $0.00162 simulated cost. Stage 1 recovery run `dd5d5a31-fdf2-4e2a-9dec-547ead2197ad` also completed with one repair. Live execution stayed disabled. No real provider or credential was used. Final whitespace and common secret-pattern checks passed, and disposable logs confirmed SCRAM without plaintext runtime passwords. Independent QA is pending.

### Stage 2 long-running recovery regression (2026-12-15)

- The second independent QA review confirmed the previous three fixes and all 52 tests, and identified an elapsed-milliseconds overflow during recovery. Reproduced the old PostgreSQL integer cast failure for a 30-day interval. The recovery query now returns double-precision milliseconds, preserving the numeric audit field. The new regression records at least 2,592,000,000 ms, marks the attempt abandoned, releases its reservation, and schedules a retry while charging the original 30,000 ms reservation.
- Verified on Node.js 24.24.0 and fresh local PostgreSQL 17.12 with SCRAM. All five suites passed with zero failures or skips: `npm test` (10), `npm run test:bootstrap` (4), `npm run test:integration` (18), `npm run test:stage2` (8), and `npm run test:stage2:integration` (13). The 53 tests include the complete 32-test Stage 1 baseline. Live execution stayed disabled. All agent activity and usage were simulated.

### Stage 2 handoff status

- **Developer verification.** All five suites passed on Node.js 24.24.0 and PostgreSQL 17.12 with SCRAM. The final count was **53 passed, zero failures, and zero skips**, including the 32-test Stage 1 baseline.
- **Independent QA.** The latest recovery fix was reviewed. The focused code review identified no new confirmed blockers. Final independent test execution remains incomplete, so the independent QA verdict is pending.
- Live execution remains disabled. The Stage 2 changes await approval on `feature/9-orchestrator`, and Issue #9 remains open.

## Evidence policy

Update this file when work is actually completed. Add links to issues, pull requests, commits, reports, and demos where available. Never mark planned work as completed or enter fabricated metrics.
