import { createHash } from 'node:crypto';
import { z } from 'zod';
import { MAX_INPUT_BYTES, policy, type Request } from '../request.js';
import { issueSnapshotSchema } from './contracts.js';

const repository = policy.repository.toLowerCase();
const remoteIssue = z.object({
  id: z.number().int().positive().max(Number.MAX_SAFE_INTEGER),
  number: z.number().int().positive(), state: z.literal('open'), updated_at: z.iso.datetime(),
  pull_request: z.never().optional(), title: z.string(), body: z.string().nullable(),
  labels: z.array(z.object({ name: z.string() })).max(100),
  repository_url: z.string().transform((value) => value.toLowerCase())
    .pipe(z.literal('https://api.github.com/repos/' + repository)),
});

export async function readIssue(request: Pick<Request, 'repository' | 'classification' | 'issueNumber'>, transport: typeof fetch = fetch) {
  if (request.repository !== repository || request.classification !== 'engineering'
    || !z.number().int().min(1).max(2_147_483_647).safeParse(request.issueNumber).success) {
    throw new Error('Only approved KezekAI engineering requests are eligible.');
  }
  const response = await transport('https://api.github.com/repos/' + repository + '/issues/' + request.issueNumber, {
    method: 'GET', redirect: 'error', signal: AbortSignal.timeout(5000),
    headers: { accept: 'application/vnd.github+json', 'user-agent': 'kezekai-orchestrator' },
  });
  if (!response.ok || !response.body) throw new Error('GitHub issue read failed.');
  const reader = response.body.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  try {
    while (true) {
      const item = await reader.read();
      if (item.done) break;
      size += item.value.byteLength;
      if (size > MAX_INPUT_BYTES * 8) {
        await reader.cancel();
        throw new Error('GitHub issue response exceeded the input limit.');
      }
      chunks.push(item.value);
    }
  } finally {
    reader.releaseLock();
  }
  const issue = remoteIssue.parse(JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(Buffer.concat(chunks))));
  const labels = issue.labels.map(({ name }) => name).sort();
  if (issue.number !== request.issueNumber || !labels.includes(policy.requiredLabel)) {
    throw new Error('GitHub issue does not meet the intake policy.');
  }
  return issueSnapshotSchema.parse({
    repository, number: issue.number, id: issue.id, updatedAt: issue.updated_at,
    digest: createHash('sha256').update(JSON.stringify([issue.title, issue.body, labels])).digest('hex'),
  });
}
