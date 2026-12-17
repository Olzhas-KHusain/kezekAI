import { z } from 'zod';
import { usageSchema } from './contracts.js';

const fields = z.object({ input_tokens: z.number(), cached_input_tokens: z.number(),
  output_tokens: z.number(), reasoning_output_tokens: z.number() });

export function parseCompletedTurn(jsonl: string, final: string) {
  if (Buffer.byteLength(jsonl) > 128 * 1024 || Buffer.byteLength(final) > 16 * 1024) {
    throw new Error('Codex result exceeds the fixture envelope.');
  }
  const events = jsonl.trim().split('\n').map((line) =>
    z.object({ type: z.string(), usage: z.unknown().optional() }).parse(JSON.parse(line)));
  const turn = events.at(-1);
  if (turn?.type !== 'turn.completed' ||
      events.filter(({ type }) => type === 'turn.completed').length !== 1 ||
      events.some(({ type }) => type === 'turn.failed' || type === 'error')) {
    throw new Error('Codex did not report one successful terminal turn.');
  }
  const usage = fields.parse(turn.usage);
  return { output: JSON.parse(final) as unknown, usage: usageSchema.parse({
    input: usage.input_tokens, cached: usage.cached_input_tokens,
    output: usage.output_tokens, reasoning: usage.reasoning_output_tokens,
  }) };
}
