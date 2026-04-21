import sys
import os
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if project_root not in sys.path:
    sys.path.append(project_root)
import pandas as pd
from config.config import DATA_PATH

def compare_ai_vs_rule(master_df, orders_df):

    print("Comparing AI vs Rule Revenue...")

    orders_df.columns = orders_df.columns.str.lower()

    # aggregate demand
    sim = master_df.copy()

    if "demand_qty" not in sim.columns:
        raise ValueError("demand_qty missing. Demand must be created in feature layer.")

    # ==============================
    # Revenue Calculations
    # ==============================
    sim["rule_revenue"] = sim["new_price"] * sim["demand_qty"]
    sim["ai_revenue"] = sim["ai_optimal_price"] * sim["demand_qty"]

    sim["revenue_lift"] = sim["ai_revenue"] - sim["rule_revenue"]

    sim["revenue_lift_pct"] = sim.apply(
        lambda x: 0 if x["rule_revenue"] == 0
        else (x["revenue_lift"] / x["rule_revenue"]) * 100,
        axis=1
    ).round(2)

    # ==============================
    # Summary
    # ==============================
    total_rule = sim["rule_revenue"].sum()
    total_ai = sim["ai_revenue"].sum()
    total_lift = total_ai - total_rule

    print("\n====== AI vs RULE REVENUE SUMMARY ======")
    print(f"Rule Revenue : {round(total_rule,2)}")
    print(f"AI Revenue   : {round(total_ai,2)}")
    print(f"Revenue Lift : {round(total_lift,2)}")

    if total_rule > 0:
        pct = (total_lift / total_rule) * 100
        print(f"Lift %       : {round(pct,2)}%")

    print("========================================\n")
    # optional: save
    file_path = os.path.join(project_root, DATA_PATH, "ai_vs_rule_revenue_comparison.csv")
    sim.to_csv(file_path, index=False)

    summary = {
        "rule_revenue": round(float(total_rule),2),
        "ai_revenue": round(float(total_ai),2),
        "revenue_lift": round(float(total_lift),2),
        "lift_pct": round(float((total_lift / total_rule) * 100),2) if total_rule != 0 else 0
    }

    return {
        "data": sim,
        "summary": summary
    }

def compare_current_vs_ai(master_df):

    if "demand_qty" not in master_df.columns:
        raise ValueError("demand_qty missing for revenue comparison")

    sim = master_df.copy()

    sim["current_revenue"] = sim["current_price"] * sim["demand_qty"]
    sim["ai_revenue"] = sim["ai_optimal_price"] * sim["demand_qty"]

    total_current = sim["current_revenue"].sum()
    total_ai = sim["ai_revenue"].sum()
    total_diff = total_ai - total_current

    summary = {
        "current_revenue": round(float(total_current),2),
        "ai_revenue": round(float(total_ai),2),
        "revenue_change": round(float(total_diff),2),
        "revenue_change_pct": round(float((total_diff / total_current) * 100),2) if total_current != 0 else 0
    }

    return summary