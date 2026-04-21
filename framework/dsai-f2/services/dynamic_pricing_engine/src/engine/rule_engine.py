import pandas as pd
def pricing_rule(row):

    price = row["current_price"]
    comp_price = row.get("competitor_price")
    comp_name = row.get("competitor_name")
    price_diff = row.get("price_diff_pct")

    demand = row["demand_bucket"]
    inv = row["inventory_bucket"]
    comp = row["competitor_bucket"]

    alert_flag = False

    # ==================================================
    # RULE C: LARGE PRICE GAP → MANUAL REVIEW
    # ==================================================
    if price_diff is not None and (price_diff > 5 or price_diff < -5):
        alert_flag = True
        return price, "Manual review required (large price gap)", alert_flag

    # ==================================================
    # RULE B: NEAR PRICE MATCH (-2% to +2%)
    # ==================================================
    if price_diff is not None and -2 <= price_diff <= 2 and comp_price:
        new_price = comp_price * 0.999
        return round(new_price,2), "Auto match competitor (0.1% lower)", alert_flag

    # ==================================================
    # CASE-5: STOCK CLEARANCE
    # ==================================================
    if inv == "VERY_HIGH" and demand == "LOW":
        return price * 0.70, "Stock clearance 30%", alert_flag

    # ==================================================
    # CASE-4: MONOPOLY
    # ==================================================
    if comp == "NO_COMPETITOR" and demand == "HIGH" and inv in ["LOW","MED"]:
        return price * 1.25, "Monopoly premium 25%", alert_flag

    # ==================================================
    # CASE-1: PROFIT OPPORTUNITY
    # ==================================================
    if demand == "HIGH" and inv == "LOW" and comp == "WE_CHEAPER":
        return price * 1.20, "Big increase", alert_flag

    if demand == "HIGH" and inv == "LOW" and comp == "SAME":
        return price * 1.10, "Increase", alert_flag

    # ==================================================
    # CASE-2: MATCH COMPETITOR
    # ==================================================
    if comp == "COMPETITOR_CHEAPER" and comp_price:
        return comp_price * 0.99, f"Match {comp_name}", alert_flag

    # ==================================================
    # DEFAULT
    # ==================================================
    return price, "No change", alert_flag

# ----------------------------------------
# Public API of Rule Engine
# ----------------------------------------
def generate_rule_output(master_df):

    master = master_df.copy()

    master[["new_price","decision_reason","alert_flag"]] = master.apply(
        lambda x: pd.Series(pricing_rule(x)),
        axis=1
    )

    return master