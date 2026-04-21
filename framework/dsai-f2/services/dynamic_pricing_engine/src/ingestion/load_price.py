import pandas as pd
import os
from ingestion.sys_path_resolver import project_root
from config.config import DATA_PATH

def load_price():
    file_path = os.path.join(project_root, DATA_PATH, "price.csv")
    df = pd.read_csv(file_path)
    df.columns = df.columns.str.strip().str.lower()

    # detect price column
    if "list_price" not in df.columns:
        for alt in ["price", "selling_price", "mrp"]:
            if alt in df.columns:
                df = df.rename(columns={alt: "list_price"})
                break

    if "list_price" not in df.columns:
        raise Exception("No price column found in price.csv")

    return df[["sku_id", "list_price"]]