"""
Local File System Storage Adapter - Implements IStorageAdapter using local filesystem.
"""

import os
from pathlib import Path
from typing import Optional, BinaryIO
from datetime import timedelta

# Try/Except block handles if IStorageAdapter isn't fully defined in your interface yet
try:
    from domain.interfaces import IStorageAdapter
except ImportError:
    # Fallback if interface is missing during startup
    class IStorageAdapter: pass

from shared.logger import logger

# ✅ DEFINITION 1: Define the class with the name 'LocalFileSystemAdapter'
# (This satisfies adapters/__init__.py)
class LocalFileSystemAdapter(IStorageAdapter):
    """Local filesystem implementation of IStorageAdapter."""
    
    def __init__(self, service_name: str = "unknown", base_path: str = "/data"):
        self.service_name = service_name
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Initialized [LocalFileSystemAdapter] for [{service_name}] with base_path={base_path}")
    
    def save_file(self, file_path: str, content: bytes) -> bool:
        try:
            full_path = self.base_path / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            with open(full_path, 'wb') as f:
                f.write(content)
            return True
        except Exception as e:
            logger.error(f"Error saving file {file_path}: {e}")
            return False
    
    def read_file(self, file_path: str) -> Optional[bytes]:
        try:
            full_path = self.base_path / file_path
            if not full_path.exists(): return None
            with open(full_path, 'rb') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return None
    
    def append_to_file(self, file_path: str, content: bytes) -> bool:
        try:
            full_path = self.base_path / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            with open(full_path, 'ab') as f:
                f.write(content)
            return True
        except Exception as e:
            logger.error(f"Error appending to file {file_path}: {e}")
            return False
    
    def file_exists(self, file_path: str) -> bool:
        full_path = self.base_path / file_path
        return full_path.exists()
    
    def delete_file(self, file_path: str) -> bool:
        try:
            full_path = self.base_path / file_path
            if full_path.exists():
                full_path.unlink()
                return True
            return False
        except Exception as e:
            logger.error(f"Error deleting file {file_path}: {e}")
            return False

    def get_presigned_url(self, bucket: str, object_name: str, expires: timedelta = None) -> str:
        return f"http://localhost:8000/storage/{bucket}/{object_name}"

# ✅ DEFINITION 2: Alias 'LocalStorageAdapter' to the same class
# (This satisfies shared/factory.py)
LocalStorageAdapter = LocalFileSystemAdapter