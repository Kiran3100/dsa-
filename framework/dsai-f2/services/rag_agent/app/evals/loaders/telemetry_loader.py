import json
from pathlib import Path


class TelemetryLoader:

    def __init__(self, base_path="telemetry"):
        self.base_path = Path(base_path)

    def load(self, name: str):
        path = self.base_path / f"{name}.jsonl"
        if not path.exists():
            return []

        with open(path, "r") as f:
            return [json.loads(line) for line in f if line.strip()]
