# Issue #9 Stage 2 execution contracts

This specification covers the approved [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9) work on top of the independently verified [Stage 1 graph](issue-9-stage-1-durable-graph.md). Stage 2 exercises the execution boundary with deterministic fixtures. Live execution is disabled. The deliverable is an issue-linked local candidate and verification record. Remote publication, PR creation, and deployment remain separate work.

## Workflow

| Node | Contract |
|---|---|
| Intake | A local operator submits an engineering request. The GitHub adapter makes one anonymous GET to the fixed public KezekAI repository, verifies the open issue and required label, rejects PRs, and persists its issue ID, timestamp, and digest. Issue text never supplies commands, file permissions, or authorization. |
| PM | The node validates a scope and bounded acceptance criteria. Its contract supports clarification and blocking outcomes. |
| Architect | The fixture plan can allow exactly `docs/agents/stage-2-demo.md` and the trusted `demo-content` check. Structured validation rejects other paths and arbitrary command strings. |
| Developer | A trusted template edits a snapshot of the pinned base. The Git wrapper verifies the complete diff and creates an immutable candidate tree SHA. Repairs start from the recorded candidate in a new snapshot. |
| QA/Security | A separate snapshot reconstructs the candidate and verifies its SHA before running the trusted static check. A fixture verdict cannot override a failed check. The graph routes a fixable result to one Developer repair. |

The fixture worker is scoped to one run. The CLI rechecks the issue identity, timestamp, and digest before agent steps and escalates when the issue changes or cannot be verified. Existing Stage 1 runs stay on policy version 1 and cannot be claimed by fixture workers. Stage 2 uses policy version 2, the same PostgreSQL checkpoint and lease machinery, and a separate request ledger.

## Workspace and evidence

Keep the Git object store private and separate from each snapshot. The source checkout is read by Git at the pinned commit. Stage 2 creates candidate trees in disposable local Git stores and persists only the approved file bytes keyed by tree SHA. The QA snapshot recomputes that SHA from the original base and stored bytes before verification. Compare filesystem manifests before and after the edit, including ignored files, directories, permissions, and file contents. Allow changes only to the approved file. Reject nested Git metadata, symlinks, and hardlinked or special files.

Developer and QA fixture snapshots stream the pinned Git archive into the private scratch directory with backpressure. The transfer accepts at most 256 MiB of uncompressed tar data and runs for at most 15 seconds or until the fixture attempt deadline, whichever comes first. Both processes must exit successfully before validation or editing begins. On failure, timeout, or cancellation, the orchestrator stops both children, waits for them to close, and removes the scratch directory. Child output other than the archive stream is discarded. Other Git commands retain their 4 MiB output and five-second timeout limits. See the [archive compatibility record](issue-9-stage-2-archive-compatibility.md).

The verifier provides a check ID, result, duration, and candidate SHA in the workflow audit and checkpoint. This fixture uses a trusted static check. No generated shell commands or arbitrary repository code run. The fixture workspace controls do not establish a security sandbox for a live agent. Before any live execution, prove an approved sandbox keeps provider, GitHub, database, and host credentials unavailable to agent-controlled code.

## Requests, usage, and recovery

Before dispatching a fixture request, reserve its input count, output ceiling, and worst-case simulated cost in PostgreSQL. Serialize this with the active run row and fence it to the attempt and lease epoch. The fixture caps are 20,000 tokens and 100,000 simulated microdollars per run, alongside the existing attempt, repair, and time ceilings. The ledger includes cached and reasoning token subcounts without counting either category twice. All fixture counts and fixture rate-card prices are simulated.

Stage 2 settlement runs through a PostgreSQL function. Runtime identities cannot update the request ledger directly or insert settlement audit events. PostgreSQL checks the original lease owner, epoch, state version, private capability, and both deadlines while holding the run lock. PostgreSQL writes the settlement and canonical audit in the same transaction and rechecks the deadline after the audit write. An expired attempt with no outstanding dispatch can use the existing transient retry. An interrupted dispatch without confirmed settlement retains its reservation, is recorded as unknown, and escalates without replay. Runtime database grants preserve the separate SCRAM-backed identities and Stage 1 budget authority.

The worker checks monotonic elapsed time after the fixture adapter returns, including after request settlement. The database completion path checks its execution deadline again after writing the proposed transition. If time expires during that transaction, it rolls back the transition and records an escalation while the lease is still valid. If the lease has expired, recovery owns the outcome. The audit records elapsed milliseconds since claim as a number that supports values above the 32-bit integer limit. The exact stop time of an interrupted process is unknown, and the budget charge stays bounded by the reservation. A regression test verifies recovery and retry scheduling for a 30-day-old attempt.

### Current fixture lease verification limits

Migration 003 adds a deferred PostgreSQL guard for worker finalization. It checks the lease deadline from before the run's lease was cleared, using the original attempt epoch and state version. When pre-commit verification finds an expired lease, PostgreSQL rolls back the worker transaction and recovery can take over. Recovery itself marks the attempt abandoned and can release the expired lease. This covers expiry between the final application query and PostgreSQL's pre-commit check in the fixture worker path.

PostgreSQL pre-commit verification precedes WAL flush, so a stall can still make an authorized transition durable after the wall-clock deadline. The execution deadline retains its final application-query check. Direct SQL callers can also force a deferred constraint to run early with `SET CONSTRAINTS ... IMMEDIATE`. Request settlement still has a separate gap in an explicit runtime transaction. Its function checks both deadlines after writing the audit, but the caller can delay committing the settlement and audit until after expiry. The wall-clock durability requirement and overall Stage 2 acceptance remain open.

The canonical database evidence is the issue snapshot, base SHA, candidate SHA, check results, and usage events. Stage 2 does not create a local commit or modify a remote ref.

## Codex compatibility and activation gate

Local help for `codex-cli 0.177.3` confirms `codex exec`, stdin prompts, `--json`, `--output-schema`, `--output-last-message`, `--ephemeral`, and the read-only and workspace-write sandbox modes. `codex login --help` identifies supported credential inputs. Official documentation describes API-key automation and custom endpoint configuration. The fixture parser checks the documented JSONL completion and usage envelope. No login status, credential file, API key, or live provider response is needed for this verification. [Codex non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode) · [Codex configuration](https://learn.chatgpt.com/docs/config-file/config-advanced)

The matching Linux build completed the loopback Responses protocol probe in a disposable container with no external network and no credentials. It made one anonymous fake inference request, sent the output schema, and produced the expected final message and usage event. This establishes the tested CLI transport path. Before approving real execution, prove that the approved runner can send all inference through the deployed budget-enforcing gateway, with no bypass, and verify request ceilings, cancellation, and usage settlement for the approved model. Approve the runner isolation, provider project, model, price policy, and spend limits separately. The current registry exposes only Stage 1 and Stage 2 fixtures. The harness test does not run generated commands or verify a live sandbox.

## Acceptance and commands

From `tools/orchestrator/` on Node 24, run `npm test`, `npm run test:bootstrap`, `npm run test:integration`, `npm run test:stage2`, and `npm run test:stage2:integration`. Apply `001_durable_graph.sql`, `002_stage2_execution.sql`, and `003_stage2_precommit_lease.sql` in order to both fresh local databases after bootstrap. Keep earlier disposable Stage 2 test volumes intact if they are needed for audit. The Stage 2 suites use fake GitHub responses and fake provider events. Regressions cover direct runtime SQL settlement after expiry, invalid lease credentials, forged audit writes, ignored files, and deadlines crossed during request settlement or run finalization. Record simulated evidence and live blockers in [PROGRESS.md](../../PROGRESS.md).

Historical developer verification of the original archive fix used Node.js 24.24.0 and disposable PostgreSQL 17.12 with SCRAM. All five suites passed on an isolated Git snapshot of the integrated checkout, with 59 passed, zero failed, and zero skipped. The snapshot produced a 116,992,000-byte archive and the full fixture workflow completed one QA repair. Independent QA remains pending. See the [archive verification details](issue-9-stage-2-archive-compatibility.md#historical-local-verification).

The current 256 MiB archive revision has 64 reported local test passes, zero failures and zero skips. See the [current archive revision and verification evidence](issue-9-stage-2-archive-compatibility.md#archive-ceiling-revision--2026-12-16). Overall Stage 2 acceptance remains open.
