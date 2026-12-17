import { z } from 'zod';
import { text } from '../request.js';

export const shaSchema = z.string().regex(/^[0-9a-f]{40}$/);
export const issueSnapshotSchema = z.strictObject({
  repository: z.literal('olzhas-khusain/kezekai'),
  number: z.number().int().min(1).max(2_147_483_647),
  id: z.number().int().positive().max(Number.MAX_SAFE_INTEGER),
  updatedAt: z.iso.datetime(),
  digest: z.string().regex(/^[0-9a-f]{64}$/),
});
export type IssueSnapshot = z.infer<typeof issueSnapshotSchema>;
export const executionSchema = z.strictObject({ baseSha: shaSchema, issue: issueSnapshotSchema });
export type Execution = z.infer<typeof executionSchema>;

export const demoPath = 'docs/agents/stage-2-demo.md';
export const checkId = 'demo-content';
export const fixtureCostLimit = 100_000;
export const fixtureEstimate = { input: 60, outputLimit: 40 } as const;
const criterion = text(300);
const summary = text(500);
const blocked = z.strictObject({ kind: z.literal('blocked'), reason: summary });
const clarify = z.strictObject({ kind: z.literal('clarify'),
  fields: z.array(z.enum(['desiredOutcome', 'acceptanceCriteria'])).min(1).max(2) });

export const schemas = {
  PM: z.discriminatedUnion('kind', [
    z.strictObject({ kind: z.literal('pm'), scope: summary, criteria: z.array(criterion).min(1).max(8) }), blocked, clarify,
  ]),
  ARCHITECT: z.discriminatedUnion('kind', [
    z.strictObject({ kind: z.literal('architecture'), plan: summary, paths: z.tuple([z.literal(demoPath)]),
      checks: z.tuple([z.literal(checkId)]) }), blocked, clarify,
  ]),
  DEVELOPER: z.discriminatedUnion('kind', [
    z.strictObject({ kind: z.literal('change'), summary }), blocked,
  ]),
  QA_SECURITY: z.discriminatedUnion('kind', [
    z.strictObject({ kind: z.literal('qa_pass'), candidateId: shaSchema }),
    z.strictObject({ kind: z.literal('qa_repair'), candidateId: shaSchema, finding: summary }), blocked,
  ]),
};
export type AgentNode = keyof typeof schemas;
export const usageSchema = z.strictObject({
  input: z.number().int().positive().max(20_000),
  cached: z.number().int().nonnegative().max(20_000),
  output: z.number().int().nonnegative().max(20_000),
  reasoning: z.number().int().nonnegative().max(20_000),
}).refine(({ cached, input, reasoning, output }) => cached <= input && reasoning <= output);
export type ProviderUsage = z.infer<typeof usageSchema>;
export const estimateSchema = z.strictObject({
  input: z.number().int().positive().max(20_000), outputLimit: z.number().int().positive().max(20_000),
});

// Fixed fixture rates in microdollars per token. These are not provider prices.
export function fixtureCost(input: number, cached: number, output: number) {
  return (input - cached) * 2 + cached + output * 8;
}
