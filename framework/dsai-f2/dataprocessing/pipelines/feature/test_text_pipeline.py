"""
Test Script — Task 50: Text Tokenizer & Validator
===================================================
Run from feature pipeline root:
    python test_text_pipeline.py

Expected output:
    ✅ product_description: ~943/1002 valid (94%), avg 5.6 tokens
    ✅ product_name:        ~510/1002 valid (51%), avg 2.4 tokens
    ✅ TASK 50 — ALL CHECKS PASSED
"""

import sys
import os
import logging

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip
import pyspark.sql.functions as F

# ── 1. Start Spark ─────────────────────────────────────────────────────────────
print("Starting Spark session...")

builder = (
    SparkSession.builder
    .appName("TestTextPipeline")
    .master("local[2]")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.driver.memory", "2g")
)
spark = configure_spark_with_delta_pip(builder).getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
print("✅ Spark ready\n")

# ── 2. Load Silver Data ────────────────────────────────────────────────────────
PRODUCTS_PATH = "C:/DSAI_Fusion_Dummy/Silver_Data/products.csv"
print(f"Loading: {PRODUCTS_PATH}")
df = spark.read.csv(PRODUCTS_PATH, header=True, inferSchema=True)
print(f"✅ Loaded {df.count()} rows | cols: {df.columns}\n")

# ── 3. Build Complete Mock ─────────────────────────────────────────────────────
# The base class FeatureBaseStage.__init__ sets these attributes:
#   self.params  → used by get_param()       (line 23 of base class)
#   self.logger  → used by log_info() etc.   (line 26 of base class)
#   self.context → used by processors for config/routing
#   self.spark   → Spark session
#
# Since we use __new__() to bypass __init__, we must set ALL of these manually.

class MockContext:
    """Minimal context mock — returns empty config and routing."""
    def get_config(self):
        return {}
    column_routing = {}

def build_processor(processor_class, spark_session, params: dict):
    """
    Creates a processor instance without going through the framework executor.
    Sets ALL attributes that feature_base_stage expects.
    """
    # Create instance without calling __init__ (which needs the full framework)
    processor = processor_class.__new__(processor_class)

    # ── Set ALL base class attributes ─────────────────────────────────────────
    # self.params  → get_param() reads this (base class line 23)
    processor.params  = params

    # self.logger  → log_info/log_warning/log_error use this (base class line 26)
    # Using standard Python logging so messages appear in console
    logger = logging.getLogger(processor_class.__name__)
    logger.setLevel(logging.DEBUG)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(message)s",
                              "%Y-%m-%d %H:%M:%S")
        )
        logger.addHandler(handler)
    processor.logger  = logger

    # self.context → used for column_routing and config lookups
    processor.context = MockContext()

    # self.spark   → Spark session for DataFrame operations
    processor.spark   = spark_session

    return processor

# ── 4. Import and Instantiate Processor ───────────────────────────────────────
from src.processors.common.text_ts.text_tokenizer_validator import TextTokenizerValidator

processor = build_processor(
    TextTokenizerValidator,
    spark,
    params={
        "columns":          ["product_description", "product_name"],
        "min_tokens":       3,
        "remove_stopwords": True,
    }
)

# ── 5. Run Processor ──────────────────────────────────────────────────────────
print("=" * 60)
print("RUNNING: TextTokenizerValidator")
print("=" * 60)

result_df = processor.process(df)

# ── 6. Output Schema ──────────────────────────────────────────────────────────
print()
print("=" * 60)
print("OUTPUT SCHEMA — new columns added")
print("=" * 60)
new_cols = [c for c in result_df.columns if c not in df.columns]
for col in new_cols:
    dtype = dict(result_df.dtypes).get(col)
    print(f"   {col:<42} {dtype}")

# ── 7. Per-Column Stats ────────────────────────────────────────────────────────
print()
for col in ["product_description", "product_name"]:
    clean_col  = f"{col}_clean"
    count_col  = f"{col}_token_count"
    valid_col  = f"{col}_is_valid"

    if valid_col not in result_df.columns:
        continue

    total      = result_df.count()
    valid      = result_df.filter(F.col(valid_col) == 1).count()
    invalid    = total - valid
    null_clean = result_df.filter(F.col(clean_col).isNull()).count()
    avg_tok    = result_df.agg(F.avg(count_col)).collect()[0][0]
    max_tok    = result_df.agg(F.max(count_col)).collect()[0][0]

    print(f"📊 {col}")
    print(f"   Total rows         : {total}")
    print(f"   Valid (is_valid=1) : {valid}  ({100*valid/total:.1f}%)")
    print(f"   Invalid            : {invalid}  ({100*invalid/total:.1f}%)")
    print(f"   Null after clean   : {null_clean}")
    print(f"   Avg token count    : {avg_tok:.1f}")
    print(f"   Max token count    : {max_tok}")
    print()

# ── 8. Sample Rows ─────────────────────────────────────────────────────────────
print("=" * 60)
print("SAMPLE — product_description (10 rows)")
print("=" * 60)
result_df.select(
    "product_description",
    "product_description_clean",
    "product_description_tokens",
    "product_description_token_count",
    "product_description_is_valid"
).show(10, truncate=40)

print("=" * 60)
print("SAMPLE — product_name (10 rows)")
print("=" * 60)
result_df.select(
    "product_name",
    "product_name_clean",
    "product_name_tokens",
    "product_name_token_count",
    "product_name_is_valid"
).show(10, truncate=30)

# ── 9. Validation Checks ──────────────────────────────────────────────────────
print("=" * 60)
print("VALIDATION CHECKS")
print("=" * 60)

all_passed = True
total = result_df.count()

def check(label, condition):
    global all_passed
    status = "✅" if condition else "❌"
    if not condition: all_passed = False
    print(f"  {status}  {label}")

for col in ["product_description", "product_name"]:
    valid_col  = f"{col}_is_valid"
    count_col  = f"{col}_token_count"
    tokens_col = f"{col}_tokens"

    print(f"\n  {col}:")
    check(
        f"No nulls in {valid_col}",
        result_df.filter(F.col(valid_col).isNull()).count() == 0
    )
    check(
        f"{valid_col} only contains 0 or 1",
        result_df.filter(~F.col(valid_col).isin([0, 1])).count() == 0
    )
    check(
        f"token_count matches actual array length",
        result_df.filter(F.col(count_col) != F.size(F.col(tokens_col))).count() == 0
    )
    check(
        f"All is_valid=1 rows have token_count >= 3",
        result_df.filter((F.col(valid_col)==1) & (F.col(count_col)<3)).count() == 0
    )
    check(
        f"All is_valid=0 rows have token_count < 3",
        result_df.filter((F.col(valid_col)==0) & (F.col(count_col)>=3)).count() == 0
    )

print()
if all_passed:
    print("=" * 60)
    print("✅  TASK 50 — ALL CHECKS PASSED")
    print("=" * 60)
else:
    print("=" * 60)
    print("❌  SOME CHECKS FAILED — review output above")
    print("=" * 60)

spark.stop()