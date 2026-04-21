"""
Text Cleaner — Task 4
======================
Cleans raw text columns before tokenization and vectorization.

CLEANING PIPELINE per column:
  1. lowercase          → "Mountain VEST" → "mountain vest"
  2. remove non-alpha   → "vest! #1" → "vest  "
  3. normalize spaces   → "vest  best" → "vest best"
  4. trim edges         → " vest best " → "vest best"
  5. null if too short  → "" or "a" → null (filtered out)

Output column: {col}_clean  (original column kept intact)

FIX APPLIED:
  get_param("remove_numbers", True) and get_param("min_length", 2)
  use second-arg default which base class ignores silently.
  Fixed to: get_param("remove_numbers") or True  (with bool check)

YAML config example:
    - name: text_cleaner
      type: text_cleaner

text_cleaner:
  columns: ["product_description", "product_name"]
  remove_numbers: true
  min_length: 3
"""

from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


_DEFAULT_COLUMNS        = ["product_description", "product_name"]
_DEFAULT_REMOVE_NUMBERS = True
_DEFAULT_MIN_LENGTH     = 3


@FeatureRegistry.register("text_cleaner")
class TextCleaner(FeatureBaseStage):
    """
    Cleans text columns in place.
    Output: {col}_clean (original kept intact, null if text too short).
    """

    def process(self, df: DataFrame) -> DataFrame:

        # "or" fallback pattern — consistent with all framework processors
        routing        = getattr(self.context, "column_routing", {})
        columns        = self.get_param("columns") or routing.get("text_ts", []) or _DEFAULT_COLUMNS

        # Bool params need explicit None check (not just "or") to handle False correctly
        _rn = self.get_param("remove_numbers")
        remove_numbers = _rn if _rn is not None else _DEFAULT_REMOVE_NUMBERS

        _ml = self.get_param("min_length")
        min_length = int(_ml) if _ml is not None else _DEFAULT_MIN_LENGTH

        if not columns:
            self.log_warning("TextCleaner: no columns configured — skipping.")
            return df

        # Only process string columns that exist
        string_types = {"string", "str"}
        existing = [
            c for c in columns
            if c in df.columns and dict(df.dtypes).get(c) in string_types
        ]

        skipped = [c for c in columns if c not in df.columns]
        if skipped:
            self.log_warning(f"  TextCleaner: columns not found: {skipped}")

        if not existing:
            self.log_warning("TextCleaner: no string columns found — skipping.")
            return df

        self.log_info(
            f"TextCleaner: cleaning {len(existing)} columns "
            f"(remove_numbers={remove_numbers}, min_length={min_length}): {existing}"
        )

        try:
            for col in existing:
                out_col = f"{col}_clean"

                # Step 1: lowercase
                cleaned = F.lower(F.col(col))

                # Step 2: remove non-alpha characters (keep spaces)
                cleaned = F.regexp_replace(cleaned, r'[^a-z\s]', ' ')

                # Step 3: optionally remove digits (already removed above, but handle edge cases)
                if remove_numbers:
                    cleaned = F.regexp_replace(cleaned, r'\d+', ' ')

                # Step 4: normalize multiple spaces to single space
                cleaned = F.regexp_replace(cleaned, r'\s+', ' ')

                # Step 5: trim leading/trailing whitespace
                cleaned = F.trim(cleaned)

                # Step 6: set to null if result is shorter than min_length
                df = df.withColumn(out_col, cleaned)
                df = df.withColumn(
                    out_col,
                    F.when(
                        F.length(F.col(out_col)) >= min_length,
                        F.col(out_col)
                    ).otherwise(F.lit(None))
                )

                self.log_info(f"  ✅ '{col}' → '{out_col}'")

            return df

        except Exception as e:
            self.log_error(f"TextCleaner failed: {str(e)}")
            raise