import { randomUUID } from 'node:crypto';
import { setTimeout as delay } from 'node:timers/promises';
import { intake, parseAgentResult, type Outcome } from './graph.js';
import type { Usage } from './mock-agents.js';
import { adapterRegistry } from './stage2/adapters.js';
import type { FixtureWorkspace } from './stage2/workspace.js';
import { FixtureBudgetError, type CandidateEvidence, type Claim, type Store } from './store.js';

export async function runWorker(store: Store, options: {
  once: boolean; shutdown: AbortSignal; runId?: string; fixture?: FixtureWorkspace;
  verifyIssue?: (claim: Claim) => Promise<boolean>;
}) {
  const worker = randomUUID();
  while (!options.shutdown.aborted) {
    const work = await store.claim(worker, options.runId);
    if (work.kind === 'claim') {
      const claim = work.claim;
      const start = performance.now();
      const deadline = AbortSignal.timeout(claim.reservation.timeMs);
      let outcome: Outcome;
      let evidence: CandidateEvidence | undefined;
      let usage: Usage = { tokens: 0, cost: 0, timeMs: 0 };
      if (claim.state.node === 'INTAKE') {
        outcome = intake(claim.request);
      } else if (claim.execution) {
        try {
          if (!options.fixture) throw new Error('Fixture workspace unavailable.');
          if (options.verifyIssue && !await options.verifyIssue(claim)) {
            outcome = { kind: 'blocked', reason: 'issue_snapshot_changed' };
          } else {
            const result = await adapterRegistry.fixture(store, claim, options.fixture, deadline);
            ({ outcome, evidence } = result);
          }
        } catch (error) {
          outcome = error instanceof FixtureBudgetError
            ? { kind: 'blocked', reason: 'budget_exhausted' }
            : { kind: 'blocked', reason: deadline.aborted ? 'fixture_timeout' : 'fixture_adapter_error' };
        }
      } else {
        try {
          const result = await adapterRegistry.stage1(claim, deadline);
          const parsed = parseAgentResult(result.output);
          outcome = parsed.success ? parsed.data : { kind: 'malformed' };
          usage = { tokens: result.tokens, cost: result.cost, timeMs: 0 };
        } catch {
          outcome = deadline.aborted
            ? { kind: 'transient', reason: 'mock_timeout' } : { kind: 'blocked', reason: 'mock_adapter_error' };
          usage = claim.reservation;
        }
      }
      const elapsed = Math.max(usage.timeMs, Math.ceil(performance.now() - start));
      if (claim.execution && (deadline.aborted || elapsed >= claim.reservation.timeMs)) {
        outcome = { kind: 'blocked', reason: 'fixture_timeout' };
        evidence = undefined;
      }
      await store.finish(claim, outcome, { ...usage,
        timeMs: claim.execution ? elapsed : Math.min(claim.reservation.timeMs, elapsed),
      }, evidence);
    }
    if (options.once) return;
    if (work.kind === 'idle' && !options.shutdown.aborted) {
      await delay(250, undefined, { signal: options.shutdown }).catch((error: unknown) => {
        if (!options.shutdown.aborted) throw error;
      });
    }
  }
}
