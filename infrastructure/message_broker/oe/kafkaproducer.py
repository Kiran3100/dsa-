import json
import uuid
import asyncio
from fastapi import FastAPI
from kafka import KafkaProducer, KafkaConsumer
from concurrent.futures import ThreadPoolExecutor
from request_model import RequestModel
from datetime import datetime
import flink_object as flink_object
KAFKA_BOOTSTRAP = "localhost:9092"
INPUT_TOPIC = "input.text"
OUTPUT_TOPIC = "output.text"

app = FastAPI(title="Flink Input Producer API")


def make_json_serializable(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)

producer = KafkaProducer(
    bootstrap_servers=KAFKA_BOOTSTRAP,
    value_serializer=lambda v: json.dumps(v, default=make_json_serializable).encode("utf-8")
)

executor = ThreadPoolExecutor(max_workers=2)


async def wait_for_response(correlation_id: str, timeout: int = 30):
    loop = asyncio.get_event_loop()

    def _consume():
        consumer = KafkaConsumer(
            OUTPUT_TOPIC,
            bootstrap_servers=KAFKA_BOOTSTRAP,
            group_id="flink-router-group",
            auto_offset_reset="latest",
            enable_auto_commit=True,
            value_deserializer=lambda m: json.loads(m.decode("utf-8"))
        )

        try:
            waited = 0
            while waited < timeout:
                records = consumer.poll(timeout_ms=1000)
                for tp, msgs in records.items():
                    for msg in msgs:
                        value = msg.value
                        if value.get("correlation_id") == correlation_id:
                            consumer.close()
                            return value
                waited += 1
            consumer.close()
            return None
        except Exception as e:
            consumer.close()
            return {"error": str(e)}

    return await asyncio.wait_for(loop.run_in_executor(executor, _consume), timeout=timeout)


@app.post("/send")
async def send_to_kafka(event: flink_object.FlinkEvent):

    # Ensure correlation_id
    correlation_id = event.correlation_id or str(uuid.uuid4())
    event.correlation_id = correlation_id

    payload = event.dict()   # NO MORE {"request": {...}}

    print("Sending payload:", payload)
    #calling gaurdrail
    
    producer.send(INPUT_TOPIC, value=payload)
    producer.flush()

    response = await wait_for_response(correlation_id)

    return response if response else {"error": "No response from Flink"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        admin = KafkaAdminClient(bootstrap_servers=KAFKA_BOOTSTRAP)
        topics = admin.list_topics()
        admin.close()
        return {
            "status": "healthy",
            "kafka_connected": True,
            "kafka_bootstrap": KAFKA_BOOTSTRAP,
            "available_topics": len(topics)
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "kafka_connected": False,
            "error": str(e)
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
