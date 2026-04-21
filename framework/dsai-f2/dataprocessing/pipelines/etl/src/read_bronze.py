# read_bronze.py
import os, sys
from pyspark.sql import functions as F
from pathlib import Path

sys.setrecursionlimit(10000)

if os.name == 'nt':
    base_dir = Path(__file__).resolve().parents[3]
    hadoop_dir = base_dir / "hadoop"

    os.environ["HADOOP_HOME"] = str(hadoop_dir)
    os.environ["PATH"] += ";" + str(hadoop_dir / "bin")
    os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

    print("Using HADOOP_HOME:", os.environ["HADOOP_HOME"])

from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("BronzeExplorer") \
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
print("📦 BRONZE LAYER — s3a://bronze/competitor")
print("="*60)

df = spark.read.format("delta").load("s3a://bronze/competitor")
df.select(F.explode("results").alias("item")).select("item.summary").printSchema()

print(f"\n📊 Total rows : {df.count()}")
print(f"📋 Schema     : {df.schema.simpleString()}\n")

df.show(20, truncate=False)

print("\n📜 Delta History (audit trail):")

from delta.tables import DeltaTable

dt = DeltaTable.forPath(spark, "s3a://bronze/competitor")

dt.history() \
  .select("version","timestamp","operation","operationParameters") \
  .show(10, truncate=False)

# old_df = spark.read \
#     .format("delta") \
#     .option("versionAsOf", 0) \
#     .load("s3a://bronze/orders")

# print("📊 Rows in version 0:", old_df.count())

# old_df.show(20, truncate=False)

print("\n📁 Partitions:")

df.select("ingestion_date") \
  .distinct() \
  .orderBy("ingestion_date") \
  .show()

spark.stop()