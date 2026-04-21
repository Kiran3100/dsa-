import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ingestion.load_raw_data import load_data
from features.demand_features import build_demand_features
from features.inventory_features import build_inventory_features
from features.competitor_features import build_competitor_features
from features.sku_dedup import remove_duplicate_skus

from services.pricing_service import run_pricing


def build_master_dataset():
    # LOAD DATA
    sku_df, price_df, inventory_raw, orders_df, ga4_data, comp_data = load_data()
    print("Data Loaded")

    # FEATURE ENGINEERING
    demand_df = build_demand_features(orders_df, ga4_data)
    inventory_df = build_inventory_features(inventory_raw)
    comp_df = build_competitor_features(price_df, sku_df, comp_data)

    # MASTER DATASET
    master = price_df.merge(demand_df, on="sku_id", how="left")
    master = master.merge(inventory_df, on="sku_id", how="left")
    master = master.merge(comp_df, on="sku_id", how="left")

    master["current_price"] = master["list_price"]
    # remove zero inventory
    master = master[master["total_inventory"] > 0]

    # fill buckets
    master["demand_bucket"] = master["demand_bucket"].fillna("LOW")
    master["inventory_bucket"] = master["inventory_bucket"].fillna("LOW")
    master["competitor_bucket"] = master["competitor_bucket"].fillna("NO_COMPETITOR")

    # Remove duplicate SKUs based on same name and price
    master = remove_duplicate_skus(master, sku_df)
    print("Master Dataset Ready")

    return master, orders_df


def run_dynamic_pricing(mode="rule"):

    master, orders_df = build_master_dataset()
    result = run_pricing(master, orders_df, mode)
    return result


if __name__ == "__main__":
    run_dynamic_pricing("hybrid")