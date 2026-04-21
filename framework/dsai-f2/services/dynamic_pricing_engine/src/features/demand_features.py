import pandas as pd
import json
from config.config import DATA_PATH

def build_demand_features(orders, ga4):

   # orders = pd.read_excel(DATA_PATH + "purchased_order.xlsx")
    orders.columns = orders.columns.str.lower()

    sales = (
        orders.groupby("sku_id")["quantity"]
        .sum()
        .reset_index()
    )
    sales.columns = ["sku_id", "total_sales"]

    #with open(DATA_PATH + "ga4_events.json") as f:
    #    ga4 = json.load(f)

    views, carts = [], []

    for e in ga4:
        for item in e["items"]:
            if e["event_name"] == "view_item":
                views.append(item["item_id"])
            if e["event_name"] == "add_to_cart":
                carts.append(item["item_id"])

    views_df = pd.Series(views).value_counts().reset_index()
    views_df.columns = ["sku_id","views"]

    carts_df = pd.Series(carts).value_counts().reset_index()
    carts_df.columns = ["sku_id","add_to_cart"]

    demand = sales.merge(views_df, on="sku_id", how="left") \
                  .merge(carts_df, on="sku_id", how="left") \
                  .fillna(0)

    for c in ["total_sales","views","add_to_cart"]:
        if demand[c].max() > 0:
            demand[c] = demand[c] / demand[c].max()

    demand["score"] = (
        0.5*demand["total_sales"] +
        0.3*demand["add_to_cart"] +
        0.2*demand["views"]
    )

    def bucket(x):
        if x > 0.7: return "HIGH"
        if x > 0.4: return "MED"
        return "LOW"

    demand["demand_bucket"] = demand["score"].apply(bucket)

    return demand[["sku_id","demand_bucket"]]