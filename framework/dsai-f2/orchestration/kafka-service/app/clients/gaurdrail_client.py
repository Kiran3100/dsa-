import grpc
import logging
from typing import Dict, Any
import sys
import os
from pathlib import Path


from grpc_generated import guardrail_pb2
from grpc_generated import guardrail_pb2_grpc
from config.constants import HOST_DOCKER_INTERNAL,GUARDRAIL_CLIENT_PORT

logger = logging.getLogger(__name__)


class GuardrailClient:
    """
    GuardrailClient is a synchronous gRPC client used to interact with the
    Guardrail service for validating user inputs against safety and policy rules.

    Responsibilities:
    - Establishes a connection to the Guardrail service via gRPC
    - Sends user queries for validation and compliance checks
    - Interprets guardrail responses (allowed/blocked with reasons)
    - Ensures system resilience by failing open if the service is unavailable
    - Logs validation outcomes and errors for monitoring

    Key Features:
    - Lightweight synchronous gRPC client (grpc)
    - Fast validation with short timeout (10s)
    - Fail-open design to prevent pipeline disruption
    - Structured response for downstream decision-making
    - Robust error handling for gRPC and unexpected failures

    Methods:
    - _connect(): Initializes gRPC channel and stub for Guardrail service
    - check(correlation_id, user_id, raw_query): Performs guardrail validation
    - close(): Closes the gRPC channel

    Output Format:
    - allowed: Boolean indicating if the request is permitted
    - reason: Explanation for decision or error (if any)
    - message: Optional user-facing message
    - blocked_by: Source of restriction (if applicable)

    Notes:
    - Designed to be used before downstream processing (e.g., LLM, agents)
    - Uses fail-open strategy: allows requests if guardrail service fails
    - Does not use async since guardrail checks are typically low-latency
    """

    def __init__(self, host: str = HOST_DOCKER_INTERNAL, port: int = GUARDRAIL_CLIENT_PORT):
        self.address = f"{host}:{port}"
        self.channel = None
        self.stub = None
        self._connect()

    def _connect(self):
        try:
            self.channel = grpc.insecure_channel(
                self.address)
            self.stub = guardrail_pb2_grpc.GuardrailServiceStub(self.channel)
            logger.info(f"✅ Connected to Guardrail service at {self.address}")
        except Exception as e:
            logger.error(f"❌ Failed to connect to Guardrail service: {e}")
            raise

    def check(self, correlation_id: str, user_id: str, raw_query: str) -> Dict[str, Any]:
        """
        Run guardrail check.
        Returns dict with allowed, reason, blocked_by, message.
        Fails open (allowed=True) if service is down.
        """
        try:
            request = guardrail_pb2.GuardrailRequest(
                correlation_id=correlation_id,
                user_id=user_id,
                raw_query=raw_query
            )

            response = self.stub.CheckGuardrails(request, timeout=10)

            logger.info(
                f"🛡️ Guardrail | allowed={response.allowed} "
                f"| blocked_by={response.blocked_by or 'none'}"
            )

            return {
                "allowed":    response.allowed,
                "reason":     response.reason     or None,
                "message":    response.message    or None,
                "blocked_by": response.blocked_by or None,
            }

        except grpc.RpcError as e:
            logger.error(f"❌ Guardrail gRPC error: {e.code()} - {e.details()}")
            # ✅ fail open — don't block pipeline if guardrail is down
            return {"allowed": True, "reason": f"guardrail error: {e.details()}"}

        except Exception as e:
            logger.error(f"❌ Guardrail unexpected error: {e}")
            return {"allowed": True, "reason": str(e)}

    def close(self):
        if self.channel:
            self.channel.close()
            logger.info("Guardrail gRPC channel closed")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()