# KezekAI orchestrator Stage 1

This local engineering tool runs the approved [durable graph for Issue #9](../../docs/agents/issue-9-stage-1-durable-graph.md). All agent decisions, candidate IDs, token counts, and costs are simulated.

## Local setup

Use Node.js 24, npm, Docker Engine, and Docker Compose. Run these commands from the repository root in a private shell with tracing disabled. Use a fresh Compose project and volume for this schema. If the earlier Stage 1 container is using port 55439, stop that project and retain its volume and audit records.

```sh
cd tools/orchestrator
node --version
npm ci --ignore-scripts
npm run build

export COMPOSE_PROJECT_NAME=kezekai-issue9-hardened
ORCHESTRATOR_SETUP_PASSWORD="$(openssl rand -hex 24)" docker compose up -d --wait

runtime_password="$(openssl rand -hex 24)"
test_runtime_password="$(openssl rand -hex 24)"
ORCHESTRATOR_RUNTIME_PASSWORD="$runtime_password" ORCHESTRATOR_TEST_RUNTIME_PASSWORD="$test_runtime_password" \
  sh scripts/local-bootstrap.sh

docker compose exec -T postgres \
  psql -X -v ON_ERROR_STOP=1 -U orchestrator_setup -d kezekai_orchestrator < migrations/001_durable_graph.sql

docker compose exec -T postgres \
  psql -X -v ON_ERROR_STOP=1 -U orchestrator_setup -d kezekai_orchestrator_test < migrations/001_durable_graph.sql

export ORCHESTRATOR_DATABASE_URL="postgresql://orchestrator_runtime:$runtime_password@127.0.0.1:55439/kezekai_orchestrator"
export ORCHESTRATOR_TEST_DATABASE_URL="postgresql://orchestrator_test_runtime:$test_runtime_password@127.0.0.1:55439/kezekai_orchestrator_test"
unset runtime_password test_runtime_password
```

The setup password is scoped to the Compose invocation. Migrations use the setup identity through the local container socket. The CLI launcher passes only its runtime URL to Node. PostgreSQL grants each runtime role access to its designated database, and the two roles use separate credentials. Keep the runtime URLs in the private shell or an approved local credential store for later sessions.

Use the bootstrap script for each new volume. It uses psql to derive SCRAM verifiers on the client and checks the two accounts over TCP. Rerun it with the original password pair to verify or finish provisioning. A different pair fails the login check and leaves the original credentials in place. A partial or unexpectedly privileged role pair requires operator review. Apply the schema migration once per database. Use `docker compose stop` and `docker compose start` with the same project name to retain state. The CLI accepts only `127.0.0.1:55439` and the assigned database and runtime role pair. Use synthetic issue text because submitted requests, replies, and evidence persist.

## Operate a simulated run

```sh
npm run orchestrator -- --help
npm run orchestrator -- start --request test/fixtures/issue-9.json --scenario repair
npm run orchestrator -- worker --once --run <run-id>
npm run orchestrator -- status <run-id>
npm run orchestrator -- resume <run-id> --version <state-version> \
  --question <question-id> --answer test/fixtures/clarification.json
npm run orchestrator -- worker
npm run orchestrator -- events <run-id> --after 0
```

Copy the run ID from `start`, and the state version and question ID from `status`. In another terminal with the same database configuration, inspect status while the worker polls. Stop the worker with Ctrl-C after completion. A worker started without `--run` polls all eligible runs. For a focused demonstration, keep the run ID on every invocation so leftover runs do not consume its worker steps. An identical `start` returns the recorded run ID. To run the same fixture again, use a new idempotency key after the prior run is terminal.

For escalation, use `npm run orchestrator -- resume <run-id> --version <state-version> --decision retry --reason "<decision>"` if the status includes a retry node. Use `--decision close` to record a closure. `events` returns up to 100 entries per call. Supply the last sequence as `--after` for the next page.

## Verification

```sh
npm test
npm run test:integration
```

The integration suite requires both local runtime URLs to check cross-database denial. All workflow fixtures run in the test database and are scoped to a new run and synthetic issue number. Repeating the suite on the same database preserves prior audit data and ignores abandoned fixtures. The suite fails if PostgreSQL is unavailable or its major version differs from 17. It starts local CLI worker processes. The final case kills a worker after a persisted Developer claim, starts a replacement, waits approximately 45 seconds for lease recovery, and verifies one QA repair and a completed run. The test prints the run ID, key event sequence numbers, attempt count, and simulated usage. Query the evidence with the test database URL.

```sh
ORCHESTRATOR_DATABASE_URL="$ORCHESTRATOR_TEST_DATABASE_URL" \
  npm run orchestrator -- events <test-run-id> --after 0 --json
```

## Bootstrap log regression

Use a disposable Compose project and disposable credentials. Stop any other Stage 1 project using port 55439 first. The override enables verbose PostgreSQL logging for this test instance. Run from `tools/orchestrator/` with Node.js 24.

```sh
export COMPOSE_PROJECT_NAME="kezekai-issue9-bootstrap-$(openssl rand -hex 4)"
export COMPOSE_FILE=compose.yaml:test/bootstrap-logging.yaml
ORCHESTRATOR_SETUP_PASSWORD="$(openssl rand -hex 24)" docker compose up -d --wait

runtime_password="$(openssl rand -hex 24)"
test_runtime_password="$(openssl rand -hex 24)"
ORCHESTRATOR_RUNTIME_PASSWORD="$runtime_password" ORCHESTRATOR_TEST_RUNTIME_PASSWORD="$test_runtime_password" \
  npm run test:bootstrap
```

The test inspects PostgreSQL logs in memory and reports only assertions. It checks a successful bootstrap, a repeat with the original and replacement credentials, and a database-side failure after both password changes were attempted. Treat the verbose logs as private because statement logging can record SCRAM verifiers. After a passing bootstrap test, apply the migrations and set the two runtime URLs as above to run the full integration suite against this project.

If Node 26 is installed locally, a separate Node 24 binary can run the compiled tests with `node --test dist/test/unit.test.js` and `node --test dist/test/integration.test.js`. TypeScript checks against Node 24 API types. Stage 1 invokes no real agents and performs no external publishing or deployment.

## Stage 2 fixture mode

Apply `migrations/002_stage2_execution.sql` and then `migrations/003_stage2_precommit_lease.sql` to both Stage 1 databases with the same setup identity and `psql -X -v ON_ERROR_STOP=1` used for migration 001. If 002 is already applied, apply 003 only. Existing Stage 1 commands continue to select Stage 1 runs. The [Stage 2 specification](../../docs/agents/issue-9-stage-2-real-execution.md) defines the restricted execution contract, current lease limitations, and live prerequisites.

A separate fixture run can read a public KezekAI issue. The request JSON is the local operator's authorized engineering scope. Keep the private workspace root for the duration of the run so repair and recovery can reconstruct candidates.

```sh
fixture_root="$(mktemp -d)"
npm run orchestrator -- start-fixture --request test/fixtures/issue-9.json --workspace-root "$fixture_root"
npm run orchestrator -- worker --mode fixture --run <run-id> --workspace-root "$fixture_root"
npm run orchestrator -- status <run-id>
npm run orchestrator -- events <run-id> --json
```

The issue fixture requires a clarification response before agent fixtures run. Use the existing `resume` command and then keep the worker focused on that run. The worker uses a local Git tree and a trusted static verifier. No provider call or GitHub write takes place.

```sh
npm run test:stage2
npm run test:stage2:integration
```

The Stage 2 integration suite requires the migrated disposable test database. It uses fake provider events and fake GitHub responses.

For the optional Codex wire-format probe, mount the official Linux 0.177.3 binary directory as `/fixture-codex` and use a disposable network-disabled container. The test refuses a routable network interface and sends no authentication material.

```sh
docker run --rm --pull=never --network none --cap-drop ALL \
  --security-opt no-new-privileges --user 1000:1000 --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,mode=1777 \
  -v "$PWD/test/codex-gateway-probe.mjs:/probe.mjs:ro" \
  -v "$codex_binary_directory:/fixture-codex:ro" \
  node:24 node /probe.mjs /fixture-codex/codex
```
