import json
import os
from ingestion.sys_path_resolver import project_root
from config.config import DATA_PATH

def load_ga4():
    print("Loading GA4 Data...",project_root)
    filepath = os.path.join(project_root, DATA_PATH, "ga4_events.json")
    with open(filepath) as f:
        data = json.load(f)

    return data