import pandas as pd
from engine.rule_engine import generate_rule_output
from engine.ai_engine import generate_ai_output


# ---------------------------------------------------
# Core Hybrid Decision Logic
# ---------------------------------------------------
def hybrid_decision(row,metrics):

    current_price = row["current_price"]
    rule_price = row.get("new_price")
    ai_price = row.get("ai_optimal_price")

    alert_flag = row.get("alert_flag", False)
    #r2 = row.get("elasticity_r2")
    #mape = row.get("elasticity_mape")
    r2 = metrics.get("r2")
    mape = metrics.get("mae")

    #print(f"Hybrid decision for product r2={r2}, mape={mape}")

    # -----------------------------------------------
    # 1. Governance override
    # -----------------------------------------------
    if alert_flag:
        return current_price, "Manual review (alert triggered)"

    # -----------------------------------------------
    # 2. If AI metrics exist & strong → use AI
    # -----------------------------------------------
    if r2 is not None and mape is not None:
        if r2 >= 0.75 and mape <= 0.35:
            return ai_price, "AI optimized pricing"

    # -----------------------------------------------
    # 3. Fallback to rule-based pricing
    # -----------------------------------------------
    return round(rule_price,2), "Rule-based pricing"


# ---------------------------------------------------
# Public API of Hybrid Engine
# ---------------------------------------------------
def generate_hybrid_output(master_df,model_name="linear", version="v1.0",tolerance=0.05):

    # Step 1 → Apply rule engine
    master = generate_rule_output(master_df)

    # Step 2 → Apply AI engine
    master,metrics = generate_ai_output(master, model_name, version,tolerance)

    # Step 3 → Hybrid decision
    master[["final_price", "pricing_strategy"]] = master.apply(
        lambda x: pd.Series(hybrid_decision(x,metrics)),
        axis=1
    )

    return master