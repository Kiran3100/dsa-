from sklearn.model_selection import train_test_split
from src.processors.base.train_base_stage import TrainBaseStage
from src.pipeline.stage_registry import StageRegistry
from src.utils.logger import Logger

@StageRegistry.register("data_splitter")
class DataSplitter(TrainBaseStage):
    """
    Splits the data into Training and Validation sets.
    """
    
    def train_pandas(self, df):
        test_size = self.params.get("test_size", 0.2)
        random_state = self.params.get("random_state", 42)
        
        # Split logic
        train_df, test_df = train_test_split(df, test_size=test_size, random_state=random_state)
        
        Logger.info(f"Data Split complete: Train={len(train_df)}, Test={len(test_df)}")
        
        # Storing sets in context for subsequent stages
        if self.context:
            self.context.train_data = train_df
            self.context.test_data = test_df
            
        return train_df # Return train_df as primary flow

    def train_spark(self, df):
        test_size = self.params.get("test_size", 0.2)
        train_df, test_df = df.randomSplit([1.0 - test_size, test_size])
        return train_df