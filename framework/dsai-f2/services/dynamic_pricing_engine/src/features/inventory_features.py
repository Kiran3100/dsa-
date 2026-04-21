import pandas as pd
from config.config import DATA_PATH

def build_inventory_features(inv):

    #inv = pd.read_excel(DATA_PATH + "inventory.xlsx")
    inv.columns = inv.columns.str.lower()

    stock_col = "stock_level" if "stock_level" in inv.columns else "stock"

    inv_agg = (
        inv.groupby("sku_id")[stock_col]
        .sum()
        .reset_index()
    )

    inv_agg.columns = ["sku_id","total_inventory"]

    def bucket(q):
        if q > 1000: return "VERY_HIGH"
        if q > 400: return "HIGH"
        if q > 100: return "MED"
        return "LOW"

    inv_agg["inventory_bucket"] = inv_agg["total_inventory"].apply(bucket)

    #return inv_agg[["sku_id","inventory_bucket"]]
    return inv_agg