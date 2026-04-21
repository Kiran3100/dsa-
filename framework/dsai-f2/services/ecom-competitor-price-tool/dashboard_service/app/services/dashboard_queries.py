import re
import pandas as pd
from shared.db.db import get_db
from shared.models.models import ComparisonResult, PriceHistory, CompetitorPriceRaw,IgnoredSkuMapping
from datetime import datetime, timedelta


# ---------------- SUMMARY ----------------
def get_summary():
    session = get_db()

    total = session.query(ComparisonResult).count()
    overpriced = session.query(ComparisonResult).filter(ComparisonResult.category_code.in_([3,4])).count()
    cheapest = session.query(ComparisonResult).filter(ComparisonResult.category_code==2).count()
    same = session.query(ComparisonResult).filter(ComparisonResult.category_code==1).count()

    session.close()

    return {
        "total": total,
        "overpriced": overpriced,
        "cheapest": cheapest,
        "same": same
    }

# -----------------Master SKU Table----------------
def get_sku_table():
    session = get_db()

    df = pd.read_sql(
        session.query(ComparisonResult).statement,
        session.bind
    )

    session.close()
    return df

# ---------------- OVERPRICED TABLE ----------------
def get_overpriced_skus():
    session = get_db()

    df = pd.read_sql(
        session.query(ComparisonResult)
        .filter(ComparisonResult.category_code.in_([3,4]))
        .statement,
        session.bind
    )

    session.close()
    return df


# ---------------- CHEAPEST ----------------
def get_cheapest_skus():
    session = get_db()

    df = pd.read_sql(
        session.query(ComparisonResult)
        .filter(ComparisonResult.category_code==2)
        .statement,
        session.bind
    )

    session.close()
    return df


# ---------------- PRICE CHANGE ----------------
def get_price_changes():
    session = get_db()

    df = pd.read_sql(
        session.query(PriceHistory).statement,
        session.bind
    )

    session.close()

    if df.empty:
        return df

    df = df.sort_values(["sku_id","recorded_at"])
    df["prev_price"] = df.groupby("sku_id")["price"].shift(1)
    df["change"] = df["price"] - df["prev_price"]
    df = df[df["change"].notnull()]

    return df.tail(100)


# ---------------- TREND ----------------
def get_sku_trend(sku_id):
    session = get_db()

    my = pd.read_sql(
        session.query(PriceHistory)
        .filter(PriceHistory.sku_id==sku_id)
        .statement,
        session.bind
    )

    comp = pd.read_sql(
        session.query(CompetitorPriceRaw)
        .filter(CompetitorPriceRaw.product_name.like(f"%{sku_id}%"))
        .statement,
        session.bind
    )

    session.close()
    return my, comp
# ---------------- EXECUTIVE SUMMARY ----------------
def get_executive_summary():
    session = get_db()

    df = pd.read_sql(
        session.query(ComparisonResult).statement,
        session.bind
    )

    session.close()

    if df.empty:
        return {}

    total = len(df)
    overpriced = df[df["category_code"].isin([3,4])]
    cheapest = df[df["category_code"] == 2]

    total_loss = overpriced["price_diff"].clip(lower=0).sum()
    avg_diff = df["price_diff"].mean()

    return {
        "total_sku": total,
        "overpriced_count": len(overpriced),
        "cheapest_count": len(cheapest),
        "potential_loss": round(total_loss,2),
        "avg_price_diff": round(avg_diff,2)
    }

#----------------- REVENUE RISK BY COMPETITOR ----------------
def get_revenue_risk_by_competitor():
    session = get_db()

    df = pd.read_sql(
        session.query(ComparisonResult).statement,
        session.bind
    )

    session.close()

    if df.empty:
        return []

    comp_loss = {}

    for _, row in df.iterrows():
        my_price = row["my_price"]
        details = row["details"]

        if not details:
            continue

        # extract ('amazon', 80) pairs
        matches = re.findall(r"\('([^']+)', ([0-9.]+)\)", details)

        for comp, price in matches:
            price = float(price)
            loss = max(my_price - price, 0)

            comp_loss[comp] = comp_loss.get(comp, 0) + loss

    result = [{"competitor":k, "loss":round(v,2)} for k,v in comp_loss.items()]
    result.sort(key=lambda x: x["loss"], reverse=True)

    return result
#----------------- DAILY PRICE WAR ----------------
def get_daily_price_war():

    session = get_db()

    today = datetime.now().date()
    yesterday = today - timedelta(days=1)

    today_df = pd.read_sql(
        session.query(CompetitorPriceRaw)
        .filter(CompetitorPriceRaw.run_date >= today)
        .statement,
        session.bind
    )

    yest_df = pd.read_sql(
        session.query(CompetitorPriceRaw)
        .filter(CompetitorPriceRaw.run_date >= yesterday)
        .filter(CompetitorPriceRaw.run_date < today)
        .statement,
        session.bind
    )

    session.close()

    if today_df.empty or yest_df.empty:
        return []

    merged = pd.merge(
        today_df,
        yest_df,
        on=["product_name","platform"],
        suffixes=("_today","_yest")
    )

    price_drop = merged[merged["price_today"] < merged["price_yest"]]

    price_drop["drop"] = price_drop["price_yest"] - price_drop["price_today"]

    return price_drop.sort_values("drop", ascending=False).to_dict("records")

#----------------- RELATED SKUS ----------------
def get_related_skus(input_sku: str):

    session = get_db()

    # check if input is primary
    primary = session.query(IgnoredSkuMapping)\
        .filter(IgnoredSkuMapping.primary_sku_id == input_sku)\
        .first()

    if primary:
        primary_sku = input_sku
    else:
        # maybe ignored → find its primary
        ignored = session.query(IgnoredSkuMapping)\
            .filter(IgnoredSkuMapping.ignored_sku_id == input_sku)\
            .first()

        if ignored:
            primary_sku = ignored.primary_sku_id
        else:
            session.close()
            return []

    # get all ignored for this primary
    rows = session.query(IgnoredSkuMapping)\
        .filter(IgnoredSkuMapping.primary_sku_id == primary_sku)\
        .all()

    session.close()

    related = [primary_sku]

    for r in rows:
        related.append(r.ignored_sku_id)

    # remove entered sku from list
    related = list(set(related))
    if input_sku in related:
        related.remove(input_sku)

    return related
