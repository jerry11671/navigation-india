"""
MinIO Adapter - Self-hosted S3-compatible storage.

MinIO provides S3-compatible API for self-hosted object storage.
"""

import os
from typing import Optional
from domain.interfaces import IStorageAdapter

try:
    from minio import Minio
    from minio.error import S3Error
except ImportError:  # pragma: no cover
    Minio = None
    S3Error = Exception


class MinIOAdapter(IStorageAdapter):
    """
    MinIO adapter for file storage.
    
    Self-hosted S3-compatible object storage.
    """
    
    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        secure: bool = False
    ):
        """
        Initialize MinIO adapter.
        
        Args:
            endpoint: MinIO endpoint (e.g., "http://minio:9000")
            access_key: MinIO access key
            secret_key: MinIO secret key
            bucket: Bucket name
            secure: Use HTTPS (default: False for internal)
        """
        if Minio is None:
            raise ImportError("MinIO SDK missing. Install 'minio' to use MinIOAdapter.")

        # Parse endpoint
        if endpoint.startswith("http://"):
            endpoint = endpoint.replace("http://", "")
            secure = False
        elif endpoint.startswith("https://"):
            endpoint = endpoint.replace("https://", "")
            secure = True
        
        self.client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure
        )
        self.bucket = bucket
        self._ensure_bucket()
    
    def _ensure_bucket(self):
        """Ensure bucket exists, create if not."""
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
        except S3Error as e:
            raise ConnectionError(f"Failed to create MinIO bucket: {e}")
    
    def save_file(self, file_path: str, content: bytes) -> str:
        """
        Save file to MinIO.
        
        Args:
            file_path: File path (object key)
            content: File content as bytes
            
        Returns:
            File URL or path
        """
        try:
            from io import BytesIO
            
            self.client.put_object(
                self.bucket,
                file_path,
                BytesIO(content),
                length=len(content)
            )
            
            # Return object path
            return f"{self.bucket}/{file_path}"
            
        except S3Error as e:
            raise ConnectionError(f"Failed to save file to MinIO: {e}")
    
    def get_file(self, file_path: str) -> Optional[bytes]:
        """
        Get file from MinIO.
        
        Args:
            file_path: File path (object key)
            
        Returns:
            File content as bytes, or None if not found
        """
        try:
            response = self.client.get_object(self.bucket, file_path)
            content = response.read()
            response.close()
            response.release_conn()
            return content
            
        except S3Error as e:
            if e.code == "NoSuchKey":
                return None
            raise ConnectionError(f"Failed to get file from MinIO: {e}")
    
    def delete_file(self, file_path: str) -> bool:
        """
        Delete file from MinIO.
        
        Args:
            file_path: File path (object key)
            
        Returns:
            True if deleted, False otherwise
        """
        try:
            self.client.remove_object(self.bucket, file_path)
            return True
            
        except S3Error as e:
            return False
    
    def file_exists(self, file_path: str) -> bool:
        """
        Check if file exists in MinIO.
        
        Args:
            file_path: File path (object key)
            
        Returns:
            True if exists, False otherwise
        """
        try:
            self.client.stat_object(self.bucket, file_path)
            return True
        except S3Error:
            return False
    
    def ping(self) -> bool:
        """
        Check if MinIO is available.
        
        Returns:
            True if available, False otherwise
        """
        try:
            self.client.list_buckets()
            return True
        except:
            return False

