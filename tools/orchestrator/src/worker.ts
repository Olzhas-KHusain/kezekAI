import { randomUUID } from 'node:crypto';
import { setTimeout as delay } from 'node:timers/promises';
import { intake, parseAgentResult, type Outcome } from './graph.js';
import { executeMock, type Usage } from './mock-agents.js';
import type { Store } from './store.js';

export async function runWorker(store: Store, options: { once: boolean; shutdown: AbortSignal; runId?: string }) {
  const worker = randomUUID();
  while (!options.shutdown.aborted) {
    const work = await store.claim(worker, options.runId);
    if (work.kind === 'claim') {
      const claim = work.claim;
      const start = performance.now();
      const deadline = AbortSignal.timeout(claim.reservation.timeMs);
      let outcome: Outcome;
      let usage: Usage = { tokens: 0, cost: 0, timeMs: 0 };
      if (claim.state.node === 'INTAKE') {
        outcome = intake(claim.request);
      } else {
        try {
          const result = await executeMock(claim, deadline);
          const parsed = parseAgentResult(result.output);
          outcome = parsed.success ? parsed.data : { kind: 'malformed' };
          usage = { tokens: result.tokens, cost: result.cost, timeMs: 0 };
        } catch {
          outcome = deadline.aborted
            ? { kind: 'transient', reason: 'mock_timeout' } : { kind: 'blocked', reason: 'mock_adapter_error' };
          usage = claim.reservation;
        }
      }
      await store.finish(claim, outcome, { ...usage,
        timeMs: Math.min(claim.reservation.timeMs, Math.max(usage.timeMs, Math.ceil(performance.now() - start))),
      });
    }
    if (options.once) return;
    if (work.kind === 'idle' && !options.shutdown.aborted) {
      await delay(250, undefined, { signal: options.shutdown }).catch((error: unknown) => {
        if (!options.shutdown.aborted) throw error;
      });
    }
  }
}
