"""Authenticated Alertmanager webhook. Read-only diagnostics and bounded output."""
import hmac
import json
import os
import re
import ssl
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

NAMESPACES = {"kezekai-prod", "kezekai-dev"}
ALERTS = {"KubePodCrashLooping", "ReplicasMismatch", "FastAPIHigh5xx", "FastAPIHighP95"}
NAME = re.compile(r"[a-z0-9][a-z0-9.-]{0,252}")
TRACE = re.compile(r"[a-f0-9]{32}")
ENDPOINT = re.compile(r"/[a-zA-Z0-9_/{}/-]{0,159}")
TOKEN_PATH = Path("/var/run/secrets/kubernetes.io/serviceaccount")
API = "https://kubernetes.default.svc"
MAX_BODY = 65536


def read_json(url, *, headers=None, body=None, context=None, timeout=3, limit=524288):
    data = json.dumps(body).encode() if body is not None else None
    with urlopen(Request(url, data=data, headers=headers or {}), timeout=timeout,
                 context=context) as response:
        raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("response too large")
    return json.loads(raw)


def kube(path):
    return read_json(
        API + path, headers={"Authorization": "Bearer " + (TOKEN_PATH / "token").read_text().strip()},
        context=ssl.create_default_context(cafile=str(TOKEN_PATH / "ca.crt")),
    )


def safe(pattern, value):
    return value if isinstance(value, str) and pattern.fullmatch(value) else ""


def count_pod_restarts(pod):
    return sum(item.get("restartCount", 0)
               for item in pod.get("status", {}).get("containerStatuses", []))


def pod_ready(pod):
    return any(condition.get("type") == "Ready" and condition.get("status") == "True"
               for condition in pod.get("status", {}).get("conditions", []))


def diagnostics(labels):
    name = labels.get("alertname")
    namespace = labels.get("namespace") or labels.get("job", "").split("/")[-1]
    if name not in ALERTS or namespace not in NAMESPACES:
        return None
    pod = safe(NAME, labels.get("pod"))
    deployment = safe(NAME, labels.get("deployment"))
    endpoint = safe(ENDPOINT, labels.get("endpoint"))
    report = {"alert": name, "namespace": namespace}
    if deployment:
        report["deployment"] = deployment
    if endpoint:
        report["endpoint"] = endpoint
    ns_path = f"/api/v1/namespaces/{namespace}"
    try:
        if deployment and not pod:
            selector = urlencode({"labelSelector": f"app={deployment}", "limit": 10})
            candidates = kube(f"{ns_path}/pods?{selector}").get("items", [])
            if candidates:
                candidate = max(candidates, key=lambda item: (not pod_ready(item), count_pod_restarts(item)))
                pod = safe(NAME, candidate.get("metadata", {}).get("name"))
        if pod:
            report["pod"] = pod
            state = kube(f"{ns_path}/pods/{pod}")
            report["restarts"] = count_pod_restarts(state)
            report["pod_phase"] = safe(re.compile(r"Pending|Running|Succeeded|Failed|Unknown"),
                                       state.get("status", {}).get("phase"))
            query = urlencode({"fieldSelector": f"involvedObject.name={pod},type=Warning", "limit": 10})
            event_response = kube(f"{ns_path}/events?{query}")
            if not isinstance(event_response, dict):
                raise ValueError("invalid Kubernetes events response")
            events = event_response.get("items", [])
            if not isinstance(events, list):
                raise ValueError("invalid Kubernetes event items")
            report["warning_reasons"] = sorted({
                reason for event in events
                if (reason := safe(re.compile(r"[A-Za-z]{1,40}"), event.get("reason")))
            })
    except (URLError, OSError, ValueError):
        report["kubernetes_unavailable"] = True

    if endpoint or name in {"KubePodCrashLooping", "ReplicasMismatch"}:
        # Promtail preserves only sanitized request records; pod is a bounded stream label.
        stream = '{job="kezekai-api",namespace="%s"%s}' % (
            namespace, f',pod="{pod}"' if pod else "",
        )
        endpoint_filter = f' | endpoint = "{endpoint}"' if endpoint else ""
        errors = ' | level="ERROR"' if name != "FastAPIHighP95" else ""
        query = urlencode({
            "query": stream + errors + " | json" + endpoint_filter,
            "start": (int(time.time()) - 900) * 10**9, "limit": 5,
        })
        try:
            result = read_json("http://loki:3100/loki/api/v1/query_range?" + query)
            if not isinstance(result, dict):
                raise ValueError("invalid Loki response")
            data = result.get("data", {})
            if not isinstance(data, dict):
                raise ValueError("invalid Loki data")
            samples = []
            for series in data.get("result", []):
                for timestamp, line in series.get("values", []):
                    entry = json.loads(line)
                    trace_id = safe(TRACE, entry.get("trace_id"))
                    route = safe(ENDPOINT, entry.get("endpoint"))
                    code = entry.get("status_code")
                    if trace_id and route and isinstance(code, int) and 100 <= code <= 599:
                        samples.append((int(timestamp), trace_id, route, code))
            if samples:
                _, trace_id, route, code = max(samples)
                report.update(trace_id=trace_id, endpoint=endpoint or route, sample_status=code)
                try:
                    trace = read_json(f"http://tempo:3200/api/traces/{trace_id}")
                    report["tempo_batches"] = len(trace.get("batches", []))
                except (URLError, OSError, ValueError):
                    report["trace_unavailable"] = True
        except (URLError, OSError, ValueError):
            report["loki_unavailable"] = True
    return report


def ai_summary(report):
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return ""
    # Only normalized operational fields reach the model. No pod names, trace IDs,
    # HTTP contents, events messages, log text or credentials.
    facts = {k: v for k, v in report.items() if k in {
        "alert", "namespace", "endpoint", "restarts", "pod_phase",
        "sample_status", "kubernetes_unavailable", "loki_unavailable", "trace_unavailable",
    }}
    try:
        result = read_json(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            body={
                "model": "gpt-4.1-mini", "max_completion_tokens": 250,
                "messages": [
                    {"role": "system", "content": (
                        "Ты SRE. По фактам кратко напиши на русском, что известно, "
                        "что ещё проверить. Не выдумывай причины и не предлагай менять кластер."
                    )},
                    {"role": "user", "content": json.dumps(facts)},
                ],
            },
            timeout=6,
        )
        return result["choices"][0]["message"]["content"][:1200]
    except (URLError, OSError, ValueError, KeyError, TypeError, IndexError):
        return ""


def notify(report):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat = os.environ["TELEGRAM_CHAT_ID"]
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token) or not re.fullmatch(r"-?[0-9]+", chat):
        raise ValueError("invalid Telegram configuration")
    text = "KezekAI On-Call\n" + json.dumps(report, ensure_ascii=False, indent=2)
    summary = ai_summary(report)
    if summary:
        text += "\n\nAI\n" + summary
    response = read_json(
        f"https://api.telegram.org/bot{token}/sendMessage",
        headers={"Content-Type": "application/json"},
        body={"chat_id": chat, "text": text, "link_preview_options": {"is_disabled": True}},
        timeout=5,
    )
    if not isinstance(response, dict) or response.get("ok") is not True:
        raise ValueError("Telegram delivery failed")


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_):
        pass

    def finish_status(self, status):
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        self.finish_status(200 if self.path == "/healthz" else 404)

    def do_POST(self):
        if self.path != "/alerts":
            self.finish_status(404)
            return
        expected = ("Bearer " + os.environ["WEBHOOK_TOKEN"]).encode()
        if not hmac.compare_digest(self.headers.get("Authorization", "").encode(), expected):
            self.finish_status(401)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY:
                self.finish_status(413)
                return
            payload = json.loads(self.rfile.read(size))
            labels = payload["commonLabels"]
            if not isinstance(labels, dict) or not all(isinstance(v, str) for v in labels.values()):
                raise TypeError
            if payload["status"] != "firing":
                self.finish_status(204)
                return
        except (OSError, ValueError, KeyError, TypeError):
            self.finish_status(400)
            return
        report = diagnostics(labels)
        if report:
            try:
                notify(report)
            except (URLError, OSError, ValueError, KeyError):
                print('{"level":"ERROR","event":"telegram_delivery_failed"}', flush=True)
                self.finish_status(502)
                return
        self.finish_status(204)


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
