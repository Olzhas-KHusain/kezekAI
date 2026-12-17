import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { before, test } from 'node:test';

const project = process.env.COMPOSE_PROJECT_NAME;
const runtime = process.env.ORCHESTRATOR_RUNTIME_PASSWORD;
const testRuntime = process.env.ORCHESTRATOR_TEST_RUNTIME_PASSWORD;
if (!project?.startsWith('kezekai-issue9-bootstrap-') || !runtime || !testRuntime) {
  throw new Error('Use a fresh disposable bootstrap Compose project and disposable runtime passwords.');
}
const alternate = randomBytes(24).toString('hex');
const passwords = [runtime, testRuntime, alternate];
const compose = ['compose', '-f', 'compose.yaml', '-f', 'test/bootstrap-logging.yaml'];

function command(bin: string, args: string[], env = process.env) {
  const result = spawnSync(bin, args, { env, encoding: 'utf8', timeout: 15_000, maxBuffer: 8 * 1024 * 1024 });
  assert.ok(!result.error, 'Local test command did not complete.');
  const output = (result.stdout ?? '') + (result.stderr ?? '');
  assert.ok(passwords.every((password) => !output.includes(password)), 'Plaintext credential detected in captured output.');
  return { status: result.status, output };
}

function sql(statement: string) {
  const result = command('docker', [...compose, 'exec', '-T', 'postgres', 'psql',
    '-XAtw', '-v', 'ON_ERROR_STOP=1', '-U', 'orchestrator_setup', '-d', 'kezekai_orchestrator', '-c', statement]);
  assert.equal(result.status, 0, 'Bootstrap fixture SQL failed.');
  return result.output.trim();
}

function bootstrap(main = runtime, testPassword = testRuntime) {
  return command('sh', ['scripts/local-bootstrap.sh'], {
    ...process.env, COMPOSE_FILE: 'compose.yaml:test/bootstrap-logging.yaml',
    ORCHESTRATOR_RUNTIME_PASSWORD: main, ORCHESTRATOR_TEST_RUNTIME_PASSWORD: testPassword,
  });
}

function logs() {
  const result = command('docker', [...compose, 'logs', '--no-color', 'postgres']);
  assert.equal(result.status, 0, 'Could not read disposable PostgreSQL logs.');
  assert.ok(result.output.includes('kezekai_bootstrap_log_probe'), 'Statement logging did not capture the probe.');
  return result.output;
}

function passwordWrites(output: string) {
  return (output.match(/statement: ALTER (?:USER|ROLE) "?(?:orchestrator_runtime|orchestrator_test_runtime)"? PASSWORD /gi) ?? []).length;
}

before(() => {
  assert.equal(sql("SELECT current_setting('server_version_num')::int / 10000 || ':' || current_setting('log_statement') || ':' || current_setting('log_min_error_statement')"), '17:all:error');
  assert.equal(sql("SELECT count(*) FROM pg_roles WHERE rolname IN ('orchestrator_runtime', 'orchestrator_test_runtime')"), '0');
  assert.equal(sql("SELECT count(*) FROM pg_database WHERE datname = 'kezekai_orchestrator_test'"), '0');
  sql("SELECT 'kezekai_bootstrap_log_probe'");
});

test('invalid credentials are rejected before issuing bootstrap SQL', () => {
  const writesBefore = passwordWrites(logs());
  assert.equal(bootstrap(runtime, runtime).status, 2);
  assert.equal(passwordWrites(logs()), writesBefore);
});

test('a PostgreSQL failure after setting passwords rolls back role creation without leaking plaintext', () => {
  sql('CREATE ROLE bootstrap_fixture_owner NOLOGIN');
  sql('CREATE DATABASE kezekai_orchestrator_test OWNER bootstrap_fixture_owner');
  const writesBefore = passwordWrites(logs());
  try {
    const result = bootstrap();
    assert.notEqual(result.status, 0, 'Expected bootstrap to reject the unexpected database owner.');
    assert.ok(result.output.includes('Unexpected owner for a Stage 1 database'), 'Expected the database-side failure.');
    const report = logs();
    assert.ok(report.includes('Unexpected owner for a Stage 1 database'), 'Expected PostgreSQL to log the failure.');
    assert.equal(passwordWrites(report) - writesBefore, 2, 'Expected both password writes before the failure.');
    assert.equal(sql("SELECT count(*) FROM pg_roles WHERE rolname IN ('orchestrator_runtime', 'orchestrator_test_runtime')"), '0');
  } finally {
    sql('DROP DATABASE kezekai_orchestrator_test');
    sql('DROP ROLE bootstrap_fixture_owner');
  }
});

test('successful bootstrap logs the SQL but never plaintext and both accounts use SCRAM', () => {
  const writesBefore = passwordWrites(logs());
  assert.equal(bootstrap().status, 0, 'Fresh bootstrap failed.');
  const report = logs();
  assert.equal(passwordWrites(report) - writesBefore, 2, 'Expected both password writes in PostgreSQL logs.');
  for (const role of ['orchestrator_runtime', 'orchestrator_test_runtime']) {
    assert.ok(report.includes('identity="' + role + '" method=scram-sha-256'), 'Expected a SCRAM login for each role.');
  }
  assert.equal(sql("SELECT count(*) FROM pg_authid WHERE rolname IN ('orchestrator_runtime', 'orchestrator_test_runtime') AND rolpassword LIKE 'SCRAM-SHA-256$%'"), '2');
});

test('repeated bootstrap retains existing credentials and rejects a replacement pair without logging plaintext', () => {
  const writesBefore = passwordWrites(logs());
  assert.equal(bootstrap().status, 0, 'Repeat with original credentials failed.');
  const rejected = bootstrap(alternate, testRuntime);
  assert.notEqual(rejected.status, 0, 'Repeat with changed credentials unexpectedly succeeded.');
  assert.ok(rejected.output.includes('Existing credentials are preserved'), 'Expected an actionable safe error.');
  assert.equal(bootstrap().status, 0, 'Original credentials must still work.');
  const report = logs();
  assert.equal(passwordWrites(report), writesBefore);
  assert.ok(report.includes('password authentication failed for user "orchestrator_runtime"'), 'Expected a logged authentication failure.');
});
