import pandas as pd
import json

def build_competitor_features(price_df,sku_df,comp_data):

    price_df = price_df.copy()
    price_df.columns = price_df.columns.str.strip().str.lower()

    #sku_df = pd.read_csv("data/sku.csv")
    sku_df.columns = sku_df.columns.str.strip().str.lower()

    #with open("data/competitor_pricing.json") as f:
    #    comp_data = json.load(f)

    if isinstance(comp_data, dict) and "results" in comp_data:
        comp_items = comp_data["results"]
    else:
        comp_items = comp_data

    rows = []

    for item in comp_items:

        name = item.get("name")
        summary = item.get("summary", {})

        min_price = None
        min_site = None

        # competitor dict
        comp_dict = {}

        for site, data in summary.items():
            if data and data.get("price"):
                try:
                    price = float(data["price"])

                    # store competitor price map
                    comp_dict[site] = str(round(price, 2))

                    # find lowest competitor
                    if min_price is None or price < min_price:
                        min_price = price
                        min_site = site
                except:
                    pass

        rows.append({
            "display_name": name,
            "competitor_price": min_price,
            "competitor_name": min_site,
            "all_competitors_json": json.dumps(comp_dict)
        })

    comp_df = pd.DataFrame(rows)

    # map sku
    comp_df = comp_df.merge(
        sku_df[["sku_id","display_name"]],
        on="display_name",
        how="left"
    )

    # merge our price
    comp_df = comp_df.merge(
        price_df[["sku_id","list_price"]],
        on="sku_id",
        how="left"
    )

    # bucket logic
    def bucket(row):
        if pd.isna(row["competitor_price"]):
            return "NO_COMPETITOR"
        if row["competitor_price"] < row["list_price"]:
            return "COMPETITOR_CHEAPER"
        if row["competitor_price"] > row["list_price"]:
            return "WE_CHEAPER"
        return "SAME"

    comp_df["competitor_bucket"] = comp_df.apply(bucket, axis=1)

    comp_df["price_diff_pct"] = ((
        (comp_df["list_price"] - comp_df["competitor_price"])
        / comp_df["competitor_price"]
    ) * 100).round(2)

    return comp_df[[
        "sku_id",
        "competitor_price",
        "competitor_name",
        "competitor_bucket",
        "price_diff_pct",
        "all_competitors_json"
    ]]