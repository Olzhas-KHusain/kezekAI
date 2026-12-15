// Opt-in protocol probe. It refuses to launch Codex on a host with a routable network interface.
import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { networkInterfaces } from 'node:os';
import { join } from 'node:path';

assert.ok(Object.values(networkInterfaces()).flat().every((address) => address.internal),
  'Use a disposable container with networking disabled.');
const binary = process.argv[2];
assert.ok(binary?.startsWith('/fixture-codex/'), 'Mount the pinned probe binary read-only.');
const root = await mkdtemp('/tmp/codex-gateway-probe-');
const git = join(root, 'work');
const home = join(root, 'home');
await mkdir(git);
await mkdir(home);
const env = { HOME: home, CODEX_HOME: home, PATH: '/usr/bin:/bin', LC_ALL: 'C' };
const version = execFileSync(binary, ['--version'], { encoding: 'utf8', env });
assert.match(version, /codex-cli 0\.177\.3/);
execFileSync('/usr/bin/git', ['init', '--quiet', '--template='], { cwd: git, env });

const model = 'gpt-5.3-codex';
const output = JSON.stringify({ kind: 'change', summary: 'Fake gateway output' });
const message = {
  id: 'msg_fixture', type: 'message', role: 'assistant', status: 'completed',
  content: [{ type: 'output_text', text: output, annotations: [] }],
};
const response = {
  id: 'resp_fixture', object: 'response', created_at: 0, status: 'completed', model, output: [message],
  usage: { input_tokens: 60, input_tokens_details: { cached_tokens: 10 },
    output_tokens: 20, output_tokens_details: { reasoning_tokens: 5 }, total_tokens: 80 },
};
let inference = 0;
let anonymous = true;
let structured = false;
const server = createServer(async (request, reply) => {
  if (request.method === 'GET' && request.url?.split('?')[0] === '/v1/models') {
    reply.writeHead(200, { 'content-type': 'application/json' }).end('{"data":[],"models":[]}');
    return;
  }
  if (request.method !== 'POST' || request.url?.split('?')[0] !== '/v1/responses' || inference !== 0) {
    reply.writeHead(400).end();
    return;
  }
  inference++;
  anonymous = request.headers.authorization === undefined;
  try {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    const body = JSON.parse(Buffer.concat(chunks).toString());
    structured = body.text?.format?.type === 'json_schema';
  } catch {
    reply.writeHead(400).end();
    return;
  }
  reply.writeHead(200, { 'content-type': 'text/event-stream' });
  const send = (type, fields) => reply.write('event: ' + type + '\ndata: ' + JSON.stringify({ type, ...fields }) + '\n\n');
  send('response.created', { response: { ...response, status: 'in_progress', output: [], usage: null } });
  send('response.output_item.added', { output_index: 0, item: { ...message, status: 'in_progress', content: [] } });
  send('response.output_text.delta', { output_index: 0, content_index: 0, item_id: message.id, delta: output });
  send('response.output_item.done', { output_index: 0, item: message });
  send('response.completed', { response });
  reply.end();
});
try {
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  await writeFile(join(home, 'config.toml'), [
    'model = "' + model + '"',
    'model_provider = "fixture"',
    'approval_policy = "never"',
    'web_search = "disabled"',
    '[model_providers.fixture]',
    'name = "Fixture"',
    'base_url = "http://127.0.0.1:' + server.address().port + '/v1"',
    'wire_api = "responses"',
    'requires_openai_auth = false',
    'supports_websockets = false',
  ].join('\n'));
  const schema = join(root, 'schema.json');
  const result = join(root, 'result.json');
  await writeFile(schema, JSON.stringify({ type: 'object', additionalProperties: false,
    properties: { kind: { type: 'string', enum: ['change'] }, summary: { type: 'string' } },
    required: ['kind', 'summary'] }));
  const child = spawn(binary, ['exec', '--ephemeral', '--sandbox', 'read-only', '--json',
    '--output-schema', schema, '--output-last-message', result, '-'],
  { cwd: git, env, stdio: ['pipe', 'pipe', 'pipe'] });
  child.stdin.end('Return the fixed offline fixture.');
  let events = '';
  let errors = '';
  child.stdout.on('data', (chunk) => { events += chunk; });
  child.stderr.on('data', (chunk) => { errors += chunk; });
  const timer = setTimeout(() => child.kill('SIGKILL'), 20_000);
  let status;
  try {
    [status] = await once(child, 'close');
  } finally {
    clearTimeout(timer);
  }
  if (status !== 0) {
    console.error(errors.slice(-2000));
    console.error(events.slice(-2000));
  }
  assert.equal(status, 0, 'Codex did not complete the offline probe.');
  assert.equal(inference, 1);
  assert.equal(anonymous, true);
  assert.equal(structured, true);
  assert.deepEqual(JSON.parse(await readFile(result, 'utf8')), JSON.parse(output));
  const terminal = events.trim().split('\n').map(JSON.parse).at(-1);
  assert.equal(terminal.type, 'turn.completed');
  assert.equal(terminal.usage.input_tokens, 60);
  assert.equal(terminal.usage.output_tokens, 20);
  console.log('Codex 0.177.3: anonymous loopback Responses routing, structured output, and usage events verified with no external network.');
} finally {
  server.close();
  await rm(root, { recursive: true, force: true });
}
