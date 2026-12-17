# Issue #9 Stage 1 durable graph

Approved Stage 1 specification for [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9). Build a local operator CLI and a foreground TypeScript worker on Node.js 24 and PostgreSQL 17. Keep the implementation in [tools/orchestrator](../../tools/orchestrator/README.md). Product implementation remains gated by the V1 validation and design decisions.

## Workflow and contracts

The state is a discriminated union. A runnable checkpoint contains the node and its accumulated context. Clarification and escalation checkpoints record the operator decision needed and which continuations are available. The transition function consumes structured outcomes. A separate lease controls execution.

| State | Conditional transitions |
|---|---|
| Intake | Valid labeled engineering request with the required detail advances to PM. Missing detail waits for clarification. Duplicate, unnecessary, or product scope closes with a reason. Owner decision escalates. |
| Waiting for clarification | An operator replies to the active question and matching state version. The worker returns to intake. An expired question closes. A third clarification request escalates. |
| PM | Valid scope and acceptance criteria advance to Architect. |
| Architect | A valid plan and verification steps advance to Developer. A question returns through clarification. |
| Developer | A new synthetic candidate advances to QA/Security. |
| QA/Security | A pass for the recorded candidate completes the run. A fixable finding returns to Developer once. A blocking finding, repeated repair, or invalid candidate escalates. |
| Escalated | An operator can close or retry the recorded node when the reason is recoverable, the budget permits it, and the run has an unused operator retry. |
| Completed or closed | Terminal and available for inspection. |

In every runnable state, a transient failure can defer the same node for one automatic retry. Malformed and unexpected outputs, policy blocks, and exhausted budgets escalate. Completion represents a successful local simulation only. The graph version, policy version, and checkpoint format are checked at execution.

### Intake and human decisions

Use an operator-provided JSON file with a repository, issue number, issue labels, classification, title, summary, and idempotency key. Desired outcome and observable acceptance criteria are required to enter PM. The Stage 1 policy requires the KezekAI repository and the `orchestrator` issue label. Intake metadata comes from the operator. A duplicate reference must identify a recorded run in the configured repository.

Use the normalized request and scenario digest to distinguish identical submissions from idempotency-key conflicts. PostgreSQL allows only one open run per repository and issue, including while the run awaits a human. The CLI accepts clarification answers only for the current question and requested fields. Operator actions use the local OS username for attribution. This is a trusted-local-operator model.

## Persistence and execution

| Table | Purpose |
|---|---|
| `runs` | Submission, current state and version, graph and policy versions, availability, clarification counter and deadline, and fenced worker lease. |
| `run_checkpoints` | Immutable versioned state with the last completed node, candidate ID, and bounded transition evidence. Clarification replies are preserved in checkpoints. |
| `run_events` | Immutable per-run audit sequence. Records decisions, lease claims and recovery, usage settlement, retries, and terminal transitions. |
| `run_budgets` | Per-run limits, counters, and charged and reserved usage. Database constraints fix the Stage 1 limits. Runtime identities can insert only the run ID and update only counters and usage totals. |
| `run_attempts` | Attempt identity, source state version, lease epoch, reservation, outcome, and settlement. At most one attempt can be running per run. |

Claim a runnable row with a short PostgreSQL transaction and reserve budget before dispatch. Adapters run outside the transaction. Finishing a step validates the state version, lease owner, epoch, and database deadline. Usage, state, checkpoint, and audit events settle atomically. A retry retains the prior checkpoint and records its future availability. Persist and display an operator retry only when the reason permits it, the one-time allowance remains unused, and the next attempt fits all execution budgets. Validate the same conditions when accepting the action.

On restart, recover an expired claim by marking the attempt abandoned and charging its reservation conservatively. Retry from the committed checkpoint when eligible. The previous worker cannot advance the run after reassignment. Graceful shutdown stops claiming work and lets the active step settle within its deadline.

| Policy | Limit |
|---|---|
| Automatic retries | One per node visit with a 1-second delay |
| QA repairs | One per run |
| Human retry | One per run for an explicitly recoverable escalation |
| Clarification | Two rounds, each with a 24-hour reply window |
| Execution | 12 attempts, 30 seconds per attempt, 45-second lease, 120 seconds cumulative execution |
| Simulated usage | 20,000 tokens and 1,000,000 microdollars per run |

## Operator surface and verification

The CLI supports `start`, `status`, `events`, `resume`, and `worker`. The worker can process one step per invocation or poll until signaled. Run-scoped workers isolate restart demos from old fixtures and leave their audit records intact. PM, Architect, Developer, and QA/Security adapters return deterministic fixtures. The implementation has no provider, GitHub, deployment, or product-data adapter. All fixture outcomes and usage are tagged as simulated.

Use TypeScript, Node's CLI parser and test runner, `pg`, Zod, and Docker Compose with PostgreSQL 17. Bind the database to loopback and separate normal runs from the integration database. Use an administrator identity for schema setup and separate restricted runtime identities with database-level isolation for normal and test execution. Start the CLI with an environment containing only the assigned runtime URL. Reject NUL and unpaired surrogates during request, reply, operator reason, and model-result validation. Pass runtime passwords to the psql password prompt so it sends SCRAM verifiers to PostgreSQL. Repeating bootstrap preserves the original credentials and verifies them over SCRAM. Keep local passwords out of repository files and output. Verify the successful, failed, and repeated paths against a disposable instance with statement logging enabled.

Stage 1 acceptance requires passing unit and PostgreSQL integration tests, including concurrency, transactional rollback, stale replies, stale workers, budget exhaustion, and role privileges. The end-to-end test must kill a CLI worker after it claims a Developer attempt, start its replacement, recover after lease expiry, and verify the second synthetic candidate after one QA repair. The focused README contains setup and verification commands. Verified results belong in [PROGRESS.md](../../PROGRESS.md).
