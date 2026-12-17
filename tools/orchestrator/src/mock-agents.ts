import { setTimeout as delay } from 'node:timers/promises';
import type { Runnable } from './graph.js';
import type { Request, Scenario } from './request.js';

export interface MockInput {
  state: Runnable;
  request: Request;
  scenario: Scenario;
  visitAttempt: number;
  repairsUsed: number;
  clarificationRounds: number;
}

export interface Usage {
  tokens: number;
  cost: number;
  timeMs: number;
}

export const usageMode = 'simulated';

export function reserveFor(input: Pick<MockInput, 'state' | 'scenario'>, timeMs: number): Usage {
  if (input.state.node === 'INTAKE') return { tokens: 0, cost: 0, timeMs };
  const tokens = input.scenario === 'budget' && input.state.node === 'PM' ? 25_000 : 1_000;
  return { tokens, cost: 10_000, timeMs };
}

type Adapter = (input: MockInput, signal: AbortSignal) => Promise<unknown>;

const adapters: Record<Exclude<Runnable['node'], 'INTAKE'>, Adapter> = {
  async PM({ request, scenario, visitAttempt }) {
    if (scenario === 'transient' && visitAttempt === 1) return { kind: 'transient', reason: 'mock_transient' };
    return { kind: 'pm', scope: request.desiredOutcome, criteria: request.acceptanceCriteria };
  },
  async ARCHITECT({ state, scenario, clarificationRounds }) {
    if (scenario === 'architect-clarification' && clarificationRounds === 0) {
      return { kind: 'clarify', fields: ['acceptanceCriteria'] };
    }
    return { kind: 'architecture', plan: 'Verify graph and checkpoint recovery for the approved engineering scope.',
      checks: state.context.criteria?.map((_, index) => 'Mock acceptance check ' + (index + 1)) };
  },
  async DEVELOPER({ scenario, visitAttempt, repairsUsed }, signal) {
    if (scenario === 'restart-repair' && repairsUsed === 0 && visitAttempt === 1) await delay(20_000, undefined, { signal });
    return { kind: 'candidate', id: 'simulated-candidate-' + (repairsUsed + 1),
      summary: repairsUsed ? 'Mock candidate with the QA finding addressed.' : 'Initial mock candidate.' };
  },
  async QA_SECURITY({ state, scenario, repairsUsed }) {
    if (scenario === 'blocked') return { kind: 'blocked', reason: 'mock_blocking_security_finding' };
    if ((scenario === 'repair' || scenario === 'restart-repair') && repairsUsed === 0) {
      return { kind: 'qa_repair', candidateId: state.context.candidateId, finding: 'Mock evidence is missing a recovery check.' };
    }
    return { kind: 'qa_pass', candidateId: state.context.candidateId };
  },
};

export async function executeMock(input: MockInput, signal: AbortSignal) {
  signal.throwIfAborted();
  const node = input.state.node;
  if (node === 'INTAKE') throw new Error('Intake is deterministic policy');
  const output = await adapters[node](input, signal);
  return { output, tokens: 250, cost: 2_500 };
}
