import { open } from 'node:fs/promises';
import { userInfo } from 'node:os';
import { parseArgs, type ParseArgsConfig } from 'node:util';
import { fileURLToPath } from 'node:url';
import { z } from 'zod';
import { answerSchema, MAX_INPUT_BYTES, reasonSchema, requestSchema, scenarioSchema } from './request.js';
import { localPool, Store, WorkflowError } from './store.js';
import { runWorker } from './worker.js';
import { requireFixture } from './stage2/adapters.js';
import { readIssue } from './stage2/github.js';
import { FixtureWorkspace } from './stage2/workspace.js';

const help = `Usage:
  orchestrator start --request <json-file> --scenario <name>
  orchestrator start-fixture --request <json-file> --workspace-root <private-dir>
  orchestrator status <id> [--json]
  orchestrator events <id> [--after <sequence>] [--json]
  orchestrator resume <id> --version <n> --question <uuid> --answer <json-file>
  orchestrator resume <id> --version <n> --decision retry|close --reason <text>
  orchestrator worker [--once] [--run <id>] [--mode fixture --workspace-root <private-dir>]
All execution and usage are simulated. Live execution is disabled.`;

const commands = ['start', 'start-fixture', 'status', 'events', 'resume', 'worker'] as const;
const flag = { type: 'boolean' } as const;
const argument = { type: 'string' } as const;
const integer = z.string().regex(/^[0-9]+$/).transform(Number).pipe(z.number().int().min(0).max(2_147_483_647));

function options<const T extends ParseArgsConfig>(config: T) {
  try {
    return parseArgs<T>(config);
  } catch {
    throw new WorkflowError('Invalid arguments. Run with --help for usage.');
  }
}

function validate<T>(schema: z.ZodType<T>, value: unknown, message: string): T {
  const result = schema.safeParse(value);
  if (!result.success) throw new WorkflowError(message);
  return result.data;
}

async function readJson(path: string | undefined) {
  if (!path) throw new WorkflowError('Provide a JSON file.');
  try {
    const file = await open(path, 'r');
    try {
      const stat = await file.stat();
      if (!stat.isFile() || stat.size > MAX_INPUT_BYTES) throw new Error();
      const data = Buffer.alloc(MAX_INPUT_BYTES + 1);
      const { bytesRead } = await file.read(data, 0, data.length, 0);
      if (bytesRead > MAX_INPUT_BYTES) throw new Error();
      return JSON.parse(data.subarray(0, bytesRead).toString('utf8')) as unknown;
    } finally {
      await file.close();
    }
  } catch {
    throw new WorkflowError('Input must be a readable JSON file of at most 16 KiB.');
  }
}

const print = (value: unknown, compact = false) => console.log(JSON.stringify(value, null, compact ? undefined : 2));
const repositoryRoot = fileURLToPath(new URL('../../../../', import.meta.url));

async function openWorkspace(path: string | undefined) {
  if (!path) throw new WorkflowError('Provide an existing private --workspace-root outside the checkout.');
  try {
    return await FixtureWorkspace.open(repositoryRoot, path);
  } catch {
    throw new WorkflowError('Provide an existing private --workspace-root outside the checkout.');
  }
}

async function main([command, ...args]: string[]) {
  const adminEnvironment = ['ORCHESTRATOR_SETUP_PASSWORD', 'ORCHESTRATOR_SETUP_DATABASE_URL',
    'POSTGRES_PASSWORD', 'POSTGRES_PASSWORD_FILE', 'PGPASSWORD', 'PGPASSFILE'];
  if (adminEnvironment.some((key) => Object.hasOwn(process.env, key))) {
    throw new WorkflowError('Database setup credentials must be isolated from runtime. Use npm run orchestrator.');
  }
  if (command === undefined || command === '--help') {
    console.log(help);
    return;
  }
  const name = validate(z.enum(commands), command, 'Unknown command. Run with --help for usage.');
  const pool = localPool(process.env.ORCHESTRATOR_DATABASE_URL);
  const store = new Store(pool);
  const actor = 'operator:' + userInfo().username;
  try {
    if (name === 'start') {
      const { values } = options({ args, options: { request: argument, scenario: argument } });
      const request = validate(requestSchema, await readJson(values.request), 'Invalid request fields.');
      const scenario = validate(scenarioSchema, values.scenario, 'Select a supported mock scenario.');
      print(await store.start(request, scenario, actor), true);
      return;
    }
    if (name === 'start-fixture') {
      const { values } = options({ args, options: { request: argument, 'workspace-root': argument } });
      const request = validate(requestSchema, await readJson(values.request), 'Invalid request fields.');
      const workspace = await openWorkspace(values['workspace-root']);
      const baseSha = workspace.baseSha();
      const issue = await readIssue(request).catch(() => {
        throw new WorkflowError('GitHub issue could not be verified for read-only intake.');
      });
      print(await new Store(pool, 'fixture').start(request, 'happy', actor, { baseSha, issue }), true);
      return;
    }
    if (name === 'worker') {
      const { values } = options({ args, options: { once: flag, run: argument, mode: argument, 'workspace-root': argument } });
      const runId = validate(z.uuid().optional(), values.run, 'Provide a valid --run UUID.');
      if (values.mode !== undefined) requireFixture(values.mode);
      if (values.mode && !runId) throw new WorkflowError('Fixture workers must target one approved --run.');
      if (!values.mode && values['workspace-root']) throw new WorkflowError('--workspace-root requires fixture mode.');
      const fixture = values.mode ? await openWorkspace(values['workspace-root']) : undefined;
      const shutdown = new AbortController();
      const stop = () => shutdown.abort();
      process.once('SIGTERM', stop);
      process.once('SIGINT', stop);
      try {
        await runWorker(fixture ? new Store(pool, 'fixture') : store, { once: values.once ?? false, shutdown: shutdown.signal, runId,
          fixture, verifyIssue: fixture ? async (claim) => {
            const current = await readIssue(claim.request);
            return current.id === claim.execution?.issue.id && current.updatedAt === claim.execution.issue.updatedAt
              && current.digest === claim.execution.issue.digest;
          } : undefined });
      } finally {
        process.removeListener('SIGTERM', stop);
        process.removeListener('SIGINT', stop);
      }
      return;
    }
    if (name === 'resume') {
      const { values, positionals } = options({ args, allowPositionals: true, options: {
        version: argument, question: argument, answer: argument, decision: argument, reason: argument,
      } });
      const id = validate(z.tuple([z.uuid()]), positionals, 'Provide exactly one run UUID.')[0];
      const version = validate(integer, values.version, 'Provide a valid --version.');
      if (values.decision !== undefined && values.question === undefined && values.answer === undefined) {
        const kind = validate(z.enum(['retry', 'close']), values.decision, 'Use retry or close.');
        const reason = validate(reasonSchema, values.reason, 'Provide a reason of 1 to 300 characters.');
        await store.resume(id, version, { kind, reason }, actor);
      } else if (values.decision === undefined && values.reason === undefined) {
        const questionId = validate(z.uuid(), values.question, 'Provide the current question UUID.');
        const answer = validate(answerSchema, await readJson(values.answer), 'Invalid clarification answer.');
        await store.resume(id, version, { kind: 'answer', questionId, answer }, actor);
      } else {
        throw new WorkflowError('Use either a clarification answer or an escalation decision.');
      }
      print(await store.status(id));
      return;
    }
    const { values, positionals } = options({ args, allowPositionals: true, options: { json: flag, after: argument } });
    if (name === 'status' && values.after !== undefined) throw new WorkflowError('--after applies only to events.');
    const id = validate(z.tuple([z.uuid()]), positionals, 'Provide exactly one run UUID.')[0];
    const result = name === 'status' ? await store.status(id)
      : await store.events(id, validate(integer, values.after ?? '0', 'Provide a valid --after.'));
    print(result, values.json);
  } finally {
    await pool.end();
  }
}

main(process.argv.slice(2)).catch((error: unknown) => {
  if (error instanceof WorkflowError) {
    console.error(error.message);
    process.exitCode = 2;
  } else {
    console.error('Stage 1 operation failed. Check the local PostgreSQL service and migration.');
    process.exitCode = 1;
  }
});
