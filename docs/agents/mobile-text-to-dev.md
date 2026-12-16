# Mobile Text-to-Dev fixture prototype

[Issue #76](https://github.com/Olzhas-KHusain/kezekAI/issues/76) tracks the prototype on `feature/76-mobile-pipeline`. [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9) tracks the separate orchestrator.

## Phone submission and local handoff

1. Open a demo issue from GitHub Mobile or a phone browser. Include a short title, the requested change, observable acceptance criteria, and a reference to #76. Use synthetic text.
2. Apply `phone-triggered` in GitHub, or have a maintainer apply it. Check the issue number and label in GitHub, then manually copy a sanitized snapshot into a local JSON file. Use the shape of [demo-request.json](../../tools/mobile_intake/fixtures/demo-request.json). The included number `760001` is synthetic and is used only to exercise URL construction.
3. Run `validate`. For `needs_clarification`, relay the reported questions manually in GitHub, update the snapshot with the answers, and validate again.
4. When validation returns `awaiting_approval`, review the local JSON against the issue. Copy `snapshot_sha256` from the validation output and explicitly supply it to `run --approve-digest`. A change to any snapshot value requires a new review. JSON key order and formatting outside string values do not affect the digest.
5. Save the approved run's stdout to a local JSON report if needed. The report contains the issue reference, digest, and fixture stage results and costs. It omits the submitted text.

The CLI uses Python 3.12 and its standard library. The JSON file must be UTF-8, at most 64 KiB, and contain unique keys. `issue_number` must be a positive integer and `labels` must be a list of strings containing exactly the spelling `phone-triggered`. `title`, `requested_change`, and `acceptance_criteria` are required nonblank strings for approval. The tool constructs the URL for the fixed KezekAI repository and validates the local snapshot. GitHub metadata and phone provenance are checked by the operator. The label by itself does not establish phone provenance.

The operator approval is scoped to the digest and does not authenticate the reviewer. PM, Dev, and QA results come from fixed local fixtures. Submitted text is never interpreted as code, a command, approval, or a prompt. The CLI makes no network calls and has no access to an AI provider, deployment target, or credential configuration. The QA verdict is simulated. The actual `unittest` results verify CLI behavior.

## Local verification

Run from the repository root with Python 3.12:

```sh
python3 -m unittest discover -s tools/mobile_intake/tests -p 'test_*.py' -v
python3 tools/mobile_intake/cli.py validate tools/mobile_intake/fixtures/demo-request.json
python3 tools/mobile_intake/cli.py run tools/mobile_intake/fixtures/demo-request.json
```

After inspecting the fixture, substitute the reviewed digest below. To retain the report, append a stdout redirect to a local file of your choice.

```sh
MOBILE_INTAKE_REVIEWED_DIGEST='paste-reviewed-digest-here'
python3 tools/mobile_intake/cli.py run tools/mobile_intake/fixtures/demo-request.json \
  --approve-digest "$MOBILE_INTAKE_REVIEWED_DIGEST"
git diff --check
git status --short --branch
```

| Command | Status | Exit code |
|---|---|---:|
| `validate` with complete input | `awaiting_approval` | 0 |
| Either command with invalid input | `invalid` | 2 |
| Either command with incomplete input | `needs_clarification` | 3 |
| `run` with absent or mismatched approval | `awaiting_approval` | 4 |
| `run` with matching approval | `simulated_completed` | 0 |

### Observed on Python 3.12.6

- The `unittest` command above ran seven tests, all passing, with exit code `0`. Tests cover input validation, clarification and correction, approval and invalidation after an edit, ignored command-like text, and byte-identical repeat output.
- The demo `validate` command returned `awaiting_approval` and exit code `0`. Running without the flag returned `awaiting_approval` and exit code `4`. Both reports showed three `not_run` stages and zero simulated cost.
- The approved run returned `simulated_completed` and exit code `0`. PM and Dev returned `simulated_completed` and QA returned `simulated_passed`. Their simulated costs were 1000, 3000, and 2000 microdollars respectively, for a simulated total of 6000.

## Physical-phone demonstration

**Completed with Issue #81.** The physical-phone submission and the operator's manual handoff are documented below. The local report records simulated PM, Dev, and QA stages. The synthetic fixture above exercises the offline prototype independently. Development deployment, live agent execution, and the broader course gates remain open. [Course plan](../../PLAN.md)

## Issue #81 physical-phone evidence

The team submitted [Issue #81](https://github.com/Olzhas-KHusain/kezekAI/issues/81) from a physical phone. The captures show the GitHub issue form, the selected labels, and the created issue with `ai-agent`, `feature`, `phone-triggered`, and the reference to #76. [Phone draft](evidence/mobile-pipeline/issue-81-phone-draft.png) · [Selected labels](evidence/mobile-pipeline/issue-81-phone-labels.png) · [Submitted issue](evidence/mobile-pipeline/issue-81-phone-submitted.png)

The shared copies use opaque masks for visible account identifiers and avatars, and omit the phone status bar details and embedded metadata. The original captures are kept locally and excluded by the [evidence ignore rules](evidence/mobile-pipeline/.gitignore).

The local operator manually transcribed the request into the [Issue #81 snapshot](../../tools/mobile_intake/fixtures/issue-81.json). Validation returned `awaiting_approval` (exit `0`). The approval-gate check returned exit `4` with all three stages at `not_run` and zero simulated cost. The reviewer then explicitly approved SHA-256 `5f733fc9ea94a3a2048650f5fff88aa6c8537e6b9d449eb3f09b69fd899cc5cb` in the working session.

```sh
python3 tools/mobile_intake/cli.py validate tools/mobile_intake/fixtures/issue-81.json
python3 tools/mobile_intake/cli.py run tools/mobile_intake/fixtures/issue-81.json
python3 tools/mobile_intake/cli.py run tools/mobile_intake/fixtures/issue-81.json \
  --approve-digest 5f733fc9ea94a3a2048650f5fff88aa6c8537e6b9d449eb3f09b69fd899cc5cb \
  > docs/agents/evidence/mobile-pipeline/issue-81-report.json
python3 -m unittest discover -s tools/mobile_intake/tests -p 'test_*.py' -v
git diff --check
```

The approved local command exited `0` and produced the [saved JSON report](evidence/mobile-pipeline/issue-81-report.json) with overall status `simulated_completed`. PM and Dev reported `simulated_completed` and QA reported `simulated_passed`. The simulated stage costs were 1,000, 3,000, and 2,000 microdollars, totaling **6,000 simulated microdollars**.

The separate automated suite ran on Python 3.12.6 with **7 passed** and exit `0`. This evidence covers genuine phone submission, manual snapshot intake and approval, and local stage simulation. The submitted booking feature remains a demo request. The course requirement for a phone request carried through to a development deployment remains open.

## Issue #76 QA repair verification

| Check | Observed result | Exit code |
|---|---|---:|
| `git diff --check` | No output | 0 |
| `git diff --no-index --check -- /dev/null "$file"` for each of the seven untracked text files listed by `git ls-files --others --exclude-standard -- docs/agents tools/mobile_intake` | No whitespace diagnostics. Comparing a clean new file to `/dev/null` returned `1`. A positive control with trailing whitespace emitted a diagnostic and returned `3`. | 1 per file |
| `python3 -B -m unittest discover -s tools/mobile_intake/tests -p 'test_*.py' -v` on Python 3.12.6 | All seven tests passed | 0 |

The submitted-issue copy now has an opaque mask across the author block, including the fragments below the previous mask. Pixel comparison confirmed that the rest of the screenshot was preserved. All three publication PNGs contain only `IHDR`, `IDAT`, and `IEND` chunks, with valid CRCs and zero trailing bytes. SHA-256 checks confirmed that all three originals matched their pre-repair hashes.

## Orchestrator integration contract

Proposed integration design, reviewed on 2026-12-16.

References:
- [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9)
- [PR #46](https://github.com/Olzhas-KHusain/kezekAI/pull/46)
- [Pinned request schema](https://github.com/Olzhas-KHusain/kezekAI/blob/e5ceb769efb8b24195b0e8f4b956ec6ddbeed13b/tools/orchestrator/src/request.ts)

| Mobile snapshot | Proposed Orchestrator mapping |
|---|---|
| issue_number | issueNumber |
| labels | labels |
| title | title |
| requested_change | summary and desiredOutcome |
| acceptance_criteria | acceptanceCriteria array |

The final mapped request must satisfy the pinned Orchestrator
schema and execution policies. Conversion rules and idempotency
key derivation remain future implementation decisions.

Mobile intake requires phone-triggered. Orchestrator requires
orchestrator. The saved Issue #81 snapshot lacks the latter.
Stage 2 independently verifies the required remote issue label.

Mobile digest approval authorizes only the local simulation.
Any future handoff requires separate operator review and explicit
approval of the final mapped request.

Status: proposed contract documented. Runtime integration is
not implemented or verified. No application code, labels,
execution policies or deployment environments were changed.
