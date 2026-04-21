import pandas as pd
import os
from ingestion.sys_path_resolver import project_root
from config.config import DATA_PATH

def load_inventory():
    filepath = os.path.join(project_root, DATA_PATH, "inventory.xlsx")
    df = pd.read_excel(filepath)
    df.columns = df.columns.str.strip().str.lower()

    # detect stock column
    if "stock_level" in df.columns:
        stock_col = "stock_level"
    elif "quantity" in df.columns:
        stock_col = "quantity"
    else:
        raise Exception("Stock column missing in inventory")

    df = df.rename(columns={
        "catalog_ref_id": "sku_id",
        stock_col: "stock"
    })

    return df[["sku_id", "stock"]]