import json
import logging
import os
import subprocess
import sys

import pytest

from app.telemetry import RequestFormatter


@pytest.mark.parametrize(
    ("headers", "trace_id"),
    [
        ({"traceparent": "00-11111111111111111111111111111111-2222222222222222-01",
          "X-Request-ID": "33333333-3333-4333-8333-333333333333"}, "1" * 32),
        ({"X-Request-ID": "33333333-3333-4333-8333-333333333333"},
         "33333333333343338333333333333333"),
        ({"X-Request-ID": "arbitrary-data"}, None),
    ],
)
def test_trace_response(client, headers, trace_id):
    response = client.get("/health", headers=headers)
    assert response.status_code == 200
    actual = response.headers["x-trace-id"]
    assert len(actual) == 32 and int(actual, 16)
    if trace_id:
        assert actual == trace_id


def test_formatter_only_emits_allowlisted_request_fields():
    record = logging.LogRecord("test", logging.ERROR, "", 0, "password=%s", ("secret",), None)
    record.trace_id = "1" * 32
    record.span_id = "2" * 16
    record.endpoint = "/api/v1/bookings/{booking_id}"
    record.status_code = 500
    record.method = "GET"
    record.arbitrary = "user@example.invalid"
    formatted = RequestFormatter().format(record)
    assert json.loads(formatted) == {
        "level": "ERROR",
        "trace_id": "1" * 32,
        "span_id": "2" * 16,
        "endpoint": "/api/v1/bookings/{booking_id}",
        "status_code": 500,
        "method": "GET",
    }


def test_app_imports_with_otlp_endpoint():
    """Production sets the OTLP endpoint, which activates extra imports."""
    env = {**os.environ, "OTEL_EXPORTER_OTLP_ENDPOINT": "http://127.0.0.1:1"}
    result = subprocess.run(
        [sys.executable, "-c", "import app.main"],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr


def test_cors_preflight_succeeds(client):
    response = client.options(
        "/api/v1/auth/register-owner",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_route_labels_do_not_use_path_parameters(client, caplog):
    with caplog.at_level(logging.INFO, logger="app.request"):
        response = client.get("/api/v1/public/businesses/synthetic-tenant")
    request_log = next(record for record in caplog.records if record.name == "app.request")
    assert response.status_code == request_log.status_code == 404
    assert request_log.endpoint == "/api/v1/public/businesses/{slug}"
    assert request_log.trace_id == response.headers["x-trace-id"]
