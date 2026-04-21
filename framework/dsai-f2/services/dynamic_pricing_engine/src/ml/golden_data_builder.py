import pandas as pd
import os
import numpy as np
from config.config import DATA_PATH

def build_golden_dataset(master_df, orders_df):
    #Check if golden dataset already exists
    golden_data_path = DATA_PATH + "data/golden_training_data.csv"
    try:
        if os.path.exists(golden_data_path):
            print("Golden dataset already exists — skipping generation")
            return pd.read_csv(golden_data_path)
    except FileNotFoundError:
        print("Golden dataset not found. Building new golden dataset.")
    
    print(" Building Golden Dataset...")
    orders_df.columns = orders_df.columns.str.lower()

    demand = (
        orders_df.groupby("sku_id")["quantity"]
        .sum()
        .reset_index()
    )
    demand.columns = ["sku_id", "demand_qty"]

    df = master_df.merge(demand, on="sku_id", how="left")
    df["demand_qty"] = df["demand_qty"].fillna(0)

    golden_rows = []

    # create synthetic price variation per SKU
    for _, row in df.iterrows():

        base_price = row["current_price"]
        base_demand = row["demand_qty"]

        if base_demand <= 0:
            continue

        for price in np.linspace(base_price*0.7, base_price*1.3, 8):

            elasticity_factor = base_price / price
            simulated_demand = base_demand * elasticity_factor

            golden_rows.append({
                "sku_id": row["sku_id"],
                "price": round(price,2),
                "competitor_price": row.get("competitor_price", 0),
                "inventory_level": row.get("total_inventory", 0),
                "price_diff_pct": row.get("price_diff_pct", 0),
                "demand_qty": round(simulated_demand,2)
            })

    golden_df = pd.DataFrame(golden_rows)

    golden_df.to_csv(DATA_PATH+"data/golden_training_data.csv", index=False)

    print("Golden dataset created")
    print("Rows:", len(golden_df))

    return golden_df