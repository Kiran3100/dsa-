from importlib import import_module
from src.processors.base.train_base_stage import TrainBaseStage
from src.pipeline.stage_registry import StageRegistry
from src.utils.logger import Logger

@StageRegistry.register("sklearn_adapter")
class SklearnAdapter(TrainBaseStage):
    """
    Generic adapter to run any Scikit-Learn algorithm.
    Example params: model_class: "ensemble.RandomForestRegressor"
    """
    def train_pandas(self, df):
        model_path = self.params.get("model_class") # e.g., "linear_model.LinearRegression"
        model_params = self.params.get("model_params", {})
        target = self.params.get("target_column")
        features = self.params.get("feature_columns")

        # Dynamic Import
        module_name, class_name = model_path.rsplit(".", 1)
        module = import_module(f"sklearn.{module_name}")
        model_class = getattr(module, class_name)

        Logger.info(f"[{self.name}] Initializing {class_name} with params {model_params}")
        model = model_class(**model_params)
        model.fit(df[features], df[target])

        if self.context:
            self.context.active_model = model
        return df

    def train_spark(self, df):
        Logger.warning("SklearnAdapter only supports Pandas mode. Skipping Spark.")
        return df