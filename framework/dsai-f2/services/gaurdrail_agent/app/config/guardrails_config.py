# app/config/guardrails_config.py
import os, json
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # minimal fallback similar to previous code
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

CFG_PATH = os.path.join(os.path.dirname(__file__), "guardrails_config.json")
if not os.path.exists(CFG_PATH):
    raise FileNotFoundError(f"{CFG_PATH} missing")
with open(CFG_PATH, "r", encoding="utf-8") as f:
    _DATA = json.load(f)

ENABLED_SERVICES = {k for k, v in _DATA.get("enabled_services", {}).items() if v}
SERVICE_ORDER = _DATA.get("service_order", list(ENABLED_SERVICES))
NEMO_CONFIG = _DATA.get("nemoguardrails", {})
