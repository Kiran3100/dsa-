from ingestion.load_orders import load_orders
from app.main import build_master_dataset
from ml.golden_data_builder import build_golden_dataset

if __name__ == "__main__":

    master = build_master_dataset()
    orders = load_orders()

    build_golden_dataset(master, orders)