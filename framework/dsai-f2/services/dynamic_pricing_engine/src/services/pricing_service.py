import os
import json
from config.config import DATA_PATH
from ingestion.sys_path_resolver import project_root
from datetime import datetime
from config.config_service import get_active_config
from fastapi import HTTPException

from engine.hybrid_engine import generate_hybrid_output
from services.rule_service import run_rule_service
from services.ai_service import run_ai_service

from simulation.revenue_simulator import run_revenue_simulator
from simulation.ai_vs_rule_simulator import compare_ai_vs_rule,compare_current_vs_ai
from output.save_output import save_output
from utils.run_metadata import generate_run_metadata
from simulation.pricing_dashboard import log_pricing_dashboard
from engine.champion_challenger_engine import evaluate_champion_challenger
from simulation.champion_challenger_simulator import compare_champion_challenger


def run_pricing(
            master_df,
            orders_df,
            mode,
            model_name=None,
            model_version=None,
            tolerance=0.05
):
    print(f"Running Pricing Service in {mode.upper()} mode")
    #config = get_settings()
    config = get_active_config()
    tolerance = float(config["pricing"]["tolerance"])
    
    # ---------------------------------------
    # ENGINE SELECTION
    # ---------------------------------------
    if mode == "rule":
        if not json.loads(str(config["features"]["enable_rule_pricing"]).lower()):
            raise HTTPException(
            status_code=403,
            detail="Rule based pricing service disabled via config"
            )
        else:
            final_df = run_rule_service(master_df)

    elif mode == "ai":
        if not json.loads(str(config["features"]["enable_ai_pricing"]).lower()):
            raise HTTPException(
            status_code=403,
            detail="Ai pricing service disabled via config"
            )
        else:
            if model_name is None:
                model_name = config["ml"]["default_model"]
                if model_version is None:
                        model_version = config["ml"]["active_model_version"]
            final_df,metrics = run_ai_service(master_df, model_name, model_version, tolerance)

    elif mode == "hybrid":
        if not json.loads(str(config["features"]["enable_hybrid_mode"]).lower()):
            print("Hybrid mode disabled via config, defaulting to rule-based pricing")
            raise HTTPException(
            status_code=403,
            detail="Hybrid pricing service disabled via config"
        )
        else:
            if model_name is None:
                model_name = config["ml"]["default_model"]
                if model_version is None:
                    model_version = config["ml"]["active_model_version"]
            print("Running hybrid engine with model:", model_name, "version:", model_version, "tolerance:", tolerance)
            final_df = generate_hybrid_output(master_df, model_name, model_version, tolerance)
    else:
        raise ValueError("Invalid mode. Choose: rule / ai / hybrid")

    # ---------------------------------------
    # GENERATE RUN METADATA
    # ---------------------------------------
    metadata = generate_run_metadata(model_version)
    
    final_df["run_date"] = metadata["timestamp"]
    final_df["model_version"] = metadata["model_version"]
    final_df["run_id"] = metadata["run_id"]

    # ---------------------------------------
    # To Ensure demand_qty exists
    # ---------------------------------------
    if "demand_qty" not in final_df.columns:

        demand_df = (
            orders_df
            .groupby("sku_id")["quantity"]
            .sum()
            .reset_index()
            .rename(columns={"quantity": "demand_qty"})
        )

        final_df = final_df.merge(
            demand_df,
            on="sku_id",
            how="left"
        )

        final_df["demand_qty"] = final_df["demand_qty"].fillna(0)

    # ---------------------------------------
    # RUN REVENUE SIMULATIONS
    # ---------------------------------------
    rev_result = run_revenue_simulator(final_df, orders_df)
    rev_summary = rev_result["summary"]

    ai_rule_summary = None
    current_vs_ai_summary = None
    cc_summary = None

    if mode =="ai":
        current_vs_ai_summary = compare_current_vs_ai(final_df)
        cc_df = evaluate_champion_challenger(final_df,model_name=model_name)
        cc_summary =compare_champion_challenger(cc_df)
        log_pricing_dashboard(
            mode,
            rev_summary,
            ai_rule_summary,
            current_vs_ai_summary,
            cc_summary,
            model_name,
            model_version
        )

    if mode =="hybrid":
        ai_rule_result = compare_ai_vs_rule(final_df, orders_df)
        ai_rule_summary = ai_rule_result["summary"]
        current_vs_ai_summary = compare_current_vs_ai(final_df)

        #---------------------------------------
        # Evaluate champion challenger 
        #----------------------------------------
        cc_df = evaluate_champion_challenger(final_df,model_name=model_name)
        cc_summary =compare_champion_challenger(cc_df)

        log_pricing_dashboard(
            mode,
            rev_summary,
            ai_rule_summary,
            current_vs_ai_summary,
            cc_summary,
            model_name,
            model_version
        )
    # ---------------------------------------
    # SAVE OUTPUT FILE
    # ---------------------------------------
    file_path = save_output(final_df, mode, metadata)

    print("Pricing Service Completed")

    # ---------------------------------------
    # Save Sumamry Files
    # ---------------------------------------

    summary_path = os.path.join(project_root, DATA_PATH, "pricing_summary.json")
    summary_payload = {
        "run_id": metadata["run_id"],
        "model_name": model_name,
        "model_version": metadata["model_version"],
        "mode": mode,
        "current_vs_rule_summary": rev_summary
    }

    if ai_rule_summary:
        summary_payload["ai_vs_rule_summary"] = ai_rule_summary
    
    if current_vs_ai_summary:
        summary_payload["current_vs_ai_summary"] = current_vs_ai_summary

    with open(summary_path, "w") as f:
        json.dump(summary_payload, f, indent=4)

    print(" Summary saved to pricing_summary.json")
    return file_path,summary_payload