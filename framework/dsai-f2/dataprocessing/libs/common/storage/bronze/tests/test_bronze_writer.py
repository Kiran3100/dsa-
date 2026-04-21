import unittest
import shutil
import tempfile
import os
import sys

# Add libs/ to path so 'from common.xxx' imports resolve correctly
current_dir = os.path.dirname(os.path.abspath(__file__))
libs_dir = os.path.abspath(os.path.join(current_dir, "../../../../"))  # libs/
sys.path.append(libs_dir)

from common.engine.implementations.spark.spark_engine import SparkEngine
from common.storage.bronze.bronze_writer import BronzeDeltaWriter
from pyspark.sql.types import StructType, StructField, IntegerType, StringType

# Explicit schema avoids Python-based schema inference, which triggers pickling
# and causes a RecursionError in Spark 3.5.0 + delta-spark 3.0.0
_SCHEMA = StructType([
    StructField("id", IntegerType(), True),
    StructField("value", StringType(), True)
])


class TestBronzeDeltaWriter(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Initialize Spark Engine once for all tests."""
        cls.engine = SparkEngine()  # Uses default config (local[*])
        cls.engine.initialize()
        cls.spark = cls.engine._session

    @classmethod
    def tearDownClass(cls):
        """Stop Spark Engine."""
        if cls.engine:
            cls.engine.stop()

    def setUp(self):
        """Create a temp directory for each test."""
        self.test_dir = tempfile.mkdtemp()
        self.writer = BronzeDeltaWriter()

    def tearDown(self):
        """Clean up temp directory."""
        # shutil.rmtree(self.test_dir)

    def test_bronze_write_adds_timestamp(self):
        """Test that arrival_timestamp is automatically added."""
        df = self.spark.createDataFrame([(1, "test")], schema=_SCHEMA)

        target_path = os.path.join(self.test_dir, "bronze_table")
        print("\nStored at:", target_path)
        self.writer.write(df, path=target_path)

        result_df = self.spark.read.format("delta").load(target_path)

        # ---- Show what was actually written (arrival_timestamp visible here) ----
        print("\n[test_bronze_write_adds_timestamp] Written Delta row:")
        result_df.show(truncate=False)
        result_df.printSchema()

        self.assertIn("arrival_timestamp", result_df.columns)
        self.assertEqual(result_df.count(), 1)
        self.assertEqual(result_df.first()["value"], "test")

    def test_metadata_enrichment(self):
        """Test that user-provided metadata is added as columns."""
        df = self.spark.createDataFrame([(2, "meta_test")], schema=_SCHEMA)

        target_path = os.path.join(self.test_dir, "bronze_meta")
        metadata = {
            "source_system": "kafka_main",
            "batch_id": "batch_001"
        }
        self.writer.write(df, metadata=metadata, path=target_path)

        result_df = self.spark.read.format("delta").load(target_path)

        # ---- arrival_timestamp + metadata columns are visible AFTER the write ----
        print("\n[test_metadata_enrichment] Written Delta row (with all injected columns):")
        result_df.show(truncate=False)
        result_df.printSchema()
        # --------------------------------------------------------------------------

        self.assertIn("source_system", result_df.columns)
        self.assertIn("batch_id", result_df.columns)
        self.assertEqual(result_df.first()["source_system"], "kafka_main")

    def test_append_behavior(self):
        """Test that subsequent writes append data (Bronze Standard)."""
        target_path = os.path.join(self.test_dir, "bronze_append")

        df1 = self.spark.createDataFrame([(1, "A")], schema=_SCHEMA)
        self.writer.write(df1, path=target_path)

        df2 = self.spark.createDataFrame([(2, "B")], schema=_SCHEMA)
        self.writer.write(df2, path=target_path)

        result_df = self.spark.read.format("delta").load(target_path)

        # ---- Both rows with their individual arrival_timestamps ----
        print("\n[test_append_behavior] Both appended rows (each has its own arrival_timestamp):")
        result_df.orderBy("id").show(truncate=False)
        # ------------------------------------------------------------

        self.assertEqual(result_df.count(), 2)


if __name__ == "__main__":
    unittest.main()
