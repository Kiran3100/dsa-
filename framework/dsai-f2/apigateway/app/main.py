import asyncio
import json
import os
from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from kafka import KafkaProducer

from app.config.settings import get_settings

# Admin routes
from app.admin_gateway.api.v1.routes import (
    auth,
    customer,
    user_management,
    roles,
    service_enablement,
    data_model,
    tool_integration,
    idp_config,
    fusion_config,
    storage_provider,
    onboarding_checklist,
    customer_onboarding_checklist,
    licenses,
    fileUpload_policies,
    ai_model, 
    ai_model_key
)

# Public routes
from app.public_gateway.api.v1.routes import ingest
from app.public_gateway.api.v1.routes import health as public_health

# Middleware
from app.middleware.admin_guard  import AdminGuardMiddleware
from app.middleware.public_guard import PublicGuardMiddleware
from app.middleware.correlation  import CorrelationMiddleware

# Exceptions
from app.common.exceptions import register_exception_handlers
from app.utils.logger import get_logger

logger = get_logger(__name__)

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
INPUT_TOPIC     = os.getenv("INPUT_TOPIC",  "input.text")
OUTPUT_TOPIC    = os.getenv("OUTPUT_TOPIC", "output.text")
KAFKA_ENABLED    = os.getenv("KAFKA_ENABLED", "true").lower() == "true"
executor        = ThreadPoolExecutor(max_workers=2)


def make_json_serializable(obj):
    from datetime import datetime
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)


@asynccontextmanager
async def lifespan(app: FastAPI):
    producer = None

    if not KAFKA_ENABLED:
        # ── Dev mode: skip Kafka entirely ──
        logger.warning("KAFKA_ENABLED=false — Kafka disabled. Ingest endpoints will not publish events.")
    else:
        logger.info(f"Connecting to Kafka: {KAFKA_BOOTSTRAP}")
        for attempt in range(1, 2):
            try:
                producer = KafkaProducer(
                    bootstrap_servers = KAFKA_BOOTSTRAP,
                    value_serializer  = lambda v: json.dumps(
                        v, default=make_json_serializable
                    ).encode("utf-8"),
                    request_timeout_ms = 10000,
                    max_block_ms       = 10000,
                )
                logger.info("Kafka connected successfully")
                break
            except Exception as e:
                logger.warning(f"Kafka attempt {attempt}/3 failed: {e}")
                if attempt < 2:
                    await asyncio.sleep(5)
                else:
                    logger.error(
                        "Kafka unavailable after all retries. "
                        "Set KAFKA_ENABLED=false in .env to skip Kafka in dev mode."
                    )

    app.state.producer    = producer
    app.state.executor    = executor
    app.state.kafka_boot  = KAFKA_BOOTSTRAP
    app.state.input_topic = INPUT_TOPIC
    app.state.output_topic = OUTPUT_TOPIC
    app.state.kafka_enabled = KAFKA_ENABLED

    yield

    logger.info("Shutting down...")
    if producer:
        producer.close()
        logger.info("Kafka producer closed")


app = FastAPI(title="DSAI Gateway", version="1.0.0", lifespan=lifespan)


# ──────────────────────────────────────────────
# CORS Configuration
# Reads allowed origins from settings/env.
# In development: allows all origins ("*")
# In production:  restrict to specific frontend domains
# ──────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins= get_settings().ALLOWED_ORIGINS,   # e.g. ["http://localhost:3000", "https://yourdomain.com"]
    allow_credentials=True,                    # allows cookies / auth headers
    allow_methods=["*"],                       # allows GET, POST, PUT, DELETE, etc.
    allow_headers=["*"],                       # allows Authorization, Content-Type, etc.
)

# ── Middleware (bottom runs first) ──
# app.add_middleware(AdminGuardMiddleware)
app.add_middleware(PublicGuardMiddleware)
app.add_middleware(CorrelationMiddleware)

# ── Admin Gateway ──
app.include_router(auth.router, prefix="/admin/api/v1/auth", tags=["Auth"])
app.include_router(customer.router, prefix="/admin/api/v1/public/customers", tags=["Customer"])
app.include_router(user_management.router, prefix="/admin/api/v1/addUsers", tags=["User Management"])
app.include_router(roles.router, prefix="/admin/api/v1/roles", tags=["Roles"])
app.include_router(service_enablement.router, prefix="/admin/api/v1/services", tags=["Service Enablement"])
app.include_router(data_model.router, prefix="/admin/api/v1/data-models", tags=["Data Models"])
app.include_router(tool_integration.router, prefix="/admin/api/v1/tools-integration", tags=["Tools Integration"])
app.include_router(idp_config.router, prefix="/admin/api/v1/idp-config", tags=["IDP Config"])
app.include_router(fusion_config.router, prefix="/admin/api/v1/fusion-config", tags=["Fusion Config"])
app.include_router(storage_provider.router,prefix="/admin/api/v1/storage-provider-config",tags=["Storage Provider Config"])
app.include_router(onboarding_checklist.router, prefix="/admin/api/v1/onboarding-checklist", tags=["Onboarding Checklist"])
app.include_router(customer_onboarding_checklist.router, prefix="/admin/api/v1/customer-onboarding-checklist", tags=["Customer Onboarding Checklist"])
app.include_router(licenses.router, prefix="/admin/api/v1/licenses", tags=["Licenses"])
app.include_router(fileUpload_policies.router, prefix="/admin/api/v1/fileUpload_policies", tags=["File Upload policies"])
app.include_router(ai_model.router, prefix="/api/v1/ai-models", tags=["AI Models"])
app.include_router(ai_model_key.router, prefix="/api/v1/ai-model-keys", tags=["AI Model Keys"])

# ── Public Gateway ──
app.include_router(public_health.router, prefix="/public/api/v1/health",  tags=["Public - Health"])
app.include_router(ingest.router,        prefix="/public/api/v1/ingest",  tags=["Public - Ingest"])

register_exception_handlers(app)
