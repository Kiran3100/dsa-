import numpy as np
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from src.processors.base.train_base_stage import TrainBaseStage
from src.pipeline.stage_registry import StageRegistry
from src.utils.logger import Logger

@StageRegistry.register("regression_eval")
class RegressionEvaluator(TrainBaseStage):
    """
    Evaluates regression models using standard metrics (RMSE, MAE, R2).
    """
    
    def train_pandas(self, df):
        target = self.params.get("target_column")
        features = self.params.get("feature_columns")
        
        # Context se model uthana (jo pichle stage ne save kiya tha)
        model = getattr(self.context, 'active_model', None)
        
        if model is None:
            raise ValueError("No active model found in context for evaluation.")

        Logger.info(f"[{self.name}] Starting evaluation on {len(df)} rows...")
        
        X = df[features]
        y_true = df[target]
        y_pred = model.predict(X)

        # Metrics calculation
        metrics = {
            "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "mae": float(mean_absolute_error(y_true, y_pred)),
            "r2": float(r2_score(y_true, y_pred))
        }

        # Logging metrics to the console/file
        for metric_name, value in metrics.items():
            Logger.info(f"Metric - {metric_name.upper()}: {value:.4f}")

        # Metrics ko context mein save karna taaki experiment_tracker use log kar sake
        if self.context:
            self.context.latest_metrics = metrics
            
        return df

    def train_spark(self, df):
        # Spark MLlib evaluation logic
        from pyspark.ml.evaluation import RegressionEvaluator as SparkEval
        Logger.info(f"[{self.name}] Running Spark MLlib evaluation...")
        
        # Note: Implementation depends on Spark model type (PipelineModel vs XGBoostSpark)
        return df