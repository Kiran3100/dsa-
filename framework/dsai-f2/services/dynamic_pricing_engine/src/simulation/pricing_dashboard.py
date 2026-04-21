import mlflow
from config.config_service import get_active_config
import matplotlib.pyplot as plt


def log_pricing_dashboard(
        mode,
        rule_summary,
        ai_rule_summary,
        current_ai_summary,
        cc_summary,
        model_name="unknown",
        model_version="unknown"
):

    config = get_active_config()

    mlflow.set_tracking_uri(config["mlflow"]["tracking_uri"])
    mlflow.set_experiment("pricing_strategy_comparison")

    if mlflow.active_run():
        mlflow.end_run()

    with mlflow.start_run(run_name=f"pricing_dashboard_{model_name}_{model_version}"):

        # ----------------------------------
        # RULE vs CURRENT
        # ----------------------------------
        current_revenue = rule_summary.get("current_revenue", 0)
        rule_revenue = rule_summary.get("new_revenue", 0)
        revenue_change = rule_summary.get("revenue_change", rule_revenue - current_revenue)

        pct_change = 0
        if current_revenue > 0:
            pct_change = (revenue_change / current_revenue) * 100

        mlflow.log_metric("current_revenue", current_revenue)
        mlflow.log_metric("rule_revenue", rule_revenue)
        mlflow.log_metric("rule_vs_current_change", revenue_change)
        mlflow.log_metric("rule_vs_current_pct", pct_change)

        # ----------------------------------
        # AI vs RULE
        # ----------------------------------
        if mode == "hybrid":
            ai_revenue = ai_rule_summary.get("ai_revenue", 0)
            rule_revenue_again = ai_rule_summary.get("rule_revenue", 0)
            ai_rule_lift = ai_rule_summary.get("revenue_lift", ai_revenue - rule_revenue_again)

            ai_rule_pct = 0
            if rule_revenue_again > 0:
                ai_rule_pct = (ai_rule_lift / rule_revenue_again) * 100

            mlflow.log_metric("ai_revenue", ai_revenue)
            mlflow.log_metric("ai_vs_rule_lift", ai_rule_lift)
            mlflow.log_metric("ai_vs_rule_pct", ai_rule_pct)

        # ----------------------------------
        # AI vs CURRENT
        # ----------------------------------
        if mode in ["ai", "hybrid"]:
            ai_current_revenue = current_ai_summary.get("ai_revenue", 0)
            ai_current_lift = current_ai_summary.get("revenue_lift", ai_current_revenue - current_revenue)

            ai_current_pct = 0
            if current_revenue > 0:
                ai_current_pct = (ai_current_lift / current_revenue) * 100

            mlflow.log_metric("ai_vs_current_revenue", ai_current_revenue)
            mlflow.log_metric("ai_vs_current_lift", ai_current_lift)
            mlflow.log_metric("ai_vs_current_pct", ai_current_pct)

            mlflow.log_param("model_name", model_name)
            mlflow.log_param("model_version", model_version)

            print("Pricing comparison logged to MLflow")

            labels = ["Current", "Rule", "AI"]
            ai_revenue = ai_rule_summary.get("ai_revenue", 0) if ai_rule_summary else 0
            values = [
                rule_summary["current_revenue"],
                rule_summary["new_revenue"],
                ai_revenue
            ]
            plt.bar(labels, values)
            plt.title("Pricing Strategy Comparison")
            plt.savefig("pricing_comparison.png")
            mlflow.log_artifact("pricing_comparison.png")

            ## Champion Challenger Metrics
            mlflow.log_metric("champion_revenue", cc_summary["champion_revenue"])
            mlflow.log_metric("challenger_revenue", cc_summary["challenger_revenue"])
            mlflow.log_metric("challenger_lift", cc_summary["revenue_lift"])
            mlflow.log_metric("challenger_lift_pct", cc_summary["lift_pct"])