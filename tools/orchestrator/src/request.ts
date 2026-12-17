import { createHash } from 'node:crypto';
import { z } from 'zod';

export const MAX_INPUT_BYTES = 16 * 1024;
export const policy = {
  repository: 'Olzhas-KHusain/kezekAI',
  requiredLabel: 'orchestrator',
  clarificationRounds: 2,
  clarificationHours: 24,
  retryDelayMs: 1000,
  attemptMs: 30_000,
  leaseMs: 45_000,
} as const;

export const isPostgresText = (value: string) => !/[\u0000\uD800-\uDFFF]/u.test(value);
export const text = (max: number) => z.string().trim().min(1).max(max)
  .refine(isPostgresText, 'Text must contain only valid Unicode characters and no NUL.');
export const scenarios = ['happy', 'repair', 'transient', 'blocked', 'budget', 'restart-repair', 'architect-clarification'] as const;
export const scenarioSchema = z.enum(scenarios);
export type Scenario = z.infer<typeof scenarioSchema>;

export const requestSchema = z.strictObject({
  idempotencyKey: text(100),
  repository: text(120).refine((value) => /^[\w.-]+\/[\w.-]+$/.test(value)).transform((value) => value.toLowerCase()),
  issueNumber: z.number().int().min(1).max(2_147_483_647),
  labels: z.array(text(60)).min(1).max(12).transform((labels) => [...new Set(labels)].sort()),
  classification: z.enum(['engineering', 'product']),
  title: text(160),
  summary: text(1500),
  desiredOutcome: text(500).optional(),
  acceptanceCriteria: z.array(text(300)).min(1).max(8).optional(),
  necessity: z.enum(['needed', 'unnecessary', 'owner_decision']).default('needed'),
  duplicateOf: z.uuid().optional(),
});

export const answerSchema = requestSchema.pick({ desiredOutcome: true, acceptanceCriteria: true })
  .refine((answer) => answer.desiredOutcome !== undefined || answer.acceptanceCriteria !== undefined);
export const reasonSchema = text(300);
export type Request = z.infer<typeof requestSchema>;
export type Answer = z.infer<typeof answerSchema>;

export function requestDigest(request: Request, scenario: Scenario) {
  return createHash('sha256').update(JSON.stringify({ request, scenario })).digest('hex');
}

export const contextSchema = z.strictObject({
  scope: text(500).optional(),
  criteria: z.array(text(300)).min(1).max(8).optional(),
  plan: text(500).optional(),
  checks: z.array(text(160)).min(1).max(8).optional(),
  candidateId: text(100).optional(),
  changeSummary: text(500).optional(),
  finding: text(500).optional(),
});
export type Context = z.infer<typeof contextSchema>;
