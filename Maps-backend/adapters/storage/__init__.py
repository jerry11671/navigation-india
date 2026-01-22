"""Storage adapters."""

from adapters.storage.s3_adapter import S3Adapter
from adapters.storage.local_adapter import LocalFileSystemAdapter

__all__ = ["S3Adapter", "LocalFileSystemAdapter"]

