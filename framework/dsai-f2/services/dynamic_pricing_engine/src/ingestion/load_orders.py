import pandas as pd
import os
from ingestion.sys_path_resolver import project_root
from config.config import DATA_PATH

def load_orders():
    file_path = os.path.join(project_root, DATA_PATH, "purchased_order.xlsx")
    df = pd.read_excel(file_path)
    df.columns = df.columns.str.strip().str.lower()

    # required columns
    if "catalog_ref_id" not in df.columns:
        raise Exception("catalog_ref_id missing in orders")

    qty_col = "quantity" if "quantity" in df.columns else "qty"

    df = df.rename(columns={
        "catalog_ref_id": "sku_id",
        qty_col: "quantity"
    })

    return df[["sku_id", "quantity"]]