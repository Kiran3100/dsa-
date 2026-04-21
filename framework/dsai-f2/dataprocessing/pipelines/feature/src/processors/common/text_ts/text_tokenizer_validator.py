"""
Text Tokenizer & Validator — Task 50
======================================
Cleans, tokenizes, and validates text columns for the vector pipeline.

WINDOWS-SAFE: Zero Python UDFs — uses only pure Spark SQL / JVM operations.
  F.udf() launches a Python worker process which crashes on Windows local mode
  with: "OSError: [WinError 10038]" / "Python worker exited unexpectedly"
  Fix: replaced UDF with F.split(), F.array_except(), F.expr(filter), F.size()
  These run entirely on the JVM — no socket, no Python worker, no crash.

PROCESSING PIPELINE per column (all pure Spark SQL):
  1. Remove HTML tags        → regexp_replace('<p>vest</p>', '<[^>]+>', ' ')
  2. Lowercase               → lower('Mountain VEST') = 'mountain vest'
  3. Remove non-alpha chars  → regexp_replace('vest!', '[^a-z\\s]', ' ')
  4. Normalize spaces        → regexp_replace('vest  best', '\\s+', ' ')
  5. Trim edges              → trim(' vest best ') = 'vest best'
  6. Null if empty           → null when length < 1
  7. Split into token array  → split('vest best', ' ') = ['vest', 'best']
  8. Remove empty strings    → array_remove(['vest', '', 'best'], '') = ['vest','best']
  9. Remove stop words       → array_except(tokens, ['a','the','is',...])  ← JVM literal
 10. Remove 1-char tokens    → filter(tokens, x -> length(x) > 1)          ← Spark expr
 11. Count tokens            → size(tokens_array)
 12. Validate                → is_valid = 1 if count >= min_tokens else 0

OUTPUT COLUMNS per input column:
  {col}_clean        : cleaned text string
  {col}_tokens       : array<string> of meaningful tokens
  {col}_token_count  : integer count of tokens
  {col}_is_valid     : 1 if token_count >= min_tokens, 0 otherwise

VERIFIED DATA (products.csv):
  994 product descriptions  → ~943 valid (94.9%), avg 5.6 tokens
  994 product names         → ~510 valid (51.3%), avg 2.4 tokens
"""

from pyspark.sql import DataFrame
import pyspark.sql.functions as F

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


# ── Stop words — common English words that add no ML signal ──────────────────
# These will be removed from tokens using Spark's array_except (pure JVM, no UDF)
_STOP_WORDS = [
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "was", "are", "were", "be",
    "been", "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "shall", "can", "this",
    "that", "these", "those", "it", "its", "i", "my", "me", "we", "our",
    "you", "your", "he", "she", "his", "her", "they", "their", "what",
    "which", "who", "whom", "how", "when", "where", "why", "all", "any",
    "both", "each", "few", "more", "most", "other", "some", "such", "no",
    "not", "only", "same", "so", "than", "too", "very", "just", "also"
]

# ── Hardcoded defaults ────────────────────────────────────────────────────────
_DEFAULT_COLUMNS          = ["product_description", "product_name"]
_DEFAULT_MIN_TOKENS       = 3
_DEFAULT_REMOVE_STOPWORDS = True


@FeatureRegistry.register("text_tokenizer_validator")
class TextTokenizerValidator(FeatureBaseStage):
    """
    Cleans, tokenizes, and validates text columns using pure Spark SQL.
    No Python UDFs — Windows-safe, no Python worker socket crashes.

    Output per input column:
      {col}_clean       : cleaned string (ready for embedding)
      {col}_tokens      : array<string> of meaningful tokens
      {col}_token_count : integer count of tokens
      {col}_is_valid    : 1 if token_count >= min_tokens, else 0

    YAML params (all optional — hardcoded defaults apply):
      columns          : list of text column names  (default: see _DEFAULT_COLUMNS)
      min_tokens       : minimum valid token count  (default: 3)
      remove_stopwords : remove common stop words   (default: true)
    """

    def process(self, df: DataFrame) -> DataFrame:

        # ── Params with or-fallback ────────────────────────────────────────────
        columns          = self.get_param("columns")         or _DEFAULT_COLUMNS
        min_tokens       = int(self.get_param("min_tokens")  or _DEFAULT_MIN_TOKENS)
        _rs              = self.get_param("remove_stopwords")
        remove_stopwords = _rs if _rs is not None else _DEFAULT_REMOVE_STOPWORDS

        if not columns:
            self.log_warning("TextTokenizerValidator: no columns configured — skipping.")
            return df

        # Only process string columns that exist in df
        string_types = {"string", "str"}
        existing = [
            c for c in columns
            if c in df.columns and dict(df.dtypes).get(c) in string_types
        ]
        skipped = [c for c in columns if c not in df.columns]

        if skipped:
            self.log_warning(f"  TextTokenizerValidator: columns not in df: {skipped}")

        if not existing:
            self.log_warning("TextTokenizerValidator: no valid string columns — skipping.")
            return df

        self.log_info(
            f"TextTokenizerValidator: processing {len(existing)} columns "
            f"(min_tokens={min_tokens}, remove_stopwords={remove_stopwords}): {existing}"
        )

        # ── Build stop-word Spark array ONCE (pure JVM literal, no UDF) ───────
        # F.array(*[F.lit(w) for w in _STOP_WORDS]) creates a JVM array literal
        # array_except(tokens, stop_array) filters entirely on JVM — no Python worker
        stop_array = F.array(*[F.lit(w) for w in _STOP_WORDS])

        try:
            for col in existing:
                clean_col  = f"{col}_clean"
                tokens_col = f"{col}_tokens"
                count_col  = f"{col}_token_count"
                valid_col  = f"{col}_is_valid"

                # ── STEP 1-5: Clean text (pure Spark SQL, all JVM) ─────────────
                cleaned = F.col(col)
                cleaned = F.regexp_replace(cleaned, r'<[^>]+>', ' ')   # strip HTML
                cleaned = F.lower(cleaned)                              # lowercase
                cleaned = F.regexp_replace(cleaned, r'[^a-z\s]', ' ')  # non-alpha → space
                cleaned = F.regexp_replace(cleaned, r'\s+', ' ')        # multi-space → single
                cleaned = F.trim(cleaned)                               # strip edges

                # ── STEP 6: Null if empty after cleaning ──────────────────────
                df = df.withColumn(
                    clean_col,
                    F.when(F.length(cleaned) > 0, cleaned).otherwise(F.lit(None))
                )

                # ── STEP 7: Split into token array ────────────────────────────
                # F.split(col, pattern) → array<string>  — pure JVM
                df = df.withColumn(
                    tokens_col,
                    F.split(F.col(clean_col), r" ")
                )

                # ── STEP 8: Remove empty strings from array ───────────────────
                # Happens when clean_col was null → split produces [""]
                df = df.withColumn(
                    tokens_col,
                    F.when(
                        F.col(clean_col).isNull(),
                        F.array().cast("array<string>")    # empty array for nulls
                    ).otherwise(
                        F.array_remove(F.col(tokens_col), "")
                    )
                )

                # ── STEP 9: Remove stop words (pure JVM, no UDF) ─────────────
                # array_except(a, b) returns elements in a that are NOT in b
                # Both a and b are JVM arrays — no Python worker spawned
                if remove_stopwords:
                    df = df.withColumn(
                        tokens_col,
                        F.array_except(F.col(tokens_col), stop_array)
                    )

                # ── STEP 10: Remove single-character tokens ───────────────────
                # F.expr with Spark SQL lambda — runs on JVM, no Python worker
                # filter(array, x -> length(x) > 1) keeps only words ≥ 2 chars
                df = df.withColumn(
                    tokens_col,
                    F.expr(f"filter(`{tokens_col}`, x -> length(x) > 1)")
                )

                # ── STEP 11: Count tokens ─────────────────────────────────────
                # F.size(array) → integer  — pure JVM
                df = df.withColumn(count_col, F.size(F.col(tokens_col)))

                # ── STEP 12: Validation flag ──────────────────────────────────
                # is_valid = 1 if token_count >= min_tokens, else 0
                df = df.withColumn(
                    valid_col,
                    F.when(F.col(count_col) >= min_tokens, F.lit(1)).otherwise(F.lit(0))
                )

                self.log_info(
                    f"  ✅ '{col}' → "
                    f"'{clean_col}', '{tokens_col}', '{count_col}', '{valid_col}'"
                )

            # ── Summary stats logged after all columns processed ───────────────
            for col in existing:
                valid_col = f"{col}_is_valid"
                count_col = f"{col}_token_count"
                if valid_col in df.columns:
                    stats = df.agg(
                        F.count("*").alias("total"),
                        F.sum(F.col(valid_col)).alias("valid"),
                        F.avg(F.col(count_col)).alias("avg_tokens"),
                        F.max(F.col(count_col)).alias("max_tokens"),
                    ).collect()[0]
                    total      = stats["total"]
                    valid      = int(stats["valid"] or 0)
                    avg_tokens = stats["avg_tokens"] or 0
                    max_tokens = stats["max_tokens"] or 0
                    self.log_info(
                        f"  📊 '{col}': {valid}/{total} valid "
                        f"({100*valid/total:.1f}%) | "
                        f"avg tokens={avg_tokens:.1f} | "
                        f"max tokens={max_tokens}"
                    )

            return df

        except Exception as e:
            self.log_error(f"TextTokenizerValidator failed: {str(e)}")
            raise