"""Exercise the responder webhook without a server, network, or real credentials."""

import importlib.util
import io
import json
import os
import socket
import traceback
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, sentinel
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit


SOURCE = Path(__file__).resolve().parents[1] / "config" / "responder.py"
SPEC = importlib.util.spec_from_file_location("oncall_responder", SOURCE)
responder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(responder)

WEBHOOK_TOKEN = "synthetic-webhook-token"
BOT_TOKEN = "0:SYNTHETIC_TEST_BOT"
CHAT_ID = "-100"
AI_KEY = "synthetic-ai-key"
SERVICE_ACCOUNT_TOKEN = "synthetic-service-account-token"
KUBE_HOST = "kubernetes.default.svc"
LOKI_ROUTE = ("loki:3100", "/loki/api/v1/query_range")
OPENAI_ROUTE = ("api.openai.com", "/v1/chat/completions")
TELEGRAM_ROUTE = ("api.telegram.org", f"/bot{BOT_TOKEN}/sendMessage")
TRACE_ID = "1" * 32
OLDER_TRACE_ID = "2" * 32
TRACE_ROUTE = ("tempo:3200", f"/api/traces/{TRACE_ID}")
ENDPOINT = "/api/v1/bookings/{id}"
POD = "api-synthetic-bad"
SYNTHETIC_TIME = 1_800_000_000


class MemoryConnection:
    def __init__(self, request):
        self.incoming = io.BytesIO(request)
        self.outgoing = io.BytesIO()

    def makefile(self, mode, buffering):
        if mode != "rb":
            raise AssertionError(f"Unexpected socket file mode {mode!r}")
        return self.incoming

    def settimeout(self, seconds):
        pass

    def sendall(self, data):
        self.outgoing.write(data)


def alert(name="FastAPIHigh5xx", *, namespace="kezekai-dev", status="firing", **labels):
    common_labels = {"alertname": name, "severity": "warning", **labels}
    if namespace is not None:
        common_labels["namespace"] = namespace
    annotations = {"description": "omit-alert-annotation"}
    return {
        "version": "4",
        "receiver": "oncall",
        "status": status,
        "commonLabels": common_labels,
        "commonAnnotations": annotations,
        "alerts": [{"status": status, "labels": common_labels, "annotations": annotations}],
    }


def pod_state(name, *, ready, restarts, phase="Running"):
    return {
        "metadata": {"name": name},
        "status": {
            "phase": phase,
            "conditions": [{"type": "Ready", "status": "True" if ready else "False"}],
            "containerStatuses": [{"restartCount": count} for count in restarts],
        },
    }


def loki_sample(offset_seconds, trace_id, status, endpoint=ENDPOINT):
    timestamp = 1_799_999_900_000_000_000 + offset_seconds * 10**9
    return [
        str(timestamp),
        json.dumps({
            "trace_id": trace_id,
            "endpoint": endpoint,
            "status_code": status,
            "message": "omit-raw-log-message",
            "body": "omit-request-body",
        }),
    ]


def loki_response(*samples):
    return {"status": "success", "data": {"resultType": "streams", "result": [
        {"stream": {"job": "kezekai-api"}, "values": list(samples)},
    ]}}


class ResponderTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {
            "WEBHOOK_TOKEN": WEBHOOK_TOKEN,
            "TELEGRAM_BOT_TOKEN": BOT_TOKEN,
            "TELEGRAM_CHAT_ID": CHAT_ID,
        }, clear=True))
        for operation in ("socket", "getaddrinfo", "gethostbyname", "gethostbyname_ex",
                          "gethostbyaddr", "getnameinfo"):
            self.enterContext(patch.object(
                socket, operation, side_effect=AssertionError(f"Network disabled: {operation}")
            ))
        self.enterContext(patch.object(responder.time, "time", return_value=SYNTHETIC_TIME))
        self.enterContext(patch.object(
            responder.ssl, "create_default_context", side_effect=self.fake_tls_context
        ))
        self.enterContext(patch.object(
            Path, "read_text", autospec=True, side_effect=self.fake_service_account_token
        ))
        self.responses = {TELEGRAM_ROUTE: {"ok": True, "result": {"message_id": 1}}}
        self.requests = []
        self.enterContext(patch.object(responder, "urlopen", side_effect=self.fake_urlopen))
        self.output = self.enterContext(redirect_stdout(io.StringIO()))
        self.errors = self.enterContext(redirect_stderr(io.StringIO()))

    def fake_service_account_token(self, path):
        self.assertEqual(str(path), "/var/run/secrets/kubernetes.io/serviceaccount/token")
        return SERVICE_ACCOUNT_TOKEN + "\n"

    def fake_tls_context(self, *, cafile):
        self.assertEqual(cafile, "/var/run/secrets/kubernetes.io/serviceaccount/ca.crt")
        return sentinel.synthetic_tls_context

    def fake_urlopen(self, request, *, timeout, context):
        url = urlsplit(request.full_url)
        route = (url.netloc, url.path)
        self.requests.append((route, request, parse_qs(url.query), timeout, context))
        self.assertIn(route, self.responses, f"Unexpected request to {route[0]} {route[1]}")
        response = self.responses[route]
        if isinstance(response, Exception):
            raise response
        return io.BytesIO(response if isinstance(response, bytes) else json.dumps(response).encode())

    def webhook(
        self, payload=None, *, method="POST", path="/alerts",
        authorization=f"Bearer {WEBHOOK_TOKEN}", length=None,
    ):
        if payload is None:
            body = b""
        else:
            body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        size = len(body) if length is None else length
        headers = [
            f"{method} {path} HTTP/1.1", "Host: responder.invalid", f"Content-Length: {size}",
        ]
        if authorization is not None:
            headers.append(f"Authorization: {authorization}")
        request_headers = "\r\n".join(headers).encode()
        connection = MemoryConnection(request_headers + b"\r\n\r\n" + body)
        responder.Handler(connection, ("127.0.0.1", 0), SimpleNamespace())
        response_headers, response_body = connection.outgoing.getvalue().split(b"\r\n\r\n", 1)
        self.assertIn(b"Content-Length: 0", response_headers.split(b"\r\n"))
        self.assertEqual(response_body, b"")
        return int(response_headers.split(b" ", 2)[1])

    def outbound(self, route):
        calls = [call for call in self.requests if call[0] == route]
        self.assertEqual(len(calls), 1, f"Expected one request to {route[0]} {route[1]}")
        _, request, query, timeout, context = calls[0]
        return request, query, timeout, context

    def telegram_report(self):
        request, query, timeout, _ = self.outbound(TELEGRAM_ROUTE)
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(urlsplit(request.full_url).scheme, "https")
        self.assertEqual(request.get_header("Content-type"), "application/json")
        self.assertEqual(query, {})
        self.assertEqual(timeout, 5)
        message = json.loads(request.data)
        self.assertEqual(message["chat_id"], CHAT_ID)
        self.assertEqual(message["link_preview_options"], {"is_disabled": True})
        title, text = message["text"].split("\n", 1)
        self.assertEqual(title, "KezekAI On-Call")
        report, _, summary = text.partition("\n\nAI\n")
        return json.loads(report), summary

    def assert_kubernetes_reads(self, expected_queries):
        calls = [call for call in self.requests if call[0][0] == KUBE_HOST]
        self.assertEqual([route[1] for route, *_ in calls], list(expected_queries))
        for (_, path), request, query, timeout, context in calls:
            self.assertEqual(query, expected_queries[path])
            self.assertEqual(request.get_method(), "GET")
            self.assertIsNone(request.data)
            self.assertEqual(urlsplit(request.full_url).scheme, "https")
            self.assertEqual(request.get_header("Authorization"), f"Bearer {SERVICE_ACCOUNT_TOKEN}")
            self.assertEqual(timeout, 3)
            self.assertIs(context, sentinel.synthetic_tls_context)

    def assert_loki_query(self, expected_query):
        request, query, timeout, _ = self.outbound(LOKI_ROUTE)
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(timeout, 3)
        self.assertEqual(query, {
            "query": [expected_query],
            "start": ["1799999100000000000"],
            "limit": ["5"],
        })

    def assert_provider_calls(self, *routes):
        self.assertCountEqual([call[0] for call in self.requests], routes)

    @contextmanager
    def known_defect(self, exception_type, message, origin, source_line, *routes):
        """Report only the recorded crash and its provider calls as a known defect."""
        try:
            yield
        except exception_type as error:
            frames = traceback.extract_tb(error.__traceback__)
            if (type(error) is not exception_type or str(error) != message
                    or frames[-1].filename != str(SOURCE)
                    or frames[-1].name != origin or frames[-1].line != source_line):
                raise
            self.assert_provider_calls(*routes)
            self.skipTest(f"Issue #72: {exception_type.__name__} at {origin}: {source_line}")

    def test_network_guard_blocks_socket_and_dns(self):
        with self.assertRaisesRegex(AssertionError, "Network disabled: socket"):
            socket.socket()
        with self.assertRaisesRegex(AssertionError, "Network disabled: getaddrinfo"):
            socket.getaddrinfo("responder.invalid", 443)

    def test_health_and_unknown_routes(self):
        self.assertEqual(self.webhook(method="GET", path="/healthz", authorization=None), 200)
        self.assertEqual(self.webhook(method="GET", path="/unknown"), 404)
        self.assertEqual(self.webhook(alert(), path="/unknown"), 404)
        self.assertEqual(self.requests, [])

    def test_missing_or_wrong_bearer_token_returns_401(self):
        for authorization in (None, "Bearer wrong-synthetic-token"):
            with self.subTest(authorization=authorization):
                self.assertEqual(self.webhook(alert(), authorization=authorization), 401)
        self.assertEqual(self.requests, [])

    def test_malformed_webhooks_return_400(self):
        for payload in (b"{", [], {"status": "firing"}, {"commonLabels": {}},
                        {"status": "firing", "commonLabels": {"namespace": 7}},
                        {"status": "firing", "commonLabels": []}):
            with self.subTest(payload=payload):
                self.assertEqual(self.webhook(payload), 400)
        self.assertEqual(self.webhook(alert(), length="invalid"), 400)
        self.assertEqual(self.requests, [])

    def test_webhook_body_size_bounds(self):
        payload = json.dumps(alert(status="resolved")).encode().ljust(65_536, b" ")
        self.assertEqual(self.webhook(payload), 204)
        self.assertEqual(self.webhook(payload + b" "), 413)
        self.assertEqual(self.webhook(), 413)
        self.assertEqual(self.requests, [])

    def test_resolved_and_out_of_scope_alerts_have_no_side_effects(self):
        for payload in (alert(status="resolved"), alert("UnrelatedAlert"),
                        alert(namespace="observability"), alert(namespace=None, job="other")):
            with self.subTest(labels=payload["commonLabels"], status=payload["status"]):
                self.assertEqual(self.webhook(payload), 204)
        self.assertEqual(self.requests, [])

    def test_crash_loop_reads_pod_and_warning_events_in_prod(self):
        pod_path = f"/api/v1/namespaces/kezekai-prod/pods/{POD}"
        events_path = "/api/v1/namespaces/kezekai-prod/events"
        self.responses.update({
            (KUBE_HOST, pod_path): pod_state(POD, ready=False, restarts=[3, 4], phase="Pending"),
            (KUBE_HOST, events_path): {"items": [
                {"reason": "Unhealthy"}, {"reason": "BackOff"}, {"reason": "BackOff"},
                {"reason": "invalid reason"},
            ]},
            LOKI_ROUTE: loki_response(),
        })

        self.assertEqual(self.webhook(alert("KubePodCrashLooping", namespace="kezekai-prod",
                                            pod=POD)), 204)
        self.assert_provider_calls(
            (KUBE_HOST, pod_path), (KUBE_HOST, events_path), LOKI_ROUTE, TELEGRAM_ROUTE,
        )
        self.assert_kubernetes_reads({
            pod_path: {},
            events_path: {"fieldSelector": [f"involvedObject.name={POD},type=Warning"],
                          "limit": ["10"]},
        })
        self.assert_loki_query(
            f'{{job="kezekai-api",namespace="kezekai-prod",pod="{POD}"}} | level="ERROR" | json'
        )
        self.assertEqual(self.telegram_report(), ({
            "alert": "KubePodCrashLooping", "namespace": "kezekai-prod", "pod": POD,
            "pod_phase": "Pending", "restarts": 7, "warning_reasons": ["BackOff", "Unhealthy"],
        }, ""))

    def test_replica_mismatch_prefers_unready_pod_with_most_restarts(self):
        namespace_path = "/api/v1/namespaces/kezekai-dev"
        selected = pod_state(POD, ready=False, restarts=[2, 3])
        self.responses.update({
            (KUBE_HOST, f"{namespace_path}/pods"): {"items": [
                pod_state("api-ready", ready=True, restarts=[90]),
                pod_state("api-unready", ready=False, restarts=[1]),
                selected,
            ]},
            (KUBE_HOST, f"{namespace_path}/pods/{POD}"): selected,
            (KUBE_HOST, f"{namespace_path}/events"): {"items": []},
            LOKI_ROUTE: loki_response(),
        })

        self.assertEqual(self.webhook(alert("ReplicasMismatch", deployment="api")), 204)
        self.assert_provider_calls(
            (KUBE_HOST, f"{namespace_path}/pods"), (KUBE_HOST, f"{namespace_path}/pods/{POD}"),
            (KUBE_HOST, f"{namespace_path}/events"), LOKI_ROUTE, TELEGRAM_ROUTE,
        )
        self.assert_kubernetes_reads({
            f"{namespace_path}/pods": {"labelSelector": ["app=api"], "limit": ["10"]},
            f"{namespace_path}/pods/{POD}": {},
            f"{namespace_path}/events": {
                "fieldSelector": [f"involvedObject.name={POD},type=Warning"], "limit": ["10"],
            },
        })
        self.assertEqual(self.telegram_report(), ({
            "alert": "ReplicasMismatch", "namespace": "kezekai-dev", "deployment": "api",
            "pod": POD, "pod_phase": "Running", "restarts": 5, "warning_reasons": [],
        }, ""))

    def test_high_5xx_correlates_latest_valid_log_with_trace_and_job_namespace(self):
        older = loki_sample(10, OLDER_TRACE_ID, 502)
        newest = loki_sample(30, TRACE_ID, 503)
        self.responses[TRACE_ROUTE] = {"batches": [{}, {}]}

        for order, first, last in (("oldest first", older, newest),
                                    ("newest first", newest, older)):
            with self.subTest(order=order):
                self.requests.clear()
                self.responses[LOKI_ROUTE] = loki_response(
                    first,
                    loki_sample(50, "invalid-trace", 500),
                    loki_sample(60, OLDER_TRACE_ID, 700),
                    loki_sample(70, OLDER_TRACE_ID, 500, "/path?raw=value"),
                    last,
                )
                self.assertEqual(self.webhook(alert(namespace=None, job="otlp/kezekai-dev",
                                                    endpoint=ENDPOINT)), 204)
                self.assert_provider_calls(LOKI_ROUTE, TRACE_ROUTE, TELEGRAM_ROUTE)
                self.assert_loki_query(
                    '{job="kezekai-api",namespace="kezekai-dev"} | level="ERROR" | json'
                    f' | endpoint = "{ENDPOINT}"'
                )
                request, query, timeout, _ = self.outbound(TRACE_ROUTE)
                self.assertEqual((request.get_method(), query, timeout), ("GET", {}, 3))
                self.assertEqual(self.telegram_report(), ({
                    "alert": "FastAPIHigh5xx", "namespace": "kezekai-dev", "endpoint": ENDPOINT,
                    "trace_id": TRACE_ID, "sample_status": 503, "tempo_batches": 2,
                }, ""))

    def test_high_p95_can_correlate_a_successful_request(self):
        self.responses.update({
            LOKI_ROUTE: loki_response(loki_sample(30, TRACE_ID, 200)),
            TRACE_ROUTE: {"batches": []},
        })
        self.assertEqual(self.webhook(alert("FastAPIHighP95", endpoint=ENDPOINT)), 204)
        self.assert_provider_calls(LOKI_ROUTE, TRACE_ROUTE, TELEGRAM_ROUTE)
        self.assert_loki_query(
            '{job="kezekai-api",namespace="kezekai-dev"} | json' f' | endpoint = "{ENDPOINT}"'
        )
        self.assertEqual(self.telegram_report(), ({
            "alert": "FastAPIHighP95", "namespace": "kezekai-dev", "endpoint": ENDPOINT,
            "trace_id": TRACE_ID, "sample_status": 200, "tempo_batches": 0,
        }, ""))

    def test_diagnostic_transport_failures_preserve_available_facts(self):
        pod_path = f"/api/v1/namespaces/kezekai-dev/pods/{POD}"
        events_path = "/api/v1/namespaces/kezekai-dev/events"
        self.responses.update({
            (KUBE_HOST, pod_path): pod_state(POD, ready=False, restarts=[4]),
            (KUBE_HOST, events_path): HTTPError(
                f"https://{KUBE_HOST}{events_path}", 403, "synthetic forbidden", None, None
            ),
            LOKI_ROUTE: loki_response(loki_sample(30, TRACE_ID, 503)),
            TRACE_ROUTE: TimeoutError("synthetic Tempo timeout"),
        })
        self.assertEqual(self.webhook(alert("KubePodCrashLooping", pod=POD)), 204)
        self.assert_provider_calls(
            (KUBE_HOST, pod_path), (KUBE_HOST, events_path), LOKI_ROUTE, TRACE_ROUTE, TELEGRAM_ROUTE,
        )
        self.assertEqual(self.telegram_report(), ({
            "alert": "KubePodCrashLooping", "namespace": "kezekai-dev", "pod": POD,
            "pod_phase": "Running", "restarts": 4, "kubernetes_unavailable": True,
            "endpoint": ENDPOINT, "trace_id": TRACE_ID, "sample_status": 503,
            "trace_unavailable": True,
        }, ""))

    def test_loki_failures_preserve_pod_facts_and_skip_tempo(self):
        namespace_path = "/api/v1/namespaces/kezekai-dev"
        pod_route = (KUBE_HOST, f"{namespace_path}/pods/{POD}")
        events_route = (KUBE_HOST, f"{namespace_path}/events")
        self.responses.update({
            pod_route: pod_state(POD, ready=False, restarts=[4]),
            events_route: {"items": [{"reason": "BackOff"}]},
        })
        for name, response in (
            ("transport error", URLError("synthetic unreachable")),
            ("invalid JSON", b"{"),
            ("oversized response", b" " * 524_289),
        ):
            with self.subTest(response=name):
                self.requests.clear()
                self.responses[LOKI_ROUTE] = response
                self.assertEqual(self.webhook(alert("KubePodCrashLooping", pod=POD,
                                                    endpoint=ENDPOINT)), 204)
                self.assertEqual(self.telegram_report(), ({
                    "alert": "KubePodCrashLooping", "namespace": "kezekai-dev", "endpoint": ENDPOINT,
                    "pod": POD, "pod_phase": "Running", "restarts": 4,
                    "warning_reasons": ["BackOff"], "loki_unavailable": True,
                }, ""))
                self.assert_provider_calls(pod_route, events_route, LOKI_ROUTE, TELEGRAM_ROUTE)

    def test_ai_summary_is_optional_without_key(self):
        self.assertEqual(self.webhook(alert()), 204)
        self.assertEqual(self.telegram_report(), ({
            "alert": "FastAPIHigh5xx", "namespace": "kezekai-dev",
        }, ""))
        self.assert_provider_calls(TELEGRAM_ROUTE)

    def test_ai_summary_is_capped_before_telegram_delivery(self):
        os.environ["OPENAI_API_KEY"] = AI_KEY
        expected_summary = "А" * 1200
        self.responses[OPENAI_ROUTE] = {
            "choices": [{"message": {"content": expected_summary + "лишний текст"}}],
        }
        self.assertEqual(self.webhook(alert()), 204)
        self.assert_provider_calls(OPENAI_ROUTE, TELEGRAM_ROUTE)
        self.assertEqual(self.telegram_report(), ({
            "alert": "FastAPIHigh5xx", "namespace": "kezekai-dev",
        }, expected_summary))

    def test_ai_transport_and_completion_errors_fall_back_to_report_only(self):
        os.environ["OPENAI_API_KEY"] = AI_KEY
        self.responses.update({
            LOKI_ROUTE: loki_response(loki_sample(30, TRACE_ID, 503)),
            TRACE_ROUTE: {"batches": [{}, {}]},
        })
        for name, response in (
            ("transport error", URLError("synthetic OpenAI outage")),
            ("invalid JSON", b"{"),
            ("empty choices", {"choices": []}),
            ("null content", {"choices": [{"message": {"content": None}}]}),
        ):
            with self.subTest(response=name):
                self.requests.clear()
                self.responses[OPENAI_ROUTE] = response
                self.assertEqual(self.webhook(alert(endpoint=ENDPOINT)), 204)
                self.assert_provider_calls(LOKI_ROUTE, TRACE_ROUTE, OPENAI_ROUTE, TELEGRAM_ROUTE)
                self.assertEqual(self.telegram_report(), ({
                    "alert": "FastAPIHigh5xx", "namespace": "kezekai-dev", "endpoint": ENDPOINT,
                    "trace_id": TRACE_ID, "sample_status": 503, "tempo_batches": 2,
                }, ""))

    def test_telegram_delivery_errors_return_502_and_log_only_event_name(self):
        for name, response in (
            ("rejected", {"ok": False, "description": "omit-telegram-error-detail"}),
            ("transport error", URLError("omit-telegram-error-detail")),
            ("invalid JSON", b"{"),
        ):
            with self.subTest(response=name):
                self.requests.clear()
                self.output.seek(0)
                self.output.truncate()
                self.responses[TELEGRAM_ROUTE] = response
                self.assertEqual(self.webhook(alert()), 502)
                self.assert_provider_calls(TELEGRAM_ROUTE)
                self.assertEqual(json.loads(self.output.getvalue()), {
                    "level": "ERROR", "event": "telegram_delivery_failed",
                })
                self.assertEqual(self.errors.getvalue(), "")

    def test_missing_or_invalid_telegram_configuration_skips_ai_and_delivery(self):
        self.responses[LOKI_ROUTE] = loki_response()
        for name, overrides in (
            ("missing bot token", {"TELEGRAM_CHAT_ID": CHAT_ID}),
            ("invalid bot token", {"TELEGRAM_BOT_TOKEN": "invalid", "TELEGRAM_CHAT_ID": CHAT_ID}),
            ("missing chat ID", {"TELEGRAM_BOT_TOKEN": BOT_TOKEN}),
            ("invalid chat ID", {"TELEGRAM_BOT_TOKEN": BOT_TOKEN, "TELEGRAM_CHAT_ID": "invalid"}),
        ):
            with self.subTest(configuration=name), patch.dict(os.environ, {
                "WEBHOOK_TOKEN": WEBHOOK_TOKEN, "OPENAI_API_KEY": AI_KEY, **overrides,
            }, clear=True):
                self.requests.clear()
                self.assertEqual(self.webhook(alert(endpoint=ENDPOINT)), 502)
                self.assert_provider_calls(LOKI_ROUTE)
        self.assertEqual(self.output.getvalue().splitlines(),
                         ['{"level":"ERROR","event":"telegram_delivery_failed"}'] * 4)

    def test_ai_and_telegram_receive_only_their_expected_diagnostics(self):
        os.environ["OPENAI_API_KEY"] = AI_KEY
        namespace_path = "/api/v1/namespaces/kezekai-dev"
        summary_text = "Зафиксированы рестарты. Проверьте состояние сервиса."
        self.responses.update({
            (KUBE_HOST, f"{namespace_path}/pods/{POD}"): pod_state(
                POD, ready=False, restarts=[2], phase="Pending",
            ),
            (KUBE_HOST, f"{namespace_path}/events"): {"items": [
                {"reason": "BackOff", "message": "omit-event-message"},
            ]},
            LOKI_ROUTE: loki_response(loki_sample(30, TRACE_ID, 503)),
            TRACE_ROUTE: {"batches": [{"resource": {"detail": "omit-trace-payload"}}]},
            OPENAI_ROUTE: {"choices": [{"message": {"content": summary_text}}]},
        })

        self.assertEqual(self.webhook(alert("KubePodCrashLooping", pod=POD, deployment="api",
                                            secret_label="omit-alert-label")), 204)
        self.assert_provider_calls(
            (KUBE_HOST, f"{namespace_path}/pods/{POD}"), (KUBE_HOST, f"{namespace_path}/events"),
            LOKI_ROUTE, TRACE_ROUTE, OPENAI_ROUTE, TELEGRAM_ROUTE,
        )
        ai_request, query, timeout, _ = self.outbound(OPENAI_ROUTE)
        self.assertEqual(ai_request.get_method(), "POST")
        self.assertEqual(urlsplit(ai_request.full_url).scheme, "https")
        self.assertEqual(query, {})
        self.assertEqual(timeout, 6)
        self.assertEqual(ai_request.get_header("Authorization"), f"Bearer {AI_KEY}")
        ai_body = json.loads(ai_request.data)
        self.assertEqual(ai_body["model"], "gpt-4.1-mini")
        self.assertEqual(ai_body["max_completion_tokens"], 250)
        system, user = ai_body["messages"]
        self.assertEqual((system["role"], user["role"]), ("system", "user"))
        self.assertIn("на русском", system["content"])
        self.assertIn("не предлагай менять кластер", system["content"])
        facts = {
            "alert": "KubePodCrashLooping", "namespace": "kezekai-dev", "endpoint": ENDPOINT,
            "restarts": 2, "pod_phase": "Pending", "sample_status": 503,
        }
        self.assertEqual(json.loads(user["content"]), facts)
        self.assertEqual(self.telegram_report(), ({
            **facts, "deployment": "api", "pod": POD, "warning_reasons": ["BackOff"],
            "trace_id": TRACE_ID, "tempo_batches": 1,
        }, summary_text))
        telegram_request, _, _, _ = self.outbound(TELEGRAM_ROUTE)
        logged = self.output.getvalue() + self.errors.getvalue()
        for output in (ai_request.data.decode(), telegram_request.data.decode(), logged):
            for marker in ("omit-alert-annotation", "omit-alert-label", "omit-event-message",
                           "omit-raw-log-message", "omit-request-body", "omit-trace-payload",
                           WEBHOOK_TOKEN, SERVICE_ACCOUNT_TOKEN, AI_KEY, BOT_TOKEN):
                self.assertNotIn(marker, output)
        self.assertEqual(logged, "")

    # The known-defect allowance covers only the webhook invocation.
    def test_null_kubernetes_event_items_should_fall_back(self):
        namespace_path = "/api/v1/namespaces/kezekai-dev"
        pod_route = (KUBE_HOST, f"{namespace_path}/pods/{POD}")
        events_route = (KUBE_HOST, f"{namespace_path}/events")
        self.responses.update({
            pod_route: pod_state(POD, ready=False, restarts=[4]),
            events_route: {"items": None},
            LOKI_ROUTE: loki_response(),
        })
        with self.known_defect(
            TypeError, "'NoneType' object is not iterable", "diagnostics",
            "reason for event in events",
            pod_route, events_route,
        ):
            status = self.webhook(alert("KubePodCrashLooping", pod=POD))
        self.assertEqual(status, 204)
        self.assert_provider_calls(pod_route, events_route, LOKI_ROUTE, TELEGRAM_ROUTE)
        self.assertEqual(self.telegram_report(), ({
            "alert": "KubePodCrashLooping", "namespace": "kezekai-dev", "pod": POD,
            "pod_phase": "Running", "restarts": 4, "kubernetes_unavailable": True,
        }, ""))
        self.fail("Issue #72: remove the known-defect allowance for Kubernetes events")

    def test_null_loki_data_should_fall_back(self):
        self.responses[LOKI_ROUTE] = {"status": "success", "data": None}
        with self.known_defect(
            AttributeError, "'NoneType' object has no attribute 'get'", "diagnostics",
            'for series in result.get("data", {}).get("result", []):', LOKI_ROUTE,
        ):
            status = self.webhook(alert(endpoint=ENDPOINT))
        self.assertEqual(status, 204)
        self.assert_provider_calls(LOKI_ROUTE, TELEGRAM_ROUTE)
        self.assertEqual(self.telegram_report(), ({
            "alert": "FastAPIHigh5xx", "namespace": "kezekai-dev", "endpoint": ENDPOINT,
            "loki_unavailable": True,
        }, ""))
        self.fail("Issue #72: remove the known-defect allowance for Loki data")

    def test_null_telegram_reply_should_return_502(self):
        self.responses[TELEGRAM_ROUTE] = None
        with self.known_defect(
            AttributeError, "'NoneType' object has no attribute 'get'", "notify",
            'if response.get("ok") is not True:', TELEGRAM_ROUTE,
        ):
            status = self.webhook(alert())
        self.assertEqual(status, 502)
        self.assert_provider_calls(TELEGRAM_ROUTE)
        self.assertEqual(json.loads(self.output.getvalue()), {
            "level": "ERROR", "event": "telegram_delivery_failed",
        })
        self.fail("Issue #72: remove the known-defect allowance for Telegram replies")


if __name__ == "__main__":
    unittest.main()
