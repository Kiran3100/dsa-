import json


class JsonlTelemetryStore:

    def save(self, event_type: str, data):
        path = f"telemetry/{event_type}.jsonl"
        with open(path, "a") as f:
            f.write(json.dumps(data.__dict__, default=str) + "\n")
