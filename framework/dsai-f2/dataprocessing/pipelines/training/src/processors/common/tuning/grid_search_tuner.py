from sklearn.model_selection import GridSearchCV
from src.processors.base.train_base_stage import TrainBaseStage
from src.pipeline.stage_registry import StageRegistry
from src.utils.logger import Logger

@StageRegistry.register("grid_search_tuner")
class GridSearchTuner(TrainBaseStage):
    def train_pandas(self, df):
        target = self.params.get("target_column")
        features = self.params.get("feature_columns")
        param_grid = self.params.get("param_grid") # YAML se list of params
        
        # Isse pehle SklearnAdapter ya Trainer run hona chahiye to get a base model
        base_model = getattr(self.context, 'active_model', None)
        
        Logger.info(f"[{self.name}] Starting Grid Search tuning...")
        grid = GridSearchCV(base_model, param_grid, cv=3, scoring='neg_mean_squared_error')
        grid.fit(df[features], df[target])

        Logger.info(f"Best Params found: {grid.best_params_}")
        
        if self.context:
            self.context.active_model = grid.best_estimator_
            self.context.best_params = grid.best_params_
        
        return df

    def train_spark(self, df):
        return df # Future: Spark MLlib CrossValidator