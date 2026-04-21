import lightgbm as lgb
from src.processors.base.train_base_stage import TrainBaseStage
from src.pipeline.stage_registry import StageRegistry
from src.utils.logger import Logger

@StageRegistry.register("lgbm_trainer")
class LGBMTrainer(TrainBaseStage):
    def train_pandas(self, df):
        target = self.params.get("target_column")
        features = self.params.get("feature_columns")
        model_params = self.params.get("model_params", {})

        Logger.info(f"[{self.name}] Training LightGBM Model...")
        model = lgb.LGBMRegressor(**model_params)
        model.fit(df[features], df[target])

        if self.context:
            self.context.active_model = model
        return df

    def train_spark(self, df):
        # LightGBM on Spark logic
        return df