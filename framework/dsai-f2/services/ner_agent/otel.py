import os
import logging

from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry._logs import set_logger_provider
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter

# ✅ Read endpoint from env — set per service in docker-compose
OTEL_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://otel-collector:4317")


def setup_otel(service_name: str, app=None):
    """
    Call once at startup.
    - For gRPC services  → setup_otel("topic-agent")
    - For FastAPI services → setup_otel("topic-agent", app=app)
    """
    resource = Resource.create({"service.name": service_name})

    # ── Tracing ──
    trace_provider = TracerProvider(resource=resource)
    trace.set_tracer_provider(trace_provider)
    trace_provider.add_span_processor(
        BatchSpanProcessor(
            OTLPSpanExporter(endpoint=OTEL_ENDPOINT, insecure=True)
        )
    )

    # ── Metrics ──
    metric_reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(endpoint=OTEL_ENDPOINT, insecure=True)
    )
    metrics.set_meter_provider(
        MeterProvider(resource=resource, metric_readers=[metric_reader])
    )

    # ── Instrument outgoing HTTP calls ──
    RequestsInstrumentor().instrument()

    # ── FastAPI instrumentation — only if app is passed ──
    if app is not None:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        FastAPIInstrumentor.instrument_app(app)

    # ── Logging ──
    logging.basicConfig(level=logging.INFO)

    # ── Also setup log export ──
    setup_logging(service_name)

    logging.getLogger(__name__).info(
        f"✅ OTel setup complete | service={service_name} | endpoint={OTEL_ENDPOINT}"
    )


def setup_logging(service_name: str):
    """
    Exports Python logs to otel-collector.
    Called automatically by setup_otel() — no need to call separately.
    """
    resource = Resource.create({"service.name": service_name})

    logger_provider = LoggerProvider(resource=resource)
    set_logger_provider(logger_provider)

    logger_provider.add_log_record_processor(
        BatchLogRecordProcessor(
            OTLPLogExporter(endpoint=OTEL_ENDPOINT, insecure=True)
        )
    )

    handler = LoggingHandler(level=logging.INFO, logger_provider=logger_provider)
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(handler)


def get_tracer(name: str):
    """Get tracer for manual spans in gRPC methods."""
    return trace.get_tracer(name)


def get_meter(name: str):
    """Get meter for custom metrics in gRPC methods."""
    return metrics.get_meter(name)