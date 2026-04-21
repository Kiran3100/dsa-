import pandas as pd

def run_revenue_simulator(master_df, orders_df):

    print("Running Revenue Impact Simulator...")
    orders_df.columns = orders_df.columns.str.strip().str.lower()

    sim = master_df.copy()

    if "demand_qty" not in sim.columns:
        raise ValueError("demand_qty missing. Demand must be created in feature layer.")
    
    # ===============================
    # DETERMINE PRICE COLUMN
    # ===============================
    if "final_price" in sim.columns:
        price_col = "final_price"
    elif "ai_optimal_price" in sim.columns:
        price_col = "ai_optimal_price"
    elif "new_price" in sim.columns:
        price_col = "new_price"
    else:
        raise ValueError("No pricing column found for revenue simulation.")

    # ===============================
    # REVENUE CALCULATION
    # ===============================
    sim["current_revenue"] = sim["current_price"] * sim["demand_qty"]
    sim["simulated_revenue"] = sim[price_col] * sim["demand_qty"]

    sim["revenue_change"] = sim["simulated_revenue"] - sim["current_revenue"]

    sim["revenue_change_pct"] = sim.apply(
        lambda x: 0 if x["current_revenue"] == 0
        else (x["revenue_change"] / x["current_revenue"]) * 100,
        axis=1
    ).round(2)

    # SUMMARY STATS
    total_current = sim["current_revenue"].sum()
    total_new = sim["simulated_revenue"].sum()
    total_diff = total_new - total_current

    print("\n====== REVENUE SUMMARY ======")
    print(f"Current Revenue : {round(total_current,2)}")
    print(f"New Revenue     : {round(total_new,2)}")
    print(f"Revenue Change  : {round(total_diff,2)}")
    
    if total_current > 0:
        pct = (total_diff / total_current) * 100
        print(f"% Change        : {round(pct,2)}%")

    print("=============================\n")

    summary = {
    "current_revenue": round(float(total_current),2),
    "new_revenue": round(float(total_new),2),
    "revenue_change": round(float(total_diff),2),
    "revenue_change_pct": round(float((total_diff / total_current) * 100),2) if total_current != 0 else 0
    }

    return {
        "data": sim,
        "summary": summary
    }