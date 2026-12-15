# Issue #9 Stage 2 archive compatibility

Local fixture workspace fix for [Draft PR #46](https://github.com/Olzhas-KHusain/kezekAI/pull/46).

## Integration blocker

`git archive --format=tar <ref> | wc -c` measured 116,746,240 bytes (111.34 MiB) at `origin/main` commit `b8ac0a1` and 327,680 bytes at the pre-integration feature commit `c915cda`. Stage 2 currently captures the full archive through `spawnSync` with a 4 MiB output buffer before handing it to `tar`. The larger base exceeds that limit before workspace validation can begin. The 53 developer passes in [PROGRESS.md](../../PROGRESS.md) were recorded on the pre-integration branch.

## Bounded local fix

1. The workspace streams `git archive` for the validated pinned SHA into `tar` in the existing private scratch directory. Fixed command arguments and the restricted environment still apply. Other Git commands retain their 4 MiB output and five-second timeout limits.
2. The transfer counts uncompressed tar bytes as they pass through the stream, with a **128 MiB** ceiling and a **15-second** transfer limit. Developer and QA also pass the existing fixture attempt signal, so an earlier deadline cancels the transfer. The orchestrator discards raw subprocess diagnostics and reports fixed error messages.
3. On overflow, timeout, cancellation, or either process failing, the orchestrator stops both subprocesses, waits for them to close, and removes the scratch directory. It advances only after both processes succeed. The filesystem manifest comparison, allowed-path checks, and independent candidate-tree verification still apply.

Scope is limited to local fixture snapshot handling and regression tests. Live execution remains disabled. Independent QA remains pending.

## Local verification

- The new 5 MiB payload test reproduced the original 4 MiB buffer failure before the fix. Six added regression tests cover large-archive candidate creation and independent verification, rejection of ignored and out-of-scope edits, byte overflow, export and extraction failures, the transfer timeout, cancellation from the fixture attempt, and scratch cleanup.
- The isolated Git snapshot combined the staged integration with the archive implementation and tests. `git archive --format=tar HEAD | wc -c` measured **116,992,000 bytes (111.57 MiB)**. The full Stage 2 integration fixture completed one QA repair on this tree with 480 simulated tokens and $0.001620 simulated cost. It used fake GitHub responses and fake provider events.
- On Node.js 24.24.0 and PostgreSQL 17.12 with SCRAM, fresh migrations 001 and 002 applied to the separate normal and test databases. All five suites passed with zero failures or skips: 10 unit, 4 bootstrap, 18 Stage 1 integration, 14 Stage 2 unit, and 13 Stage 2 integration tests. The disposable database project and volume were removed after verification.
