# Issue #9 Stage 2 archive compatibility

Local fixture workspace fix for [Draft PR #46](https://github.com/Olzhas-KHusain/kezekAI/pull/46).

## Historical integration blocker

`git archive --format=tar <ref> | wc -c` measured 116,746,240 bytes (111.34 MiB) at `origin/main` commit `b8ac0a1` and 327,680 bytes at the pre-integration feature commit `c915cda`. Before the original fix, Stage 2 captured the full archive through `spawnSync` with a 4 MiB output buffer before handing it to `tar`. The larger base exceeds that limit before workspace validation can begin. The 53 developer passes in [PROGRESS.md](../../PROGRESS.md) were recorded on the pre-integration branch.

## Historical bounded local fix (128 MiB)

1. The workspace streams `git archive` for the validated pinned SHA into `tar` in the existing private scratch directory. Fixed command arguments and the restricted environment still apply. Other Git commands retain their 4 MiB output and five-second timeout limits.
2. The transfer counts uncompressed tar bytes as they pass through the stream, with a **128 MiB** ceiling and a **15-second** transfer limit. Developer and QA also pass the existing fixture attempt signal, so an earlier deadline cancels the transfer. The orchestrator discards raw subprocess diagnostics and reports fixed error messages.
3. On overflow, timeout, cancellation, or either process failing, the orchestrator stops both subprocesses, waits for them to close, and removes the scratch directory. It advances only after both processes succeed. The filesystem manifest comparison, allowed-path checks, and independent candidate-tree verification still apply.

Scope is limited to local fixture snapshot handling and regression tests. Live execution remains disabled. Independent QA remains pending.

## Historical local verification

- The new 5 MiB payload test reproduced the original 4 MiB buffer failure before the fix. Six added regression tests cover large-archive candidate creation and independent verification, rejection of ignored and out-of-scope edits, byte overflow, export and extraction failures, the transfer timeout, cancellation from the fixture attempt, and scratch cleanup.
- The isolated Git snapshot combined the staged integration with the archive implementation and tests. `git archive --format=tar HEAD | wc -c` measured **116,992,000 bytes (111.57 MiB)**. The full Stage 2 integration fixture completed one QA repair on this tree with 480 simulated tokens and $0.001620 simulated cost. It used fake GitHub responses and fake provider events.
- On Node.js 24.24.0 and PostgreSQL 17.12 with SCRAM, fresh migrations 001 and 002 applied to the separate normal and test databases. All five suites passed with zero failures or skips: 10 unit, 4 bootstrap, 18 Stage 1 integration, 14 Stage 2 unit, and 13 Stage 2 integration tests. The disposable database project and volume were removed after verification.

## Archive ceiling revision — 2026-12-16

### Decision and rationale

After integration with main, the pinned repository archive exceeded the original 128 MiB ceiling. The archive at origin/main commit 7160354 measured 143,339,520 bytes (136.70 MiB).

The contributor approved increasing the bounded local fixture archive ceiling from 128 MiB to 256 MiB. This provides headroom for repository growth while retaining a finite resource limit.

The 15-second transfer timeout, attempt deadline, restricted subprocess environment, filesystem validation, allowed-path checks, independent verification, and scratch cleanup remain unchanged.

### Regression evidence

- Baseline commit: 4f2db3a.
- RED: the 140 MiB multipart fixture failed at the original 128 MiB ceiling with "Fixture archive exceeded its byte limit." Results: 0 passed, 1 failed.
- GREEN: the identical fixture passed at the revised 256 MiB ceiling. Results: 1 passed, 0 failed.
- The overflow regression uses 256 MiB of file payload plus tar overhead and verifies rejection before editing and scratch cleanup.
- The successful fixture verifies candidate creation, independent verification, and rejection of ignored and out-of-scope changes.

### Full local verification

Node.js 24.24.0 and disposable PostgreSQL 17 with SCRAM:

| Command | Passed |
|---|---:|
| npm test | 10 |
| npm run test:bootstrap | 4 |
| npm run test:integration | 18 |
| npm run test:stage2 | 14 |
| npm run test:stage2:integration | 18 |
| Total | 64 |

All five suites completed with zero failures and zero skips. Migrations 001, 002, and 003 applied successfully to both disposable databases.

Stage 2 fixture run 1feebee6-0234-42fa-8018-7aed77b2d4a6 completed one simulated QA repair with 480 simulated tokens and $0.001620 simulated cost.

The disposable Docker project, container, network, and volume were removed. Port 55439 was released.

### Independent review and remaining limitations

The first independent Standards and Spec reviews returned FAIL because the documentation still specified the previous ceiling. Both reviews were static and did not independently execute the tests. Documentation alignment addresses the reported blocking finding; repeat review is pending.

The reviewers identified no additional code-smell findings. Exact boundary testing remains a non-blocking improvement: the current success and overflow fixtures do not prove acceptance immediately below 256 MiB.

A single synthetic 140 MiB file still produces a premature stream closure. The successful 140 MiB fixture uses 10 MiB parts. General compatibility with every archive below 256 MiB is therefore not established.

Live execution remains disabled. Existing lease and settlement durability limitations remain open. Remote PR creation and deployment by the orchestrator are not verified.


### Final independent archive revision review (2026-12-16)

- Standards Review: **PASS**.
- Spec Review: **PASS**.
- Blocking findings: none.
- Both independent static reviews covered all five modified files against baseline `4f2db3a`.
- Confirmed consistency between the 256 MiB implementation and execution contract.
- Historical 128 MiB and 59-test evidence is distinguished from the current 256 MiB and 64-test evidence.
- All 12 checked relative documentation links resolved.
- `git diff --check` passed.
- Reviewers did not independently rerun the reported 64 local tests.
- Non-blocking findings: exact-boundary coverage, single-file premature stream closure, minor test-helper duplication, RED/GREEN command documentation, and historical QA wording.
- Overall Stage 2 acceptance remains open. Live execution, remote PR creation and deployment remain unverified.
