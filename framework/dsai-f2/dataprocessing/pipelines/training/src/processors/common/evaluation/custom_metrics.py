import numpy as np
from src.processors.base.train_base_stage import TrainBaseStage
from src.pipeline.stage_registry import StageRegistry
from src.utils.logger import Logger

@StageRegistry.register("custom_metrics")
class CustomMetricsEvaluator(TrainBaseStage):
    def train_pandas(self, df):
        target = self.params.get("target_column")
        features = self.params.get("feature_columns")
        model = getattr(self.context, 'active_model', None)
        
        y_true = df[target]
        y_pred = model.predict(df[features])

        # Example: MAPE (Mean Absolute Percentage Error)
        mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100
        
        # Example: Within 10% Threshold Accuracy
        diff_pc = np.abs((y_true - y_pred) / y_true)
        within_10_pct = (diff_pc < 0.10).mean() * 100

        custom_metrics = {
            "mape": float(mape),
            "accuracy_within_10_pct": float(within_10_pct)
        }

        Logger.info(f"Custom Business Metrics: {custom_metrics}")
        
        if self.context:
            # Purane metrics ke saath merge karna
            existing = getattr(self.context, "latest_metrics", {})
            existing.update(custom_metrics)
            self.context.latest_metrics = existing
            
        return df

    def train_spark(self, df):
        return df