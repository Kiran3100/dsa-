import json
import os
from ingestion.sys_path_resolver import project_root
from config.config import DATA_PATH

def load_competitor():
    filepath = os.path.join(project_root, DATA_PATH, "competitor_pricing.json")
    with open(filepath) as f:
        comp_data = json.load(f)
    return comp_data