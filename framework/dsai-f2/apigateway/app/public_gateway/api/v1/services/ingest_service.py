"""
Public ingest service — SQLAlchemy ORM.
Identity already validated by Depends(validate_public_request).
"""
import uuid
import json
import asyncio
from typing import Optional, List

from fastapi import UploadFile, HTTPException, Request
from sqlalchemy.orm import Session

from app.public_gateway.api.v1.services.file_service import store_file
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def process_ingest(
    request:  Request,
    payload:  dict,
    identity: dict,
    db:       Session,
    files:    Optional[List[UploadFile]] = None,
) -> dict:
    producer      = request.app.state.producer
    executor      = request.app.state.executor
    input_topic   = request.app.state.input_topic
    output_topic  = request.app.state.output_topic
    kafka_boot    = request.app.state.kafka_boot
    kafka_enabled = request.app.state.kafka_enabled

    # ── 1. Set correlation ID first — generate if blank/missing ──
    correlation_id            = payload.get("correlation_id") or str(uuid.uuid4())
    payload["correlation_id"] = correlation_id
    logger.info(f"correlation_id: {correlation_id}")

    # ── 2. Handle file uploads ──
    file_metadata_list = payload.get("files", [])
    uploaded = []

    if files:
        if not file_metadata_list:
            raise HTTPException(
                status_code=400,
                detail="File metadata is required in payload when files are uploaded",
            )

        metadata_map = {meta["file_name"]: meta for meta in file_metadata_list}

        if len(metadata_map) != len(file_metadata_list):
            raise HTTPException(
                status_code=400,
                detail="Duplicate file_name entries in file metadata",
            )

        for f in files:
            metadata = metadata_map.get(f.filename)
            if not metadata:
                raise HTTPException(
                    status_code=400,
                    detail=f"No metadata found for file: {f.filename}",
                )
            uploaded.append(
                store_file(
                    db           = db,
                    customer_id  = identity["customer_id"],
                    user_id      = identity["user_id"],
                    upload_file  = f,
                    access_level = metadata.get("access_level", "PRIVATE"),
                )
            )
        payload["files"] = uploaded
    else:
        payload["files"] = []

    logger.info(f"Payload after file processing: {payload}")

    # ── 3. Kafka disabled (dev mode) ──
    if not kafka_enabled or producer is None:
        logger.warning(f"Kafka disabled — returning mock response for correlation_id={correlation_id}")
        return {
            "correlation_id": correlation_id,
            "status":         "KAFKA_DISABLED",
            "message":        "Kafka is disabled. Set KAFKA_ENABLED=true and connect a broker to publish events.",
            "files":          uploaded,
        }

    # ── 4. Publish to Kafka ──
    logger.info(f"Publishing: topic={input_topic}, correlation_id={correlation_id}")
    try:
        producer.send(input_topic, value=payload)
        producer.flush()
    except Exception as e:
        logger.error(f"Kafka publish failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to publish event: {e}")

    # ── 5. Wait for Flink response ──
    response = await _wait_for_response(
        correlation_id = correlation_id,
        output_topic   = output_topic,
        kafka_boot     = kafka_boot,
        executor       = executor,
    )

    return response if response else {
        "error":          "No response from Flink",
        "correlation_id": correlation_id,
    }


async def _wait_for_response(
    correlation_id: str,
    output_topic:   str,
    kafka_boot:     str,
    executor,
    timeout:        int = 30,
) -> Optional[dict]:
    from kafka import KafkaConsumer
    loop = asyncio.get_event_loop()

    def _consume():
        consumer = KafkaConsumer(
            output_topic,
            bootstrap_servers  = kafka_boot,
            group_id           = f"api-{uuid.uuid4()}",
            auto_offset_reset  = "latest",
            enable_auto_commit = True,
            value_deserializer = lambda m: json.loads(m.decode("utf-8")),
        )
        try:
            waited = 0
            while waited < timeout:
                records = consumer.poll(timeout_ms=1000)
                for tp, msgs in records.items():
                    for msg in msgs:
                        if msg.value.get("correlation_id") == correlation_id:
                            consumer.close()
                            return msg.value
                waited += 1
            consumer.close()
            return None
        except Exception as e:
            consumer.close()
            logger.error(f"Kafka consumer error: {e}")
            return {"error": str(e)}

    return await asyncio.wait_for(
        loop.run_in_executor(executor, _consume),
        timeout=timeout,
    )