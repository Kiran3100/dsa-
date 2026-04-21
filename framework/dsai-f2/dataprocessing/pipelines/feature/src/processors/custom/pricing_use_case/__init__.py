"""
Pricing Use Case — Processor Registration
==========================================
All processors in this package are auto-registered with the FeatureRegistry
when this module is imported by the framework.

Processors:
  - inventory_aggregator      : sums stock_level → inventory_level
  - demand_feature_builder    : raw/7 demand formula (golden-matched v4)
  - competitor_feature_builder: competitor_price + price_diff_pct (golden formula)
  - column_renamer            : list_price → price
  - price_simulator           : NEW — 1 row/SKU → 8 rows for elasticity training
"""

from src.processors.custom.pricing_use_case.inventory_aggregator      import InventoryAggregator       # noqa: F401
from src.processors.custom.pricing_use_case.demand_feature_builder     import DemandFeatureBuilder      # noqa: F401
from src.processors.custom.pricing_use_case.competitor_feature_builder import CompetitorFeatureBuilder  # noqa: F401
from src.processors.custom.pricing_use_case.column_renamer             import ColumnRenamer             # noqa: F401
from src.processors.custom.pricing_use_case.price_simulator            import PriceSimulator            # noqa: F401