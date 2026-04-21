import pandas as pd
import numpy as np
from ml.inference import load_model, predict_demand, get_model_metrics
from engine.rule_engine import generate_rule_output


# ----------------------------------------
# Core AI Price Optimization Logic
# ----------------------------------------
def compute_ai_price(row, model,tolerance=0.05):

    # ----------------------------------
    # ALERT OVERRIDE
    # ----------------------------------
    if row.get("alert_flag", False):
        return row.get("new_price", row["current_price"]), "RULE_OVERRIDE_ALERT"

    current_price = row["current_price"]
    competitor_price = row.get("competitor_price")
    inventory_level = row.get("total_inventory", 0)
    price_diff_pct = row.get("price_diff_pct", 0)
    demand_qty = row.get("demand_qty", 1)

    if pd.isna(competitor_price):
        competitor_price = current_price

    best_price = current_price
    best_revenue = current_price * demand_qty
    reason = "NO_IMPROVEMENT"

    # ----------------------------------
    # Optimize Revenue
    # ----------------------------------
    for p in np.linspace(current_price * 0.7,
                         current_price * 1.3,
                         15):

        # Cannot exceed competitor
        if competitor_price and p > competitor_price:
            continue

        demand_pred = predict_demand(
            model,
            p,
            competitor_price,
            inventory_level,
            price_diff_pct
        )

        demand_pred = max(demand_pred, 0)
        revenue = p * demand_pred

        if revenue > best_revenue:
            best_revenue = revenue
            best_price = p
            reason = "AI_REVENUE_OPTIMIZED"

    # --------------------------------------
    # 5% Revenue Loss Tolerance
    # --------------------------------------
    current_revenue = current_price * demand_qty

    if current_revenue > 0:
        revenue_change_pct = (
            (best_revenue - current_revenue) / current_revenue
        )

        if revenue_change_pct < -tolerance:
            return current_price, "REJECTED_LOW_REVENUE"

    return round(best_price, 2), reason


# ----------------------------------------
# Public API of AI Engine
# ----------------------------------------
def generate_ai_output(master, model_name="linear", version="v1.0",tolerance=0.05):

 # First apply rule engine to generate new_price + alert_flag
    #master = generate_rule_output(master)

    model = load_model(model_name, version)

    results = master.apply(
        lambda x: compute_ai_price(x, model,tolerance),
    axis=1
    )   

    master[["ai_optimal_price", "pricing_reason"]] = pd.DataFrame(
        results.tolist(),
        index=master.index
    )

    # --------------------------------------
    # AI Get r2 and mape from MLflow for transparency
    # --------------------------------------
    metrics = get_model_metrics(model_name)

    #master["elasticity_r2"] = metrics["r2"]
    #master["elasticity_mape"] = metrics["mae"]

    # --------------------------------------
    # AI Strategy Flag
    # --------------------------------------
    if "alert_flag" in master.columns:
        alert_flag = master["alert_flag"]
    else:
        alert_flag = False  # default for AI mode
    master["ai_strategy"] = np.where(
        alert_flag,
        "RULE_OVERRIDE",
        "AI_OPTIMIZED"
    )

    # --------------------------------------
    # Price Change %
    # --------------------------------------
    master["price_change_pct"] = (
        (master["ai_optimal_price"] - master["current_price"])
        / master["current_price"]
    ) * 100

    master["price_change_pct"] = master["price_change_pct"].round(2)
    return master,metrics