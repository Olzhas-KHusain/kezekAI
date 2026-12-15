# AI On-Call Responder local QA

[Issue #72](https://github.com/Olzhas-KHusain/kezekAI/issues/72) · [Related Issue #30](https://github.com/Olzhas-KHusain/kezekAI/issues/30)

Reviewed on 2026-12-16 on `feature/72-oncall-qa` at `38de5b7`. The [test suite](../../k8s/observability/tests/test_responder.py) sends raw HTTP requests through the responder's real handler using in-memory streams. It feeds synthetic Kubernetes, Loki, Tempo, OpenAI, and Telegram responses to the mocked HTTP transport. The suite freezes time, supplies a synthetic environment and service-account read, stubs TLS setup, and blocks socket creation and DNS. Unexpected outbound requests fail the test. No database or third-party test package is required.

## Coverage

| Area | Locally verified behavior |
|---|---|
| Webhook | Health and unknown routes, bearer authentication, malformed bodies, the 65,536-byte limit, and no outbound calls for resolved or out-of-scope alerts. All four firing alert types reach the mocked Telegram transport. |
| Diagnostics | Dev and prod namespace routing, the job-label fallback, read-only pod and event requests, pod selection, restart totals, and warning-reason filtering. Loki requests use a 15-minute window and a five-result limit. High p95 correlates a successful HTTP request and reports the Tempo batch count. High 5xx selects the newest valid timestamp in both fixture orders, ignores later invalid samples, and makes one Tempo request for the selected trace. |
| AI summary | The mocked OpenAI request receives the expected allowlisted facts and Russian-language instructions. The resulting text is capped at 1,200 characters. With no API key the base alert goes directly to Telegram. Transport failures and unusable completions omit the AI section while retaining the endpoint, trace ID, sample status, and Tempo batch count. |
| Telegram | The outbound payload includes the synthetic chat ID, structured report, and disabled link previews. Missing or invalid Telegram configuration returns `502` after Loki collection and makes zero OpenAI or Telegram calls. Rejection, transport errors, and invalid JSON return `502` after one delivery attempt and log only the generic event. |
| Diagnostic fallbacks | A Kubernetes Warning-event failure preserves pod facts and still collects Loki data. A Tempo timeout preserves the selected Loki facts. Both add availability flags. Loki transport errors, invalid JSON, and oversized responses preserve the collected pod facts and warning reasons, add the Loki availability flag, and skip Tempo. |
| Data minimization | The exact OpenAI facts exclude deployment and pod names, warning reasons, the trace ID and Tempo batch count. Telegram retains those normalized fields. Both request bodies and responder logs exclude synthetic credential markers, raw alert annotations and extra labels, event messages, log text, request bodies, and trace payloads. |

## Observed gaps at baseline

All three malformed-response cases raise during the webhook invocation. Each test exercises the malformed fixture and emits a named unittest skip only after matching the exact exception type, message, responder source statement, and provider calls up to the crash. Any unrelated exception or assertion fails normally. The desired HTTP, provider-call, report, and log assertions run if the crash disappears. Meeting them triggers an explicit failure to retire the allowance alongside the fix. The source-statement checks use the Python 3.12 traceback and intentionally fail if the crash moves.

| Mocked response | Observed behavior | Expected behavior |
|---|---|---|
| Kubernetes Warning events with `items: null` | `TypeError` while iterating event items. [Responder](../../k8s/observability/config/responder.py#L83) | Retain pod facts, flag Kubernetes diagnostics as unavailable, send the report, and return `204`. |
| Loki result with `data: null` | `AttributeError` when accessing the result object. [Responder](../../k8s/observability/config/responder.py#L108) | Flag Loki as unavailable, send the report, and return `204`. |
| Telegram response body of JSON `null` | `AttributeError` when checking the response. [Responder](../../k8s/observability/config/responder.py#L182) | Log the generic delivery failure and return `502`. |

The Kubernetes probe targets the Warning events response. A null deployment pod-list `items` value takes the empty-candidate path in the current implementation.

The suite measures behavior against local fixtures. It does not verify live provider response schemas, model accuracy, Alertmanager evaluation or retries, delivery to a real chat, or effective cluster RBAC and network policy. [Observability runbook](../../k8s/observability/README.md)

## Independent review repair

The independent review returned FAIL. The baseline still reported a synthetic transport `RuntimeError` as an expected failure and exited 0. The repair scopes each allowance to the webhook invocation and verifies the precise crash. The Loki fixture now tests both positions of the newest valid sample relative to the older one and checks the single Tempo request plus the exact report. Fallback tests compare the full report and check provider routes and call counts, including calls that must be absent.

### Verification

Run the complete responder suite from the repository root with `python3.12 -B -m unittest discover -s k8s/observability/tests -v`. The probes below used `python3.12 -B -` and in-memory patches. The existing provider mocks and socket and DNS guards ran in every probe.

| Command | Result | Exit |
|---|---|---|
| `python3.12 --version` | Python 3.12.6 | 0 |
| Complete responder suite | 21 tests, 18 passed and 3 named known-defect skips. | 0 |
| Inject `RuntimeError` at the mocked transport in each defect test | 3 errors, zero skips. | 1 |
| Inject `AssertionError` at the mocked transport in each defect test | 3 failures, zero skips. | 1 |
| Inject each defect's exact exception type and message at the mocked transport | 3 errors, zero skips. | 1 |
| Substitute handled synthetic responses for the three malformed fixtures | 3 allowance-retirement failures, zero skips. | 1 |
| Override the Loki sample selector in memory to return the first or last valid sample | Each probe failed one ordering subtest when it attempted to fetch the older trace from Tempo. | 1 each |
| `git diff --check` and `git diff --cached --check` | No whitespace errors in tracked changes or the index. | 0 each |
| `git diff --no-index --check /dev/null docs/qa/oncall-responder.md` and `git diff --no-index --check /dev/null k8s/observability/tests/test_responder.py` | Each comparison found a new file and printed zero whitespace diagnostics. | 1 each |
| `git diff --exit-code HEAD -- . ':(exclude)PROGRESS.md' ':(exclude)docs/qa/oncall-responder.md' ':(exclude)k8s/observability/tests/test_responder.py'` | Empty diff outside the approved paths, including responder implementation and infrastructure. | 0 |
| `git status --short --branch` and `git ls-files --others --exclude-standard` | Only the responder test, this report, and the progress log changed on `feature/72-oncall-qa`. | 0 each |
| Python byte-prefix comparison against the pre-repair snapshot | All 66,025 original bytes matched exactly, including 299 CRLF and 31 LF-only line endings. | 0 |

## Defensive response handling repair

The responder validates the response containers where it reads Warning events, Loki data, and the Telegram acknowledgement. A malformed diagnostic response uses the existing availability flag and retains previously collected facts. A malformed Telegram acknowledgement uses the existing generic delivery error.

| Mocked response | Verified webhook outcome |
|---|---|
| Kubernetes Warning events with `items: null` | Returns `204` after one delivery attempt. The report retains the pod phase and restart count, includes `kubernetes_unavailable: true`, and omits warning reasons. One pod GET, one Warning events GET, and one Loki query precede delivery. |
| Loki with `data: null` | Returns `204` after one delivery attempt. The report retains the endpoint and collected pod facts and warning reasons, and includes `loki_unavailable: true`. No Tempo request is made. |
| Telegram JSON `null` | Returns `502` after one delivery attempt, writes only `{"level":"ERROR","event":"telegram_delivery_failed"}` to stdout, and leaves stderr empty. The delivery error test also rejects `{"ok": 1}`. |

The three former skips now run as ordinary webhook regressions. All runs used Python 3.12.6, synthetic fixtures, and mocked providers with socket creation and DNS blocked.

| Stage | Command | Result | Exit |
|---|---|---|---|
| RED | `python3.12 -B -m unittest discover -s k8s/observability/tests -v -k test_null` | Three errors and zero skips. Kubernetes raised `TypeError`. Loki and Telegram raised `AttributeError`. | 1 |
| GREEN | `python3.12 -B -m unittest discover -s k8s/observability/tests -v -k test_null` | Three passed, zero failures, zero errors, zero skips. | 0 |
| Full offline suite | `python3.12 -B -m unittest discover -s k8s/observability/tests -v` | 21 passed, zero failures, zero errors, zero skips. | 0 |

The full suite also covers bearer authentication, GET-only Kubernetes diagnostics in the allowed namespaces, and minimized OpenAI and Telegram payloads. The repair covers the three documented shapes. Other malformed nested fields, live provider schemas, Alertmanager retries, real Telegram delivery, and effective cluster RBAC and network policy remain unverified.

A byte comparison against `HEAD:PROGRESS.md` verified that all 68,027 existing bytes were preserved before the appended entry.

## Project skill usage

- **systematic-debugging** traced false expected failures to the decorators and matched each real defect to its originating responder statement.
- **tdd** used the existing webhook and mocked transport boundaries. The injected error reproduced the masking before the repair and surfaced afterward. Forcing a positional selection proved the Loki fixture catches the wrong trace.
- **verification-before-completion** required a fresh full suite, negative probes, Git scope checks, and byte-for-byte progress log verification.
- **code-review** and **writing-plans** guided the original QA cycle's source review and scenario planning.
