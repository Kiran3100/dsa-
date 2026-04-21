from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from src.processors.base.train_base_stage import TrainBaseStage
from src.pipeline.stage_registry import StageRegistry
from src.utils.logger import Logger

@StageRegistry.register("classification_eval")
class ClassificationEvaluator(TrainBaseStage):
    def train_pandas(self, df):
        target = self.params.get("target_column")
        features = self.params.get("feature_columns")
        model = getattr(self.context, 'active_model', None)

        y_true = df[target]
        y_pred = model.predict(df[features])

        metrics = {
            "accuracy": float(accuracy_score(y_true, y_pred)),
            "f1_score": float(f1_score(y_true, y_pred, average='weighted')),
            "precision": float(precision_score(y_true, y_pred, average='weighted'))
        }

        Logger.info(f"Classification Metrics: {metrics}")
        if self.context: self.context.latest_metrics = metrics
        return df