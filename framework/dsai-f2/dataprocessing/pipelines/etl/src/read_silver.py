#  s3a://silver/bad_records/orders
import os
import sys
from pathlib import Path

sys.setrecursionlimit(10000)

# Windows Hadoop setup
if os.name == "nt":
    base_dir = Path(__file__).resolve().parents[3]
    hadoop_dir = base_dir / "hadoop"

    os.environ["HADOOP_HOME"] = str(hadoop_dir)
    os.environ["PATH"] += ";" + str(hadoop_dir / "bin")
    os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

    print("Using HADOOP_HOME:", os.environ["HADOOP_HOME"])

from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("SilverExplorer") \
    .config("spark.jars.packages",
            "io.delta:delta-spark_2.12:3.1.0,"
            "org.apache.hadoop:hadoop-aws:3.3.4,"
            "com.amazonaws:aws-java-sdk-bundle:1.12.262") \
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension") \
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog") \
    .config("spark.hadoop.fs.s3a.endpoint", "http://localhost:9878") \
    .config("spark.hadoop.fs.s3a.access.key", "ozone_access") \
    .config("spark.hadoop.fs.s3a.secret.key", "ozone_secret") \
    .config("spark.hadoop.fs.s3a.path.style.access", "true") \
    .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem") \
    .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false") \
    .config("spark.hadoop.fs.s3a.multiobjectdelete.enable", "false") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

print("\n" + "="*60)
print("🥈 SILVER LAYER — s3a://silver/features/competitor_pricing")
print("="*60)

df = spark.read.format("delta").load("s3a://silver/features/demand_signals")
# br=spark.read.format("delta").load("s3a://silver/bad_records/sku_clean")



print(f"\n📊 Total rows clean records : {df.count()}")
print(f"📋 Schema clean records   : {df.schema.simpleString()}\n")
# print(f"\n📊 Total rows bad records : {br.count()}")
# print(f"📋 Schema bad records     : {br.schema.simpleString()}\n")

df.show(20, truncate=False)
# br.show(20, truncate=False)

print("\n📜 Delta History:")

from delta.tables import DeltaTable

dt = DeltaTable.forPath(spark, "s3a://silver/features/demand_signals")
# bd=DeltaTable.forPath(spark,"s3a://silver/bad_records/sku_clean")

dt.history() \
  .select("version","timestamp","operation") \
  .show(10, truncate=False)

# bd.history() \
#   .select("version","timestamp","operation") \
#   .show(10, truncate=False)

df.select("ingestion_date") \
  .distinct() \
  .orderBy("ingestion_date") \
  .show()

spark.stop()