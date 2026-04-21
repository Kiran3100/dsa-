"""
Text Vectorizer — Task 4
=========================
Converts cleaned text columns into TF-IDF numerical vectors.
Saves fitted IDF model to disk for online serving reuse.

PIPELINE per column:
  text → Tokenizer → StopWordsRemover → HashingTF → IDF → vector column

WHY TF-IDF:
  TF  (Term Frequency): how often a word appears in this document
  IDF (Inverse Document Frequency): penalizes common words across all docs
  TF-IDF = important words for THIS document but rare across all docs
  e.g. "leather" scores high for a belt description but "the" scores near 0

Output column: {col}_tfidf  (SparseVector — dense numerical representation)
Saved model: artifacts/text/{col}_tfidf_model (reuse for online serving)

FIX APPLIED:
  1. All get_param() calls use "or" fallback pattern
  2. Windows-safe model path (forward slashes → os.path.join)
  3. Added fallback if model save fails (non-fatal on Windows local mode)

YAML config example:
    - name: text_vectorizer
      type: text_vectorizer

text_vectorizer:
  columns: ["product_description_clean", "product_name_clean"]
  num_features: 500
  artifacts_path: "artifacts/text"
"""

import os
from pyspark.sql import DataFrame
from pyspark.ml.feature import Tokenizer, HashingTF, IDF, StopWordsRemover
from pyspark.ml import Pipeline

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


_DEFAULT_NUM_FEATURES   = 500
_DEFAULT_ARTIFACTS_PATH = "artifacts/text"


@FeatureRegistry.register("text_vectorizer")
class TextVectorizer(FeatureBaseStage):
    """
    TF-IDF vectorization for cleaned text columns.
    Output columns: {col}_tfidf (SparseVector)
    Saves fitted IDF model to artifacts_path for online serving.
    """

    def process(self, df: DataFrame) -> DataFrame:

        # "or" fallback pattern
        columns        = self.get_param("columns")        or []
        num_features   = int(self.get_param("num_features")   or _DEFAULT_NUM_FEATURES)
        artifacts_path = self.get_param("artifacts_path") or _DEFAULT_ARTIFACTS_PATH

        # Auto-detect cleaned text columns from TextCleaner output if none specified
        if not columns:
            columns = [c for c in df.columns if c.endswith("_clean")]

        if not columns:
            self.log_warning("TextVectorizer: no text columns found — skipping.")
            return df

        existing = [c for c in columns if c in df.columns]
        if not existing:
            self.log_warning("TextVectorizer: none of the columns exist — skipping.")
            return df

        # Ensure artifacts directory exists (use os.makedirs for Windows safety)
        try:
            os.makedirs(artifacts_path, exist_ok=True)
        except Exception as dir_err:
            self.log_warning(f"  Could not create artifacts dir: {dir_err}")

        self.log_info(
            f"TextVectorizer: TF-IDF vectorizing {len(existing)} columns "
            f"(num_features={num_features}): {existing}"
        )

        try:
            for col in existing:
                tokens_col   = f"{col}_tokens"
                filtered_col = f"{col}_filtered"
                tf_col       = f"{col}_tf"
                tfidf_col    = f"{col}_tfidf"

                # Step 1: Tokenize — splits on whitespace into word array
                tokenizer = Tokenizer(inputCol=col, outputCol=tokens_col)

                # Step 2: Remove common stop words (the, a, is, etc.)
                remover = StopWordsRemover(
                    inputCol=tokens_col,
                    outputCol=filtered_col
                )

                # Step 3: Term Frequency hashing into sparse vector
                hashing_tf = HashingTF(
                    inputCol=filtered_col,
                    outputCol=tf_col,
                    numFeatures=num_features
                )

                # Step 4: IDF — downweights common words across all documents
                idf = IDF(inputCol=tf_col, outputCol=tfidf_col, minDocFreq=2)

                # Build and fit pipeline
                pipeline = Pipeline(stages=[tokenizer, remover, hashing_tf, idf])
                model    = pipeline.fit(df)
                df       = model.transform(df)

                # Drop intermediate columns (keep only final tfidf vector)
                df = df.drop(tokens_col, filtered_col, tf_col)

                # Save fitted model for online serving (non-fatal if save fails on Windows)
                model_path = os.path.join(artifacts_path, f"{col}_tfidf_model")
                try:
                    model.write().overwrite().save(model_path)
                    self.log_info(
                        f"  ✅ '{col}' → '{tfidf_col}' | model saved: {model_path}"
                    )
                except Exception as save_err:
                    self.log_warning(
                        f"  ✅ '{col}' → '{tfidf_col}' | "
                        f"model save failed (non-fatal): {save_err}"
                    )

            return df

        except Exception as e:
            self.log_error(f"TextVectorizer failed: {str(e)}")
            raise