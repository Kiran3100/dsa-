from src.processors.base.train_base_stage import TrainBaseStage
from src.pipeline.stage_registry import StageRegistry

@StageRegistry.register("timeseries_splitter")
class TimeSeriesSplitter(TrainBaseStage):
    def train_pandas(self, df):
        date_col = self.params.get("date_column")
        split_date = self.params.get("split_date")
        
        df[date_col] = pd.to_datetime(df[date_col])
        train_df = df[df[date_col] < split_date]
        test_df = df[df[date_col] >= split_date]
        
        if self.context:
            self.context.train_data = train_df
            self.context.test_data = test_df
        return train_df