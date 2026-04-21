import os
import yaml


def load_yaml(path: str) -> dict:
    with open(path, "r") as f:
        content = f.read()

    # Simple env var substitution: ${VAR}
    for key, value in os.environ.items():
        content = content.replace(f"${{{key}}}", value)

    return yaml.safe_load(content)
