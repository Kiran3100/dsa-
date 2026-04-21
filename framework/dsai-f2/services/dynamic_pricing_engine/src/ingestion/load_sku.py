import pandas as pd
import os
from ingestion.sys_path_resolver import project_root
from config.config import DATA_PATH

def load_sku():
    file_path = os.path.join(project_root, DATA_PATH, "sku.csv")
    df = pd.read_csv(file_path)
    
    # standardize
    df.columns = df.columns.str.strip().str.lower()

    required = ["sku_id", "display_name"]
    for c in required:
        if c not in df.columns:
            raise Exception(f"{c} missing in sku.csv")

    return df[required]