"""
Label Encoder — Task 3

Converts categorical string columns to ordinal integers.
Useful for tree-based models (XGBoost, Random Forest) that
accept integer-encoded categories directly.

Uses Spark MLlib StringIndexer under the hood.
Saves label→index mapping as JSON for online serving.

YAML config example:
    - name: "label_encoder"
      type: "label_encoder"
      params:
        columns: ["ai_strategy", "pricing_strategy", "pricing_reason"]
        artifacts_path: "artifacts/encoders"
        drop_original: false
"""

import os
import json
from pyspark.sql import DataFrame
from pyspark.ml.feature import StringIndexer

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("label_encoder")
class LabelEncoder(FeatureBaseStage):
    """
    Converts string categories → integer indices using StringIndexer.
    Output columns: {col}_label (original optionally kept).
    Saves label→index mapping as JSON for online serving.
    """

    def process(self, df: DataFrame) -> DataFrame:

        routing       = getattr(self.context, "column_routing", {})
        columns       = (
            self.get_param("columns")
            or routing.get("categorical", [])
        )
        artifacts_path = self.get_param("artifacts_path", "artifacts/encoders")
        drop_original  = self.get_param("drop_original", False)

        if not columns:
            self.log_warning("LabelEncoder: no columns found — skipping.")
            return df

        existing = [c for c in columns if c in df.columns]

        if not existing:
            self.log_warning("LabelEncoder: none of the columns exist — skipping.")
            return df

        self.log_info(
            f"Label encoding {len(existing)} columns: {existing}"
        )

        try:
            for col in existing:
                output_col = f"{col}_label"

                indexer = StringIndexer(
                    inputCol=col,
                    outputCol=output_col,
                    handleInvalid="keep",
                    stringOrderType="frequencyDesc"  # most frequent = index 0
                )

                model = indexer.fit(df)
                df    = model.transform(df)

                # Save label → index mapping
                self._save_artifact(
                    col, model.labels, artifacts_path
                )

                if drop_original:
                    df = df.drop(col)

                self.log_info(
                    f"  ✅ '{col}' → '{output_col}' "
                    f"| {len(model.labels)} labels"
                )

            self.log_info(f"✅ Label encoding complete for: {existing}")
            return df

        except Exception as e:
            self.log_error(f"LabelEncoder failed: {str(e)}")
            raise

    def _save_artifact(
        self,
        col: str,
        labels: list,
        artifacts_path: str
    ):
        """Save label → index mapping as JSON for online serving."""
        try:
            os.makedirs(artifacts_path, exist_ok=True)

            # labels list is ordered: index 0 = labels[0]
            label_map = {label: idx for idx, label in enumerate(labels)}

            artifact = {
                "column":    col,
                "type":      "label_encoder",
                "label_map": label_map
            }

            file_path = os.path.join(artifacts_path, f"{col}_label.json")
            with open(file_path, "w") as f:
                json.dump(artifact, f, indent=2)

            self.log_info(f"  💾 Artifact saved: {file_path}")

        except Exception as e:
            self.log_warning(f"  Could not save artifact for '{col}': {str(e)}")