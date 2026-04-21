import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import os
import sys
from pathlib import Path

from pyflink.common import Configuration
import json, asyncio
from aiohttp import ClientSession
from framework.dsai_f2.orchestration.router.orchestration_router import OrchestrationRouter
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.datastream.connectors.kafka import KafkaSource, KafkaOffsetsInitializer
from pyflink.datastream.connectors.kafka import KafkaSink, KafkaRecordSerializationSchema
from pyflink.common.serialization import SimpleStringSchema
from pyflink.common.watermark_strategy import WatermarkStrategy
from pyflink.common.typeinfo import Types
from model.flink_event import FlinkEvent
import yaml
import os   
import logging
logging.basicConfig(level=logging.DEBUG)

import os
os.environ['FLINK_HOME'] = 'D:\\flink-2.1.0' 

KAFKA_BOOTSTRAP = "localhost:9092"
INPUT_TOPIC = "input.text"
OUTPUT_TOPIC = "output.text"



with open("config/api_config.yaml", "r") as f:

    AGENT_ENDPOINTS = yaml.safe_load(f)["agents"]
    print("Loaded agent endpoints:", AGENT_ENDPOINTS)

# ----------------------------------------------------------
# GENERIC AGENT CALLER (WITH STRONG DEBUG LOGGING)
# ----------------------------------------------------------
async def call_agent(session, url, payload, name):
    print(f"\n=== CALL AGENT START: {name} ===")
    print(f"[DEBUG] Agent URL: {url}")
    print(f"[DEBUG] Payload keys: {list(payload.keys())}")

    try:
        async with session.post(url, json=payload, timeout=20) as resp:
            print(f"[DEBUG] {name}: HTTP status = {resp.status}")

            resp.raise_for_status()

            try:
                data = await resp.json()
                print(f"[DEBUG] {name}: Response JSON keys = {list(data.keys())}")
            except Exception as json_err:
                print(f"[ERROR] {name}: Failed parsing JSON: {json_err}")
                text_body = await resp.text()
                print(f"[ERROR] Raw response body: {text_body}")
                return (name, {"error": "Invalid JSON", "raw": text_body})

            print(f"=== CALL AGENT END: {name} ===\n")
            return (name, data)

    except Exception as e:
        print(f"[ERROR] Exception inside call_agent({name}): {e}")
        return (name, {"error": str(e)})



# ----------------------------------------------------------
# MAIN ASYNC PROCESSOR (WITH DEEP DEBUG)
# ----------------------------------------------------------
async def process_message_async(raw_msg: str) -> str:
    print("\n\n================= PROCESS MESSAGE START =================")
    print("Incoming raw message:", raw_msg)

    try:
        msg = json.loads(raw_msg)
        print("[DEBUG] Incoming JSON parsed successfully")

        correlation_id = msg.get("correlation_id")
        user_id = msg.get("metadata", {}).get("user_info", {}).get("identity", {}).get("user_id")
        raw_query = msg.get("raw_query", "")

        print(f"[DEBUG] correlation_id = {correlation_id}")
        print(f"[DEBUG] user_id        = {user_id}")
        print(f"[DEBUG] raw_query      = {raw_query}")

        # ------------------------------------------------------
        # 1️⃣ CREATE PAYLOAD
        # ------------------------------------------------------
        print("\n--- Building FlinkEvent payload ---")
        try:
            payload = FlinkEvent(
                correlation_id=correlation_id,
                user_id=user_id,
                raw_query=raw_query,
                user_roles=msg.get("metadata", {}).get("rbac", {}).get("roles", []),
                metadata={"additionalProp1": {}}
            )
        except Exception as e:
            print("[ERROR] Failed to create FlinkEvent:", e)
            raise e

        print("[DEBUG] Payload created:", payload.model_dump())


        # ------------------------------------------------------
        # 2️⃣ PARALLEL AGENT EXECUTION
        # ------------------------------------------------------
        print("\n================= STARTING AGENT CALLS =================")
        async with ClientSession() as session:

            tasks = [
                call_agent(session, AGENT_ENDPOINTS["topic_model"], payload.model_dump(), "topic_model"),
                # call_agent(session, AGENT_ENDPOINTS["sentiment"],   payload.model_dump(), "sentiment"),
                call_agent(session, AGENT_ENDPOINTS["ner"],         payload.model_dump(), "ner")
            ]

            results = await asyncio.gather(*tasks, return_exceptions=True)

        print("\n=== RAW AGENT RESULTS ===")
        print(results)

        # Safety: unwrap exceptions inside gather
        merged = {}
        for result in results:
            if isinstance(result, Exception):
                print("[ERROR] Exception inside gather():", result)
                continue

            name, data = result
            print(f"[DEBUG] Merging agent '{name}': keys = {list(data.keys())}")
            merged[name] = data

        print("\n=== MERGED AGENT RESULTS ===")
        print(merged)

        if "agents" not in payload.metadata:
            payload.metadata["agents"] = {}

        # ------------------------------------------------------
        # 3️⃣ PACKAGE METADATA FOR ROUTER
        # ------------------------------------------------------
        print("\n--- Attaching metadata to payload ---")
        payload.metadata["agents"].update({
             "topic_model": merged.get("topic_model", {}),
            "sentiment": merged.get("sentiment", {}),
            "ner": merged.get("ner", {})
        })
        print("[DEBUG] Updated payload.metadata:", payload.metadata)

        # 4️⃣ Strip unsafe fields BEFORE sending to router
        router_payload = payload.model_dump()

        # Remove fields router does NOT need
        router_payload.pop("user_id", None)
        router_payload.pop("user_roles", None)

        print("============= CLEAN PAYLOAD SENT TO ROUTER =============")
        print(router_payload)
        # ------------------------------------------------------
        # 4️⃣ CALL ORCHESTRATION ROUTER
        # ------------------------------------------------------
        print("\n================= CALLING ROUTER =================")
        router = OrchestrationRouter()

        try:
            orchestration_response = await router.process_message_async_orchestration(router_payload)
            print("[DEBUG] Router response received")
        except Exception as router_err:
            print("[ERROR] Exception from router:", router_err)
            return json.dumps({"error": "Router failed", "details": str(router_err)})

        print("================= PROCESS MESSAGE END =================\n\n")
        return json.dumps(orchestration_response)

    except Exception as e:
        print("[FATAL ERROR] process_message_async crashed:", e)
        return json.dumps({"error": str(e)})

# ----------------------------------------------------------
# SYNC WRAPPER FOR FLINK
# ----------------------------------------------------------
def route_message(raw_msg: str) -> str:
    return asyncio.run(process_message_async(raw_msg))


# ----------------------------------------------------------
# FLINK JOB
# ----------------------------------------------------------
def run_flink_job():
    config  = Configuration()
    # config.set_string("rest.port", "8081")
    # os.environ['PYFLINK_PYTHON'] = r"D:\dsai-fusion\pipelines\flink_router_job\.venv\Scripts\python.exe"
    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(1)

    print("Starting Flink job...")

    source = (
        KafkaSource.builder()
        .set_bootstrap_servers(KAFKA_BOOTSTRAP)
        .set_topics(INPUT_TOPIC)
        .set_group_id("flink-async-router")
        .set_value_only_deserializer(SimpleStringSchema())
        .set_starting_offsets(KafkaOffsetsInitializer.latest())
        .build()
    )

    sink = (
        KafkaSink.builder()
        .set_bootstrap_servers(KAFKA_BOOTSTRAP)
        .set_record_serializer(
            KafkaRecordSerializationSchema.builder()
            .set_topic(OUTPUT_TOPIC)
            .set_value_serialization_schema(SimpleStringSchema())
            .build()
        )
        .build()
    )

    ds = env.from_source(source, WatermarkStrategy.no_watermarks(), "Kafka Source")
    routed = ds.map(route_message, output_type=Types.STRING())
    routed.sink_to(sink)

    env.execute("Async Multi-Agent Flink Job")


if __name__ == "__main__":
    run_flink_job()
 