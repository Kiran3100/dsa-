# INGESTION LAYER
from ingestion.load_sku import load_sku
from ingestion.load_price import load_price
from ingestion.load_inventory import load_inventory
from ingestion.load_orders import load_orders
from ingestion.load_ga4 import load_ga4
from ingestion.load_competitor import load_competitor

def load_data():
    # LOAD DATA
    sku_df = load_sku()
    price_df = load_price()
    inventory_raw = load_inventory()
    orders_df = load_orders()
    ga4_data = load_ga4()
    comp_data= load_competitor()
    return sku_df, price_df, inventory_raw, orders_df, ga4_data, comp_data