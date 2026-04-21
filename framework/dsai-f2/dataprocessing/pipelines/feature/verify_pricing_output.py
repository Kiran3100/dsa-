"""
verify_pricing_output.py
============================
Verifies the gold output of the pricing pipeline against the golden
training data CSV.

Run from the feature pipeline root:
  python verify_pricing_output_v2.py
"""

import os
import sys

# ── Hadoop path (Windows Spark requirement) ──────────────────────────────────
os.environ["HADOOP_HOME"] = "C:/hadoop"
os.environ["PATH"] = "C:/hadoop/bin;" + os.environ.get("PATH", "")

from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip
import pandas as pd
import numpy as np

# ── Config ───────────────────────────────────────────────────────────────────
GOLD_PATH   = "D:/DSAI_Fusion_Dummy_Gold/Gold_Storage/pricing"
GOLDEN_CSV  = "C:/Users/OrCon/Downloads/golden_training_data.csv"

EXPECTED_COLS = [
    "sku_id",
    "price",
    "competitor_price",
    "inventory_level",
    "price_diff_pct",
    "demand_qty",
]

EXPECTED_ROWS = 1144
EXPECTED_SKUS = 143


# ── Init Spark with Delta ─────────────────────────────────────────────────────
builder = (
    SparkSession.builder
    .appName("verify_pricing_v2")
    .config(
        "spark.sql.extensions",
        "io.delta.sql.DeltaSparkSessionExtension"
    )
    .config(
        "spark.sql.catalog.spark_catalog",
        "org.apache.spark.sql.delta.catalog.DeltaCatalog"
    )
    .config("spark.jars.packages", "io.delta:delta-spark_2.12:3.2.0")
    .config("spark.driver.memory", "4g")
    .master("local[*]")
)

spark = configure_spark_with_delta_pip(builder).getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

print()
print("=" * 60)
print("  PRICING GOLD OUTPUT VERIFICATION v2 (Golden-Match)")
print("=" * 60)

# ── Load Gold Output ──────────────────────────────────────────────────────────
try:
    sdf = spark.read.format("delta").load(GOLD_PATH)
    gold = sdf.toPandas()
except Exception as e:
    print(f"\n❌ Could not load gold output from: {GOLD_PATH}")
    print(f"Error: {e}")
    spark.stop()
    sys.exit(1)

# ── Section 1: Schema ─────────────────────────────────────────────────────────
print("\n" + "─" * 40)
print("1️⃣  SCHEMA")
print("─" * 40)

print(f"Rows    : {len(gold)}")
print(f"Columns : {list(gold.columns)}")

schema_ok = list(gold.columns) == EXPECTED_COLS

print(
    "Schema  :",
    "✅ CORRECT" if schema_ok else f"❌ WRONG — expected {EXPECTED_COLS}"
)

# ── Section 2: Row Count ──────────────────────────────────────────────────────
print("\n" + "─" * 40)
print("2️⃣  ROW COUNT")
print("─" * 40)

actual_rows = len(gold)

rows_ok = actual_rows == EXPECTED_ROWS

print(f"Expected : {EXPECTED_ROWS}")
print(f"Actual   : {actual_rows}")
print("Match    :", "✅" if rows_ok else "⚠️ Different")

# ── Section 3: SKU Count ──────────────────────────────────────────────────────
print("\n" + "─" * 40)
print("3️⃣  SKU COUNT")
print("─" * 40)

actual_skus = gold["sku_id"].nunique()

print(f"Expected : {EXPECTED_SKUS}")
print(f"Actual   : {actual_skus}")

rows_per_sku = gold.groupby("sku_id").size().unique()

print(f"Rows/SKU : {rows_per_sku}")

# ── Section 4: Null Counts ────────────────────────────────────────────────────
print("\n" + "─" * 40)
print("4️⃣  NULL COUNTS")
print("─" * 40)

nulls = gold.isnull().sum()

for col in EXPECTED_COLS:
    if col in gold.columns:
        n = nulls.get(col, 0)
        pct = n / len(gold) * 100 if len(gold) > 0 else 0
        symbol = "✅" if n == 0 else "❌"
        print(f"{symbol} {col:<25} {n} nulls ({pct:.2f}%)")

# ── Section 5: Sample Rows ────────────────────────────────────────────────────
print("\n" + "─" * 40)
print("5️⃣ SAMPLE ROWS")
print("─" * 40)

first_sku = gold["sku_id"].iloc[0]
sample = gold[gold["sku_id"] == first_sku]

print(f"SKU: {first_sku}")
print(sample.to_string(index=False))

# ── Section 6: Numeric Ranges ─────────────────────────────────────────────────
print("\n" + "─" * 40)
print("6️⃣ NUMERIC RANGES")
print("─" * 40)

numeric_cols = [c for c in EXPECTED_COLS if c != "sku_id"]

print(gold[numeric_cols].describe().round(4).to_string())

# ── Section 7: Golden Comparison ─────────────────────────────────────────────
print("\n" + "─" * 40)
print("7️⃣ GOLDEN DATA COMPARISON")
print("─" * 40)

if os.path.exists(GOLDEN_CSV):

    golden = pd.read_csv(GOLDEN_CSV)

    gold_skus = set(gold["sku_id"].unique())
    golden_skus = set(golden["sku_id"].unique())

    overlap = gold_skus & golden_skus

    print(f"Gold output SKUs : {len(gold_skus)}")
    print(f"Golden SKUs      : {len(golden_skus)}")
    print(f"Overlap          : {len(overlap)}")

else:

    print("⚠ Golden CSV not found")

print("\n" + "=" * 60)
print("Verification completed")
print("=" * 60)

spark.stop()