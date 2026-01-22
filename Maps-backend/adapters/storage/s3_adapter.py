"""
S3 Storage Adapter - Implements IStorageAdapter using AWS S3.
"""

import os
from typing import Optional

try:
    import boto3
    from botocore.exceptions import ClientError
    S3_AVAILABLE = True
except ImportError:
    S3_AVAILABLE = False

from domain.interfaces import IStorageAdapter
from shared.logger import logger


class S3Adapter(IStorageAdapter):
    """AWS S3 implementation of IStorageAdapter."""
    
    def __init__(self, service_name: str = "unknown", bucket_name: str = None):
        """
        Initialize S3 adapter.
        
        Args:
            service_name: Name of the service using this adapter
            bucket_name: S3 bucket name (from env or parameter)
        """
        self.service_name = service_name
        self.bucket_name = bucket_name or os.getenv("S3_BUCKET_NAME", "")
        
        if not S3_AVAILABLE:
            raise ImportError("boto3 not installed. Install with: pip install boto3")
        
        if not self.bucket_name:
            raise ValueError("S3_BUCKET_NAME environment variable not set")
        
        self._initialize()
        logger.info(f"Initialized [S3Adapter] for [{service_name}] with bucket={self.bucket_name}")
    
    def _initialize(self):
        """Initialize S3 client."""
        try:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
                region_name=os.getenv("AWS_REGION", "us-east-1")
            )
            logger.info("S3 client initialized")
        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {e}")
            raise
    
    def save_file(self, file_path: str, content: bytes) -> bool:
        """Save file content to S3."""
        try:
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=file_path,
                Body=content
            )
            return True
        except ClientError as e:
            logger.error(f"S3 error saving file {file_path}: {e}")
            return False
    
    def read_file(self, file_path: str) -> Optional[bytes]:
        """Read file content from S3."""
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=file_path
            )
            return response['Body'].read()
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                return None
            logger.error(f"S3 error reading file {file_path}: {e}")
            return None
    
    def append_to_file(self, file_path: str, content: bytes) -> bool:
        """Append content to file in S3 (download, append, upload)."""
        try:
            # Read existing content
            existing = self.read_file(file_path)
            if existing:
                content = existing + content
            
            # Upload combined content
            return self.save_file(file_path, content)
        except Exception as e:
            logger.error(f"S3 error appending to file {file_path}: {e}")
            return False
    
    def file_exists(self, file_path: str) -> bool:
        """Check if file exists in S3."""
        try:
            self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=file_path
            )
            return True
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                return False
            logger.error(f"S3 error checking file {file_path}: {e}")
            return False
    
    def delete_file(self, file_path: str) -> bool:
        """Delete a file from S3."""
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=file_path
            )
            return True
        except ClientError as e:
            logger.error(f"S3 error deleting file {file_path}: {e}")
            return False

