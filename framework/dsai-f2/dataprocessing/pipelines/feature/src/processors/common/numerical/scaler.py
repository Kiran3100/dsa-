"""
Numerical Scaler — Optimized Version (Production Ready)

Key Improvements:
────────────────────────────────────
✅ Vectorized scaling (ALL columns at once)
✅ Only ONE Spark ML fit() call (huge performance gain)
✅ No checkpoint() → avoids disk + JVM overhead
✅ No per-column loop → prevents DAG explosion
✅ No cache() + count() → avoids memory pressure
✅ Stable for large datasets

Supported methods:
    minmax   → scales to [0, 1]
    standard → zero mean, unit variance
    robust   → robust scaling (median/IQR)
"""

import os
import json

from pyspark.sql import DataFrame
import pyspark.sql.functions as F
from pyspark.ml.functions import vector_to_array

from pyspark.ml.feature import (
    MinMaxScaler,
    StandardScaler,
    RobustScaler,
    VectorAssembler
)

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("scaler")
class NumericalScaler(FeatureBaseStage):
    """
    Optimized Numerical Scaler using vectorized Spark ML pipeline.

    Output:
        Adds new columns: {col}_scaled
        Keeps original columns intact
    """

    def process(self, df: DataFrame) -> DataFrame:

        routing = getattr(self.context, "column_routing", {})
        columns = self.get_param("columns") or routing.get("numerical", [])
        method = self.get_param("method", "minmax")
        artifacts_path = self.get_param("artifacts_path", "artifacts/scalers")

        if not columns:
            self.log_warning("Scaler: No columns provided — skipping.")
            return df

        # Filter valid numeric columns
        numeric_types = {
            "double", "float", "int", "bigint", "long", "short", "decimal"
        }

        cols = [
            c for c in columns
            if c in df.columns and dict(df.dtypes).get(c, "").lower() in numeric_types
        ]

        if not cols:
            self.log_warning("Scaler: No valid numeric columns found — skipping.")
            return df

        self.log_info(f"Scaling {len(cols)} columns using [{method}]")

        # ─────────────────────────────────────────────────────────────
        # STEP 1: Assemble ALL columns into ONE vector
        # ─────────────────────────────────────────────────────────────
        assembler = VectorAssembler(
            inputCols=cols,
            outputCol="features_vec",
            handleInvalid="skip"
        )

        df_vec = assembler.transform(df)

        # ─────────────────────────────────────────────────────────────
        # STEP 2: Choose scaler
        # ─────────────────────────────────────────────────────────────
        if method == "minmax":
            scaler = MinMaxScaler(
                inputCol="features_vec",
                outputCol="scaled_vec"
            )

        elif method == "standard":
            scaler = StandardScaler(
                inputCol="features_vec",
                outputCol="scaled_vec",
                withMean=True,
                withStd=True
            )

        elif method == "robust":
            scaler = RobustScaler(
                inputCol="features_vec",
                outputCol="scaled_vec"
            )

        else:
            self.log_warning(f"Unknown scaling method '{method}' — skipping.")
            return df

        # ─────────────────────────────────────────────────────────────
        # STEP 3: FIT ONCE (CRITICAL FIX)
        # ─────────────────────────────────────────────────────────────
        self.log_info("Fitting scaler model (single pass)...")
        model = scaler.fit(df_vec)

        df_scaled = model.transform(df_vec)

        # ─────────────────────────────────────────────────────────────
        # STEP 4: Extract scaled values back to columns
        # ─────────────────────────────────────────────────────────────
        df_scaled = df_scaled.withColumn(
            "scaled_array",
            vector_to_array(F.col("scaled_vec"))
        )
        for i, col in enumerate(cols):
            df_scaled = df_scaled.withColumn(
                f"{col}_scaled",
                F.col("scaled_array")[i]
            )

        # ─────────────────────────────────────────────────────────────
        # STEP 5: Save artifacts (optional, lightweight)
        # ─────────────────────────────────────────────────────────────
        try:
            os.makedirs(artifacts_path, exist_ok=True)

            if method == "minmax":
                min_vals = model.originalMin.toArray().tolist()
                max_vals = model.originalMax.toArray().tolist()

                for i, col in enumerate(cols):
                    self._save_artifact(
                        col,
                        method,
                        artifacts_path,
                        {
                            "min": min_vals[i],
                            "max": max_vals[i]
                        }
                    )

            elif method == "standard":
                mean_vals = model.mean.toArray().tolist()
                std_vals = model.std.toArray().tolist()

                for i, col in enumerate(cols):
                    self._save_artifact(
                        col,
                        method,
                        artifacts_path,
                        {
                            "mean": mean_vals[i],
                            "std": std_vals[i]
                        }
                    )

            elif method == "robust":
                for col in cols:
                    self._save_artifact(
                        col,
                        method,
                        artifacts_path,
                        {"method": "robust"}
                    )

        except Exception as e:
            self.log_warning(f"Artifact saving failed: {str(e)}")

        # ─────────────────────────────────────────────────────────────
        # STEP 6: Cleanup temp columns
        # ─────────────────────────────────────────────────────────────
        df_scaled = df_scaled.drop("features_vec", "scaled_vec", "scaled_array")

        self.log_info("Scaling completed successfully")

        return df_scaled

    # ─────────────────────────────────────────────────────────────
    # Artifact Saver
    # ─────────────────────────────────────────────────────────────
    def _save_artifact(self, col, method, artifacts_path, params):
        try:
            artifact = {
                "column": col,
                "scaler_type": method,
                "params": params
            }

            file_path = os.path.join(
                artifacts_path,
                f"{col}_scaler.json"
            )

            with open(file_path, "w") as f:
                json.dump(artifact, f, indent=2)

        except Exception as e:
            self.log_warning(f"Failed to save artifact for {col}: {str(e)}")