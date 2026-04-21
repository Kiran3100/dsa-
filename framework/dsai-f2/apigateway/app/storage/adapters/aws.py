"""
Replaces: app/storage/adapters/aws.py
AWS credentials are read automatically from environment variables:
  AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION
"""
import boto3
from app.storage.adapters.base import StorageAdapter
from app.utils.logger import get_logger

logger = get_logger(__name__)


class S3StorageAdapter(StorageAdapter):

    def __init__(self, bucket_name: str, region: str):
        self.bucket = bucket_name
        # boto3 automatically reads AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY
        # from environment variables — no hardcoding needed
        self.client = boto3.client("s3", region_name=region)
        logger.info(f"S3StorageAdapter initialized: bucket={bucket_name}, region={region}")

    def upload(self, file, destination_path: str) -> str:
        self.client.upload_fileobj(
            file.file,
            self.bucket,
            destination_path,
        )
        url = f"s3://{self.bucket}/{destination_path}"
        logger.info(f"File uploaded to S3: {url}")
        return url
