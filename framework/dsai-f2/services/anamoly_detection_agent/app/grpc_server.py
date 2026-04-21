"""
Anomaly Detection gRPC Service

This module implements a gRPC-based Anomaly Detection service that evaluates
incoming feature data and determines whether anomalies are present using a
custom inference model.

Overview:
- Exposes a gRPC endpoint (DetectAnomaly) for anomaly detection
- Accepts structured feature data via protobuf (Struct metadata)
- Processes features using a configured anomaly detection model
- Returns anomaly status, score, and additional diagnostic details
- Integrates observability via OpenTelemetry (metrics + tracing)

Key Components:
- gRPC Server: Handles incoming anomaly detection requests
- AnomalyService: Core service implementing detection logic
- run_anomaly_model: Model inference function for anomaly detection
- Struct (protobuf): Flexible schema for feature input and response details
- ThreadPoolExecutor: Enables concurrent request handling
- OpenTelemetry: Captures request duration and request count metrics

Request Expectations:
- metadata["anomaly_features"]: List of feature objects containing:
    - feature_name: Name of the metric
    - current_value: Numeric value for evaluation
"""


import grpc
import logging
from concurrent.futures import ThreadPoolExecutor
from google.protobuf.struct_pb2 import Struct
import time

from types import SimpleNamespace

from app.proto import anomaly_pb2
from app.proto import anomaly_pb2_grpc
from app.agents.inference import run_anomaly_model
from app.config.config import ANOMALY_MODEL_CONFIG
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from otel import setup_otel, get_tracer,get_meter
from app.config.config import ANOMALY_CLIENT_PORT
setup_otel("anamoly-agent")
logger = logging.getLogger(__name__)

tracer = get_tracer(__name__)
meter  = get_meter(__name__)
# ✅ Define histogram once at module level — records response time distribution
request_duration = meter.create_histogram(
    name="grpc.server.duration",
    description="gRPC request duration in milliseconds",
    unit="ms"
)

# ✅ Optional — count total requests
request_counter = meter.create_counter(
    name="grpc.server.requests.total",
    description="Total number of gRPC requests received"
)

# ✅ Define histogram once at module level — records response time distribution
request_duration = meter.create_histogram(
    name="grpc.server.duration",
    description="gRPC request duration in milliseconds",
    unit="ms"
)

# ✅ Optional — count total requests
request_counter = meter.create_counter(
    name="grpc.server.requests.total",
    description="Total number of gRPC requests received"
)

class AnomalyService(anomaly_pb2_grpc.AnomalyServiceServicer):
    

    def DetectAnomaly(self, request, context):
        start = time.time()
        logger.info(f"[➡️ Anomaly] Request ID: {request.correlation_id}")

        try:
            # ✅ Same pattern as vision — bracket access on protobuf Struct
            try:
                raw_features = list(request.metadata["anomaly_features"])
            except (KeyError, TypeError):
                raw_features = []

            if not raw_features:
                logger.warning("⚠️ No anomaly_features found in metadata")
                context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
                context.set_details("No anomaly_features found in metadata")
                return anomaly_pb2.AnomalyResponse(
                    correlation_id=request.correlation_id,
                    is_anomaly=False,
                    anomaly_score=0.0
                )

            # ✅ f is a protobuf Struct item — use bracket access
            features = [
               SimpleNamespace(
        feature_name=f["feature_name"],
        current_value=float(f["current_value"])
    )
    for f in raw_features
            ]

            threshold = ANOMALY_MODEL_CONFIG.anomaly_threshold
            logger.info(f"🔍 Running anomaly | features: {len(features)} | threshold: {threshold}")

            detection_result = run_anomaly_model(features, threshold)

            # ✅ Build details Struct
            details_struct = Struct()
            if isinstance(detection_result.get("details"), dict):
                details_struct.update(detection_result["details"])

            response = anomaly_pb2.AnomalyResponse(
                correlation_id=request.correlation_id,
                is_anomaly=detection_result["is_anomaly"],
                primary_metric=str(detection_result.get("primary_metric", "")),
                anomaly_score=float(detection_result["anomaly_score"]),
                details=details_struct
            )
            logger.info(request_duration.record((time.time() - start) * 1000,
             {"method": "Anomaly", "status": "success"}))
            logger.info(f"[✅ Anomaly] is_anomaly={response.is_anomaly} | score={response.anomaly_score:.4f}")
            return response

        except Exception as e:
            logger.error(f"❌ Anomaly detection failed: {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            return anomaly_pb2.AnomalyResponse(
                correlation_id=request.correlation_id,
                is_anomaly=False,
                anomaly_score=0.0
            )


def serve():
    server = grpc.server(ThreadPoolExecutor(max_workers=10))
    anomaly_pb2_grpc.add_AnomalyServiceServicer_to_server(AnomalyService(), server)
    server.add_insecure_port(ANOMALY_CLIENT_PORT)
    logger.info("🚀 Anomaly gRPC Server starting on port 50056")
    server.start()
    logger.info("✅ Anomaly gRPC Server running on port 50056")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()