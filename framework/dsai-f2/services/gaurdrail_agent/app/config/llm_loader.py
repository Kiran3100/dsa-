# app/config/llm_loader.py
import os, json

# load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # minimal fallback
    def load_dotenv():
        current = os.path.dirname(os.path.abspath(__file__))
        while True:
            env_path = os.path.join(current, ".env")
            if os.path.exists(env_path):
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#"):
                            continue
                        if "=" in line:
                            k, v = line.split("=", 1)
                            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
                return
            parent = os.path.dirname(current)
            if parent == current:
                return
            current = parent
    load_dotenv()

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "llm_config.json")
if not os.path.exists(CONFIG_PATH):
    raise FileNotFoundError(f"Missing {CONFIG_PATH}")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    _DATA = json.load(f)

PROVIDER = _DATA.get("provider", "huggingface")
MODEL_NAME = _DATA.get("model_name")
PROVIDER_SETTINGS = _DATA.get("provider_settings", {})

# resolve api key from env variable names in provider_settings
def get_provider_api_key(provider_key: str):
    provider_cfg = PROVIDER_SETTINGS.get(provider_key, {})
    env_name = provider_cfg.get("api_key_env")
    if env_name:
        return os.getenv(env_name)
    return None
