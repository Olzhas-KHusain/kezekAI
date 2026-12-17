import { z } from 'zod';
import { contextSchema, policy, text, type Context, type Request } from './request.js';

export const nodes = ['INTAKE', 'PM', 'ARCHITECT', 'DEVELOPER', 'QA_SECURITY'] as const;
export const nodeSchema = z.enum(nodes);
export type Node = z.infer<typeof nodeSchema>;
export const fields = ['desiredOutcome', 'acceptanceCriteria'] as const;
export type Field = typeof fields[number];

const stateSchema = z.discriminatedUnion('kind', [
  z.strictObject({ kind: z.literal('runnable'), node: nodeSchema, context: contextSchema }),
  z.strictObject({
    kind: z.literal('clarification'), questionId: z.uuid(), fields: z.array(z.enum(fields)).min(1), context: contextSchema,
  }),
  z.strictObject({
    kind: z.literal('escalated'), reason: text(500), retryNode: nodeSchema.nullable(), context: contextSchema,
  }),
  z.strictObject({ kind: z.literal('completed'), context: contextSchema.required({ candidateId: true }) }),
  z.strictObject({ kind: z.literal('closed'), reason: text(500), duplicateOf: z.uuid().optional() }),
]);
export type State = z.infer<typeof stateSchema>;
export type Runnable = Extract<State, { kind: 'runnable' }>;
export const parseState = (value: unknown) => stateSchema.parse(value);
export const runnable = (node: Node, context: Context = {}): Runnable => ({ kind: 'runnable', node, context });
export const closed = (reason: string): State => ({ kind: 'closed', reason });
export const escalate = (current: Runnable, reason: string, recoverable = false): State => ({
  kind: 'escalated', reason, retryNode: recoverable ? current.node : null, context: current.context,
});

export function stateName(state: State) {
  switch (state.kind) {
    case 'runnable': return state.node;
    case 'clarification': return 'WAITING_FOR_CLARIFICATION';
    case 'escalated': return 'ESCALATED';
    case 'completed': return 'COMPLETED';
    case 'closed': return 'CLOSED';
  }
}

export function intake(request: Request) {
  if (request.classification !== 'engineering') return { kind: 'ineligible', reason: 'product_scope' } as const;
  if (request.duplicateOf) return { kind: 'duplicate', runId: request.duplicateOf } as const;
  if (request.necessity === 'unnecessary') return { kind: 'ineligible', reason: 'unnecessary' } as const;
  if (request.necessity === 'owner_decision') return { kind: 'blocked', reason: 'owner_decision' } as const;
  const missing = fields.filter((field) => request[field] === undefined);
  if (missing.length) return { kind: 'clarify', fields: missing } as const;
  return { kind: 'eligible' } as const;
}

const bounded = text(500);
const agentResult = z.discriminatedUnion('kind', [
  z.strictObject({ kind: z.literal('pm'), scope: bounded, criteria: z.array(text(300)).min(1).max(8) }),
  z.strictObject({ kind: z.literal('architecture'), plan: bounded, checks: z.array(text(160)).min(1).max(8) }),
  z.strictObject({ kind: z.literal('candidate'), id: text(100), summary: bounded }),
  z.strictObject({ kind: z.literal('qa_pass'), candidateId: text(100) }),
  z.strictObject({ kind: z.literal('qa_repair'), candidateId: text(100), finding: bounded }),
  z.strictObject({ kind: z.literal('clarify'), fields: z.array(z.enum(fields)).min(1).max(2) }),
  z.strictObject({ kind: z.literal('transient'), reason: bounded }),
  z.strictObject({ kind: z.literal('blocked'), reason: bounded }),
]);
export const parseAgentResult = (value: unknown) => agentResult.safeParse(value);
export type Outcome = ReturnType<typeof intake> | z.infer<typeof agentResult> | { kind: 'malformed' };

export function transition(
  current: Runnable, outcome: Outcome, options: {
    questionId: string; rounds: number; repairAvailable: boolean; allowPmClarification?: boolean;
  },
): State {
  const { node, context } = current;
  if (outcome.kind === 'blocked') return escalate(current, outcome.reason);
  if (outcome.kind === 'transient') return escalate(current, outcome.reason, true);
  if (outcome.kind === 'clarify' && (node === 'INTAKE' || node === 'ARCHITECT' || (node === 'PM' && options.allowPmClarification))) {
    if (options.rounds >= policy.clarificationRounds) return escalate(current, 'clarification_limit');
    return { kind: 'clarification', questionId: options.questionId, fields: [...outcome.fields], context };
  }
  if (node === 'INTAKE') {
    if (outcome.kind === 'eligible') return runnable('PM', context);
    if (outcome.kind === 'ineligible') return closed(outcome.reason);
    if (outcome.kind === 'duplicate') return { kind: 'closed', reason: 'duplicate', duplicateOf: outcome.runId };
  }
  if (node === 'PM' && outcome.kind === 'pm') {
    return runnable('ARCHITECT', { ...context, scope: outcome.scope, criteria: outcome.criteria });
  }
  if (node === 'ARCHITECT' && outcome.kind === 'architecture') {
    return runnable('DEVELOPER', { ...context, plan: outcome.plan, checks: outcome.checks });
  }
  if (node === 'DEVELOPER' && outcome.kind === 'candidate' && context.candidateId !== outcome.id) {
    return runnable('QA_SECURITY', { ...context, candidateId: outcome.id, changeSummary: outcome.summary });
  }
  if (node === 'QA_SECURITY' && (outcome.kind === 'qa_pass' || outcome.kind === 'qa_repair')) {
    if (context.candidateId !== outcome.candidateId) return escalate(current, 'candidate_mismatch');
    if (outcome.kind === 'qa_pass') return { kind: 'completed', context: { ...context, candidateId: outcome.candidateId } };
    const repair = { ...context, finding: outcome.finding };
    if (options.repairAvailable) return runnable('DEVELOPER', repair);
    return escalate(runnable(node, repair), 'repair_limit');
  }
  return escalate(current, 'invalid_node_output');
}
