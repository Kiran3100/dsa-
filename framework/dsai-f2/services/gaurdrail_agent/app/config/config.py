# app/config.py
import os
import logging
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

logger.info("Loading configuration...")
load_dotenv()

# ===========================
# API Keys Configuration
# ===========================
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") 
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

logger.info(f"API Keys loaded - OpenAI: {'✓' if OPENAI_API_KEY else '✗'}, "
           f"Gemini: {'✓' if GEMINI_API_KEY else '✗'}, "
           f"Anthropic: {'✓' if ANTHROPIC_API_KEY else '✗'}")

# ===========================
# LLM Provider Configuration
# ===========================
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini")

LLM_MODELS = {
    "openai": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    "gemini": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    "anthropic": os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
}

logger.info(f"LLM Provider: {LLM_PROVIDER}, Model: {LLM_MODELS.get(LLM_PROVIDER)}")

# ===========================
# Guardrails Configuration
# ===========================
_enabled = os.getenv("ENABLED_GUARDRAILS", "profanity_filter,presidio,content_moderator")
ENABLED_GUARDRAILS = [g.strip() for g in _enabled.split(",") if g.strip()]

_order = os.getenv("GUARDRAIL_ORDER", "profanity_filter,presidio,content_moderator")
GUARDRAIL_ORDER = [g.strip() for g in _order.split(",") if g.strip()]

logger.info(f"Enabled Guardrails: {ENABLED_GUARDRAILS}")
logger.info(f"Guardrail Order: {GUARDRAIL_ORDER}")

# ===========================
# Safety Settings
# ===========================
GEMINI_BLOCK_THRESHOLD = int(os.getenv("GEMINI_BLOCK_THRESHOLD", "3"))

_entities = os.getenv("PRESIDIO_ENTITIES", "PHONE_NUMBER,EMAIL_ADDRESS,CREDIT_CARD,PERSON")
PRESIDIO_ENTITIES = [e.strip() for e in _entities.split(",") if e.strip()]

logger.info(f"Gemini Block Threshold: {GEMINI_BLOCK_THRESHOLD}")
logger.info(f"Presidio Entities: {PRESIDIO_ENTITIES}")

# ===========================
# Helper Functions
# ===========================
def get_llm_config():
    """Get current LLM configuration"""
    config = {
        "provider": LLM_PROVIDER,
        "model": LLM_MODELS.get(LLM_PROVIDER),
        "api_key": {
            "openai": OPENAI_API_KEY,
            "gemini": GEMINI_API_KEY,
            "anthropic": ANTHROPIC_API_KEY
        }.get(LLM_PROVIDER)
    }
    logger.debug(f"LLM Config requested: provider={config['provider']}, model={config['model']}")
    return config

def is_guardrail_enabled(guardrail_name: str) -> bool:
    """Check if a specific guardrail is enabled"""
    enabled = guardrail_name in ENABLED_GUARDRAILS
    logger.debug(f"Guardrail '{guardrail_name}' enabled: {enabled}")
    return enabled

logger.info("Configuration loaded successfully ✓")

GUARDRAIL_CLIENT_PORT="0.0.0.0:50055"