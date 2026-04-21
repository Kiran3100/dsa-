import pandas as pd
from engine.rule_engine import generate_rule_output
from ml.inference import predict_demand
from ml.model_factory import load_champion_challenger_models


def evaluate_champion_challenger(master_df, model_name="xgboost"):
    champion_model, challenger_model = load_champion_challenger_models(model_name)

    if champion_model is None or challenger_model is None:
        print("Skipping Champion-Challenger evaluation")
        return master_df
    
    df = master_df.copy()

    df["champion_demand"] = df.apply(
        lambda x: predict_demand(
            champion_model,
            x["current_price"],
            x["competitor_price"],
            x["total_inventory"],
            x["price_diff_pct"]
        ),
        axis=1
    )

    df["challenger_demand"] = df.apply(
        lambda x: predict_demand(
            challenger_model,
            x["current_price"],
            x["competitor_price"],
            x["total_inventory"],
            x["price_diff_pct"]
        ),
        axis=1
    )

    df["champion_revenue"] = df["champion_demand"] * df["current_price"]
    df["challenger_revenue"] = df["challenger_demand"] * df["current_price"]

    # print("xxxxxxxxxxx",df[["sku_id", "current_price", "champion_demand", "champion_revenue", "challenger_demand", "challenger_revenue"]].head())

    return df