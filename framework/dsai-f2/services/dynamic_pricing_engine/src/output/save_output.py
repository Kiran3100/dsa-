import sys
import os
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if project_root not in sys.path:
    sys.path.append(project_root)

from config.config import OUTPUT_DIR
from sqlalchemy import create_engine

def save_output(df,mode="rule",metadata=None):
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    timestamp = metadata["timestamp"]
    if mode == "rule":
        model_version = "rule_based"
        #run_id =1
    else:
        model_version = metadata["model_version"]
        #run_id = metadata["run_id"]

    # file_map = {
    #     "rule": RULE_OUTPUT_PATH,
    #     "ai": AI_OUTPUT_PATH,
    #     "hybrid": HYBRID_OUTPUT_PATH
    # }

    filename = (
        f"{mode}_pricing_output_"
        f"{timestamp}_"
        f"{model_version}_"
        f".json"
        #f".csv"
        #f"{run_id}.csv"
    )

    #file_path_name = file_map.get(mode) 

    ## Filter out irrelevant columns before saving
    columns_to_keep = [
        "sku_id",
        "display_name",
        "demand_bucket",
        "total_inventory",
        "inventory_bucket",
        "current_price",
        "competitor_price",
        "price_diff_pct",
        "alert_flag",
        "new_price",
        "ai_optimal_price",
        "final_price",
        "decision_reason",
        "ai_strategy",
        "pricing_reason",
        "pricing_strategy",
        "competitor_name",
        "competitor_bucket",
        "all_competitors_json",
        "run_date"
    ]
    # Filter the list to only include columns that actually exist in df
    existing_columns = [col for col in columns_to_keep if col in df.columns]
    df_to_save = df[existing_columns].copy()

    file_path = os.path.join(OUTPUT_DIR, filename)
    #df_to_save.to_csv(file_path, index=False)
    df_to_save.to_json(file_path, orient="records")


    print(f"Output saved to: {file_path}")

    # mysql
    # engine = create_engine(MYSQL_URI)
    # df.to_sql("daily_pricing_output", engine, if_exists="replace", index=False)
    return file_path