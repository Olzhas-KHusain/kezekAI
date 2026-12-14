"""HTTP telemetry with bounded labels and no application payloads."""
import json
import logging
import os
import re
import time
from secrets import token_hex

from opentelemetry import trace
from opentelemetry.propagators.textmap import default_getter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.trace import format_span_id, format_trace_id
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from starlette.responses import PlainTextResponse

REQUEST_ID = re.compile(r"[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"}


class RequestFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "level": record.levelname,
            **{
                field: getattr(record, field, None)
                for field in ("trace_id", "span_id", "endpoint", "status_code", "method")
            },
        })


def configure_logging():
    import sys

    formatter = RequestFormatter()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    logging.basicConfig(handlers=[handler], level=logging.INFO, force=True)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True
    logging.getLogger("uvicorn.access").disabled = True


class RequestTelemetry:
    def __init__(self, app, api_prefix, meter=None, otlp_logs=None):
        self.app = app
        self.api_prefix = api_prefix
        self.duration = meter.create_histogram(
            "kezekai.http.duration", unit="s",
            explicit_bucket_boundaries_advisory=[.005, .01, .025, .05, .1, .25, .5, 1, 1.5, 2, 5, 10],
        ) if meter else None
        self.otlp_logs = otlp_logs

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        context = trace.get_current_span().get_span_context()
        trace_id = format_trace_id(context.trace_id)
        span_id = format_span_id(context.span_id)
        method = scope["method"] if scope["method"] in METHODS else "OTHER"
        status_code = 500
        endpoint = "unmatched"
        started = time.monotonic()
        response_started = False

        async def send_response(message):
            nonlocal status_code, response_started, endpoint
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                endpoint = getattr(scope.get("route"), "path", "unmatched")
                # Lazy FastAPI routers expose the inner route without the include prefix.
                if (endpoint.startswith("/") and not endpoint.startswith(self.api_prefix + "/")
                        and scope["path"].startswith(self.api_prefix + "/")):
                    endpoint = self.api_prefix + endpoint
                span = trace.get_current_span()
                span.set_attribute("http.route", endpoint)
                span.update_name(f"{method} {endpoint}")
                message["headers"] = [
                    (key, value) for key, value in message.get("headers", [])
                    if key.lower() != b"x-trace-id"
                ] + [(b"x-trace-id", trace_id.encode("ascii"))]
            await send(message)

        try:
            await self.app(scope, receive, send_response)
        except Exception:
            if response_started:
                raise
            trace.get_current_span().set_status(trace.StatusCode.ERROR)
            await PlainTextResponse("Internal Server Error", status_code=500)(scope, receive, send_response)
        finally:
            fields = dict(trace_id=trace_id, span_id=span_id, endpoint=endpoint,
                          status_code=status_code, method=method)
            level = logging.ERROR if status_code >= 500 else logging.INFO
            logging.getLogger("app.request").log(level, "http_request", extra=fields)
            if self.otlp_logs and status_code >= 500:
                self.otlp_logs.log(level, "http_request", extra=fields)
            if self.duration:
                self.duration.record(time.monotonic() - started, {
                    "endpoint": endpoint, "method": method, "status_code": str(status_code),
                })


class RequestIDTraceContext(TraceContextTextMapPropagator):
    """Accept a canonical request ID as a trace seed when W3C context is invalid."""

    def extract(self, carrier, context=None, getter=default_getter):
        extracted = super().extract(carrier, context, getter)
        if trace.get_current_span(extracted).get_span_context().is_valid:
            return extracted
        request_ids = getter.get(carrier, "x-request-id") or []
        if len(request_ids) != 1 or not REQUEST_ID.fullmatch(request_ids[0]):
            return extracted
        seed = request_ids[0].replace("-", "")
        if int(seed, 16) == 0:
            return extracted

        return super().extract({"traceparent": f"00-{seed}-{token_hex(8)}-01"}, context)


def instrument(app, engine, api_prefix):
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.instrumentation.logging import LoggingInstrumentor
    from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from opentelemetry.propagate import set_global_textmap
    from opentelemetry.sdk.resources import Resource

    # Drop baggage, including untrusted data supplied by callers.
    set_global_textmap(RequestIDTraceContext())
    LoggingInstrumentor().instrument(set_logging_format=False)
    configure_logging()
    resource = Resource.create()
    provider = TracerProvider(resource=resource)
    trace.set_tracer_provider(provider)
    meter = None
    error_logger = None

    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
        from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.instrumentation.logging.handler import LoggingHandler
        from opentelemetry.sdk.logs import LoggerProvider
        from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
        from opentelemetry.metrics import Observation
        from opentelemetry.sdk.metrics import MeterProvider
        from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
        metrics = MeterProvider(resource=resource, metric_readers=[
            PeriodicExportingMetricReader(OTLPMetricExporter(), export_interval_millis=15000),
        ])
        meter = metrics.get_meter("kezekai")
        meter.create_observable_gauge("kezekai.db.pool.connections", callbacks=[
            lambda _: [Observation(engine.pool.checkedin(), {"state": "idle"}),
                       Observation(engine.pool.checkedout(), {"state": "in_use"})],
        ])
        logs = LoggerProvider(resource=resource)
        logs.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
        error_logger = logging.getLogger("app.otlp")
        error_logger.propagate = False
        error_logger.addHandler(LoggingHandler(level=logging.ERROR, logger_provider=logs))

    app.add_middleware(RequestTelemetry, api_prefix=api_prefix, meter=meter, otlp_logs=error_logger)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider,
                                       exclude_spans=["receive", "send"])
    if meter:
        SQLAlchemyInstrumentor().instrument(engine=engine, tracer_provider=provider)
        PsycopgInstrumentor().instrument(tracer_provider=provider, capture_parameters=False)
        if engine.url.drivername.endswith("+asyncpg"):
            from opentelemetry.instrumentation.asyncpg import AsyncPGInstrumentor

            AsyncPGInstrumentor().instrument(tracer_provider=provider)
        HTTPXClientInstrumentor().instrument(tracer_provider=provider)
