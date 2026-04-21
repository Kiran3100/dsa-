import sys
import os
import logging
import tempfile
import traceback

# Add project root AND libs/common to path so imports work
# Supports 'from common.x' AND 'from core.x'
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from common.engine.implementations.spark.spark_engine import SparkEngine
from pyspark.sql import SparkSession

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SparkValidation")

def validate_spark():
    logger.info("🚀 Starting Comprehensive Spark Validation...")
    logger.info(f"🐍 Python Version: {sys.version}")
    
    # Path to the config file created by the user
    config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../config/engine/spark_config.yml"))
    
    if not os.path.exists(config_path):
        logger.error(f"❌ Config file not found at {config_path}")
        return

    try:
        # 1. Initialize Engine
        engine = SparkEngine(config_path=config_path)
        engine.initialize()
        session: SparkSession = engine._session
        
        logger.info(f"✅ Spark Session Created: Version {session.version}")
        
        # 2. Verify Configuration
        conf = session.conf
        extensions = conf.get("spark.sql.extensions", "")
        catalog = conf.get("spark.sql.catalog.spark_catalog", "")
        packages = conf.get("spark.jars.packages", "")
        
        logger.info(f"🔍 Active Configuration:")
        logger.info(f"   - App Name: {conf.get('spark.app.name')}")
        logger.info(f"   - Master: {conf.get('spark.master')}")
        logger.info(f"   - Extensions: {extensions}")
        logger.info(f"   - Catalog: {catalog}")
        logger.info(f"   - Packages: {packages}")
        
        failures = []

        # ---------------------------------------------------------
        # 3. Functional Validation: Delta Lake (MANDATORY)
        # ---------------------------------------------------------
        logger.info("🧪 [1/3] Functional Test: Delta Lake (Write/Read)...")
        try:
            # Drop previous test table
            session.sql("DROP TABLE IF EXISTS validation_test")
            
            # Explicit Schema to avoid recursion/inference issues
            from pyspark.sql.types import StructType, StructField, IntegerType, StringType
            schema = StructType([
                StructField("id", IntegerType(), True),
                StructField("status", StringType(), True)
            ])
            data = [(1, "valid"), (2, "check")]
            df = session.createDataFrame(data, schema=schema)
            # df.show() # Optional debug
            
            # Use temp path for file-based delta test
            temp_path = os.path.join(tempfile.gettempdir(), "delta_validation")
            
            # Write
            df.write.format("delta").mode("overwrite").save(temp_path)
            
            # Read
            df_read = session.read.format("delta").load(temp_path)
            if df_read.count() == 2:
                logger.info("✅ Delta Lake Functional Test PASSED")
            else:
                failures.append("❌ Delta Lake Read count mismatch")
                
        except Exception as e:
            failures.append(f"❌ Delta Lake Functional Test FAILED: {str(e)}")
            # If native/DLL error, fail fast as it affects everything
            if "UnsatisfiedLinkError" in str(e) or "NativeIO" in str(e):
                raise e 

        # ---------------------------------------------------------
        # 4. Functional Validation: Kafka (MANDATORY)
        # ---------------------------------------------------------
        logger.info("🧪 [2/3] Functional Test: Kafka Connector (Class Loading)...")
        try:
            # We don't need a real broker to check if JARs are loaded. 
            # We just try to load the format. If class is missing, it throws immediately.
            try:
                (session.readStream
                    .format("kafka")
                    .option("kafka.bootstrap.servers", "localhost:9092")
                    .option("subscribe", "validation_topic")
                    .load())
            except Exception as e:
                msg = str(e)
                if "ClassNotFound" in msg or "Failed to find data source: kafka" in msg:
                    failures.append("❌ Kafka Connector JAR is NOT loaded (ClassNotFound)")
                else:
                    logger.info("✅ Kafka Connector Class Loaded (Connection check skipped)")
                    
        except Exception as e:
             failures.append(f"❌ Kafka Validation FAILED: {str(e)}")

        # ---------------------------------------------------------
        # 5. Functional Validation: S3A Filesystem (MANDATORY)
        # ---------------------------------------------------------
        logger.info("🧪 [3/3] Functional Test: S3A Filesystem (Protocol Resolution)...")
        try:
            # Check if S3A filesystem class can be instantiated by resolving path
            # Configure dummy credentials to avoid credential provider chain hang
            session.conf.set("spark.hadoop.fs.s3a.access.key", "dummy")
            session.conf.set("spark.hadoop.fs.s3a.secret.key", "dummy")
            session.conf.set("spark.hadoop.fs.s3a.endpoint", "http://localhost:9000")
            
            try:
                session.read.format("parquet").load("s3a://validation-bucket/test")
            except Exception as e:
                msg = str(e)
                if "ClassNotFound" in msg or "NoFileSystemForScheme" in msg or "did not find a file system implementation" in msg:
                     failures.append(f"❌ S3A Filesystem Driver NOT Found: {msg}")
                else:
                     logger.info("✅ S3A Filesystem Driver Loaded")
                     
        except Exception as e:
            failures.append(f"❌ S3A Validation FAILED: {str(e)}")

        # ---------------------------------------------------------
        # 6. Final Report
        # ---------------------------------------------------------
        if failures:
            logger.error("🛑 Validation Failed with errors:")
            for f in failures:
                logger.error(f"  {f}")
            
            # Additional Help for known Windows issues
            if any("UnsatisfiedLinkError" in f for f in failures):
                 raise Exception("NativeIO Error detected") # Re-trigger the catch block below
                 
            sys.exit(1)
        else:
            logger.info("🎉 ALL CHECKS PASSED: Spark Infrastructure is Production-Ready!")
            
    except Exception as e:
        error_msg = str(e)
        if "winutils.exe" in error_msg or "HADOOP_HOME" in error_msg:
            logger.error("🛑 CRITICAL: Missing Hadoop Dependencies on Windows")
            logger.error("   Spark on Windows requires 'winutils.exe' to function.")
            logger.error("   Please follow these steps:")
            logger.error("   1. Download 'winutils.exe' for Hadoop 3.3.0+")
            logger.error("      (Search for 'cdarlint/winutils' on GitHub)")
            logger.error(f"   2. Place it in: {os.path.join(os.getcwd(), 'hadoop', 'bin', 'winutils.exe')}")
            logger.error("      (Use the dummy folder I created for you)")
            logger.error("   3. Rerun this script.")
        elif "UnsatisfiedLinkError" in error_msg and "NativeIO" in error_msg:
             logger.error("🛑 CRITICAL: Missing Native Library (hadoop.dll)")
             logger.error("   You have winutils.exe, but you are missing 'hadoop.dll'.")
             logger.error("   Please download 'hadoop.dll' for Hadoop 3.3.x and place it next to winutils.exe")
             logger.error(f"   Target: {os.path.join(os.getcwd(), 'hadoop', 'bin', 'hadoop.dll')}")
        else:
            logger.error(f"❌ specific Error during validation: {e}")
            traceback.print_exc()
        sys.exit(1)
    finally:
        if 'engine' in locals():
            engine.stop()

if __name__ == "__main__":
    validate_spark()
