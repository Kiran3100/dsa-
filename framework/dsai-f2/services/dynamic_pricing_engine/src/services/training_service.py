from ml.golden_data_builder import build_golden_dataset
from ml.train_model import train_elasticity_model

def run_training_service(master_df, orders_df, model_name="linear", model_version="v1.0"):

    #print("Building Golden Dataset...")
    build_golden_dataset(master_df, orders_df)

    print(f"Training {model_name.upper()} model...")

    metrics = train_elasticity_model(
        model_name=model_name,
        version=model_version
    )
    print("Training Completed")
    return metrics


def run_golden_data_service(master_df, orders_df):

    print("Generating Golden Dataset...")

    golden_df = build_golden_dataset(master_df, orders_df)
    return golden_df