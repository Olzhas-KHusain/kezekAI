# Offline Deployment Context Implementation Plan

> Required workflow: executing-plans, TDD, code-review,
> and verification-before-completion.

**Goal:** Summarize synthetic deployment revision metadata.

**Architecture:** A standalone pure Python function.
No integration with the running responder.

**Tech Stack:** Python 3.12, unittest, standard library.

**Spec:** docs/superpowers/specs/2026-12-16-oncall-deployment-context-design.md

**Issue:** #115

## Global Constraints

- Synthetic metadata only.
- No network or shell execution.
- No credentials or customer data.
- No runtime responder changes.
- No Kubernetes, CI/CD or deployment changes.
- All reports must identify their offline source.

## Task 1: Offline context function

Files:
- Create: k8s/observability/config/deployment_context.py
- Create: k8s/observability/tests/test_deployment_context.py

Public interface:
summarize_deployment(metadata: object) -> dict

Output contract:
- status: available or unavailable
- previous_commit: validated SHA or null
- current_commit: validated SHA or null
- changed_files_count: integer or null
- source: local_fixture
- live_verified: false

Implementation decisions:
- Accept full 40-character lowercase hexadecimal SHA values.
- Accept a list of built-in strings without NUL characters.
- Reject empty and whitespace-only file names.
- Reject duplicate file names.
- Reject identical revisions with nonempty changes.
- Do not return file names or raw invalid input.
- Missing or invalid metadata returns unavailable.

TDD checklist and recorded results:

- [x] Valid metadata with three changed files: RED/GREEN.
- [x] Missing metadata: RED/GREEN.
- [x] Invalid SHA: RED/GREEN.
- [x] Identical revisions with zero changes: coverage PASS.
- [x] Invalid changed_files type: RED/GREEN.
- [x] Duplicate file names: RED/GREEN.
- [x] Identical revisions with nonempty changes: RED/GREEN.
- [x] Empty file names: RED/GREEN.
- [x] Offline provenance cannot be overridden: coverage PASS.
- [x] Missing required fields: coverage PASS.
- [x] Invalid file elements: coverage PASS.
- [x] Invalid current SHA: coverage PASS.
- [x] Different revisions without changes: coverage PASS.
- [x] File name containing NUL: RED/GREEN.
- [x] Unhashable string subclass: RED/GREEN.

Verification history:
- Initial full suite: 34/34 passed.
- After test refactoring: 34/34 passed.
- Additional regression RED: 15 tests, one failure and one error.
- Final regression GREEN: 36/36 passed.

Coverage-only tests passed immediately and are not claimed
as RED/GREEN cycles.

Execution used the manual TDD workflow. The executing-plans
skill was not available in the repository.

## Task 2: Verification and documentation

- [x] Run all observability tests.
- [x] Confirm the original 21 responder tests still pass.
- [ ] Review the complete branch diff.
- [x] Document actual test results and limitations.
- [x] Update PROGRESS.md.
- [ ] Commit changes referencing Issue #115.
- [ ] Open a focused pull request.
- [ ] Verify CI results.

Verification command:
python3.12 -B -m unittest discover -s k8s/observability/tests -v

## Review Focus

- Missing or malformed metadata.
- Invalid commit identifiers.
- Duplicate or empty file names.
- Contradictory revision metadata.
- Attempts to override offline provenance.

## Limitations

No live deployment collection, actual Git diff retrieval,
incident root cause attribution, or live AI/Telegram tests.


## NUL Regression Correction

The second independent review found that the original
NUL regression test and validator checked an escaped
literal rather than an actual NUL character.

The original result did not establish NUL rejection.

The corrected test uses chr(0).

- Corrected RED: 15 tests, one failure.
- Corrected GREEN: 36/36 tests passed in 0.025 seconds.
- Existing responder tests: 21/21 passed.
- Deployment context tests: 15/15 passed.

Final independent review and CI remain pending.


## Strict Type Validation Follow-up

The independent review identified two additional

blocking findings involving Python subclasses.

The validation contract was narrowed to built-in types.

- [x] Reject dict subclasses.

- [x] Reject list subclasses.

- [x] Reject str subclasses in both SHA fields.

- RED: 18 test methods, four assertion failures.

- GREEN: 39/39 total tests passed in 0.026 seconds.

- Deployment context: 18/18 passed.

- Existing responder: 21/21 passed.

- Failures, errors and skips: 0.

The new tests verify subclass rejection directly.

Final independent review and CI remain pending.
