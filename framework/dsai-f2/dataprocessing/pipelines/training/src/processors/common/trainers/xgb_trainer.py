import xgboost as xgb
from src.processors.base.train_base_stage import TrainBaseStage
from src.pipeline.stage_registry import StageRegistry # Assuming similar registry logic
from src.utils.logger import Logger

@StageRegistry.register("xgb_trainer")
class XGBTrainer(TrainBaseStage):
    
    def train_pandas(self, df):
        target = self.params.get("target_column")
        features = self.params.get("feature_columns")
        model_params = self.params.get("model_params", {})

        X = df[features]
        y = df[target]

        Logger.info(f"Starting XGBoost training on {len(df)} rows...")
        
        # Training logic
        model = xgb.XGBRegressor(**model_params)
        model.fit(X, y)

        # Storing the model in context for Evaluation stage [cite: 26]
        if self.context:
            self.context.active_model = model
            
        Logger.info("XGBoost training completed successfully.")
        return df # Return DF to keep the pipeline flowing

    def train_spark(self, df):
        # Distributed XGBoost logic using xgboost.spark
        Logger.warning("Distributed Spark XGBoost implementation is pending. Use Pandas for small/medium data.")
        return df