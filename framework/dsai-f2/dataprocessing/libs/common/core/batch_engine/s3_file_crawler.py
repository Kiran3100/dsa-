from typing import List, Dict, Optional, Any
from pyspark.sql import SparkSession, DataFrame
from datetime import datetime
from common.core.interfaces.connection_factory import ConnectionFactory
from common.core.interfaces.job_context import JobContext
import logging

logger = logging.getLogger(__name__)


class FileMetadata:
    """
    Represents metadata for a discovered file in object storage.
    """
    def __init__(
        self,
        path: str,
        size: int,
        modification_time: datetime,
        file_type: str
    ):
        self.path = path
        self.size = size
        self.modification_time = modification_time
        self.file_type = file_type
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "size": self.size,
            "modification_time": self.modification_time.isoformat(),
            "file_type": self.file_type
        }


class S3OzoneFileCrawler:
    """
    Automated file discovery in S3/Ozone Object Storage Landing Zone.
    Discovers new files based on patterns, timestamps, and metadata.
    """

    def __init__(
        self,
        spark: SparkSession,
        connection_name: str,
        base_path: str,
        file_patterns: Optional[List[str]] = None,
        recursive: bool = True
    ):
        """
        Initialize the file crawler.
        
        Args:
            spark: Active Spark session
            connection_name: Name of S3A connection in config
            base_path: Base S3/Ozone path (e.g., s3a://bucket/landing-zone/)
            file_patterns: List of file patterns to match (e.g., ['*.csv', '*.json'])
            recursive: Whether to search subdirectories
        """
        self.spark = spark
        self.connection_name = connection_name
        self.base_path = base_path.rstrip('/')
        self.file_patterns = file_patterns or ['*']
        self.recursive = recursive
        
        # Create S3A connection via factory
        self.connection = ConnectionFactory.create(connection_name)
        
    def discover_files(
        self,
        context: JobContext,
        since: Optional[datetime] = None,
        file_type_filter: Optional[List[str]] = None
    ) -> List[FileMetadata]:
        """
        Discover files in the landing zone.
        
        Args:
            context: Job execution context
            since: Only return files modified after this timestamp
            file_type_filter: List of file extensions to filter (e.g., ['.csv', '.json'])
            
        Returns:
            List of FileMetadata objects
        """
        logger.info(
            f"[{context.batch_id}] Starting file discovery in {self.base_path}"
        )
        
        # Configure S3A connection
        self.connection.connect(self.spark)
        
        discovered_files = []
        
        try:
            # Use Spark to list files
            hadoop_conf = self.spark.sparkContext._jsc.hadoopConfiguration()
            fs = self.spark.sparkContext._jvm.org.apache.hadoop.fs.FileSystem.get(
                self.spark.sparkContext._jvm.java.net.URI(self.base_path),
                hadoop_conf
            )
            
            path = self.spark.sparkContext._jvm.org.apache.hadoop.fs.Path(self.base_path)
            
            if not fs.exists(path):
                logger.warning(f"[{context.batch_id}] Path does not exist: {self.base_path}")
                return discovered_files
            
            # List files
            file_statuses = self._list_files_recursive(fs, path) if self.recursive else fs.listStatus(path)
            
            for file_status in file_statuses:
                if file_status.isFile():
                    file_path = str(file_status.getPath())
                    file_size = file_status.getLen()
                    mod_time = datetime.fromtimestamp(file_status.getModificationTime() / 1000.0)
                    
                    # Extract file extension
                    file_type = self._get_file_extension(file_path)
                    
                    # Apply filters
                    if file_type_filter and file_type not in file_type_filter:
                        continue
                        
                    if since and mod_time <= since:
                        continue
                    
                    # Check pattern matching
                    if not self._matches_pattern(file_path):
                        continue
                    
                    metadata = FileMetadata(
                        path=file_path,
                        size=file_size,
                        modification_time=mod_time,
                        file_type=file_type
                    )
                    
                    discovered_files.append(metadata)
            
            logger.info(
                f"[{context.batch_id}] Discovered {len(discovered_files)} files in {self.base_path}"
            )
            
        except Exception as e:
            logger.error(f"[{context.batch_id}] File discovery failed: {e}")
            raise
        
        return discovered_files
    
    def discover_as_dataframe(
        self,
        context: JobContext,
        since: Optional[datetime] = None,
        file_type_filter: Optional[List[str]] = None
    ) -> DataFrame:
        """
        Discover files and return as Spark DataFrame.
        
        Returns:
            DataFrame with columns: path, size, modification_time, file_type
        """
        files = self.discover_files(context, since, file_type_filter)
        
        if not files:
            # Return empty DataFrame with schema
            return self.spark.createDataFrame(
                [],
                schema="path STRING, size LONG, modification_time STRING, file_type STRING"
            )
        
        file_dicts = [f.to_dict() for f in files]
        return self.spark.createDataFrame(file_dicts)
    
    def discover_new_files(
        self,
        context: JobContext,
        watermark_path: str,
        file_type_filter: Optional[List[str]] = None
    ) -> List[FileMetadata]:
        """
        Discover only NEW files since last watermark.
        
        Args:
            context: Job execution context
            watermark_path: Path to file containing last processed timestamp
            file_type_filter: List of file extensions to filter
            
        Returns:
            List of new FileMetadata objects
        """
        last_watermark = self._read_watermark(watermark_path)
        
        logger.info(
            f"[{context.batch_id}] Discovering files since watermark: {last_watermark}"
        )
        
        new_files = self.discover_files(context, since=last_watermark, file_type_filter=file_type_filter)
        
        if new_files:
            # Update watermark to latest file modification time
            latest_mod_time = max(f.modification_time for f in new_files)
            self._write_watermark(watermark_path, latest_mod_time)
            
            logger.info(
                f"[{context.batch_id}] Updated watermark to {latest_mod_time}"
            )
        
        return new_files
    
    def _list_files_recursive(self, fs, path) -> List:
        """
        Recursively list all files in directory tree.
        """
        all_files = []
        
        try:
            file_statuses = fs.listStatus(path)
            
            for status in file_statuses:
                if status.isDirectory():
                    # Recurse into subdirectory
                    all_files.extend(self._list_files_recursive(fs, status.getPath()))
                else:
                    all_files.append(status)
                    
        except Exception as e:
            logger.warning(f"Error listing directory {path}: {e}")
        
        return all_files
    
    def _matches_pattern(self, file_path: str) -> bool:
        """
        Check if file matches any of the configured patterns.
        """
        import fnmatch
        
        file_name = file_path.split('/')[-1]
        
        for pattern in self.file_patterns:
            if fnmatch.fnmatch(file_name, pattern):
                return True
        
        return False
    
    def _get_file_extension(self, file_path: str) -> str:
        """
        Extract file extension from path.
        """
        if '.' in file_path:
            return '.' + file_path.split('.')[-1].lower()
        return ''
    
    def _read_watermark(self, watermark_path: str) -> Optional[datetime]:
        """
        Read last processed timestamp from watermark file.
        """
        try:
            df = self.spark.read.text(watermark_path)
            timestamp_str = df.first()[0]
            return datetime.fromisoformat(timestamp_str)
        except Exception as e:
            logger.info(f"No watermark found at {watermark_path}, starting fresh: {e}")
            return None
    
    def _write_watermark(self, watermark_path: str, timestamp: datetime) -> None:
        """
        Write new watermark timestamp.
        """
        try:
            df = self.spark.createDataFrame(
                [(timestamp.isoformat(),)],
                schema="timestamp STRING"
            )
            df.write.mode("overwrite").text(watermark_path)
            logger.info(f"Watermark written to {watermark_path}")
        except Exception as e:
            logger.error(f"Failed to write watermark: {e}")
            raise
