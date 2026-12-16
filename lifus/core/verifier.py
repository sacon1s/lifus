"""
Verification module for Lifus.
Verifies written data matches source ISO.
"""

import hashlib
import logging
import os
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class VerifyStatus(Enum):
    """Verification status."""
    PENDING = "pending"
    VERIFYING = "verifying"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class VerifyResult:
    """Result of verification."""
    status: VerifyStatus
    source_hash: str
    device_hash: str
    bytes_verified: int
    total_bytes: int
    error_message: str = ""
    
    @property
    def is_success(self) -> bool:
        return self.status == VerifyStatus.SUCCESS
    
    @property
    def percentage(self) -> float:
        if self.total_bytes == 0:
            return 0.0
        return (self.bytes_verified / self.total_bytes) * 100


class ISOWriter:
    """Verifies ISO writes by comparing hashes."""
    
    def __init__(self, block_size: int = 4 * 1024 * 1024):
        """
        Initialize verifier.
        
        Args:
            block_size: Block size for reading (default 4MB)
        """
        self.block_size = block_size
        self._cancel_flag = False
        self._progress_callback: Optional[Callable[[float], None]] = None
    
    def set_progress_callback(self, callback: Callable[[float], None]):
        """Set progress callback (0.0 to 1.0)."""
        self._progress_callback = callback
    
    def cancel(self):
        """Cancel verification."""
        self._cancel_flag = True
    
    def verify_write(
        self,
        source_path: str,
        device_path: str,
        size: Optional[int] = None
    ) -> VerifyResult:
        """
        Verify that device contents match source file.
        
        Args:
            source_path: Path to source ISO file
            device_path: Path to device (e.g., /dev/sdb)
            size: Number of bytes to verify (default: file size)
        
        Returns:
            VerifyResult with status and hashes
        """
        self._cancel_flag = False
        
        if not os.path.exists(source_path):
            return VerifyResult(
                status=VerifyStatus.FAILED,
                source_hash="",
                device_hash="",
                bytes_verified=0,
                total_bytes=0,
                error_message=f"Source file not found: {source_path}"
            )
        
        if not os.path.exists(device_path):
            return VerifyResult(
                status=VerifyStatus.FAILED,
                source_hash="",
                device_hash="",
                bytes_verified=0,
                total_bytes=0,
                error_message=f"Device not found: {device_path}"
            )
        
        # Get file size
        file_size = size or os.path.getsize(source_path)
        
        logger.info(f"Starting verification: {source_path} vs {device_path}")
        logger.info(f"Size: {file_size} bytes ({file_size / (1024*1024):.1f} MB)")
        
        try:
            # Calculate source hash
            logger.info("Calculating source hash...")
            source_hash = self._calculate_hash(source_path, file_size)
            
            if self._cancel_flag:
                return VerifyResult(
                    status=VerifyStatus.SKIPPED,
                    source_hash=source_hash,
                    device_hash="",
                    bytes_verified=0,
                    total_bytes=file_size,
                    error_message="Verification cancelled"
                )
            
            # Calculate device hash
            logger.info("Calculating device hash...")
            device_hash = self._calculate_hash(device_path, file_size)
            
            if self._cancel_flag:
                return VerifyResult(
                    status=VerifyStatus.SKIPPED,
                    source_hash=source_hash,
                    device_hash=device_hash,
                    bytes_verified=0,
                    total_bytes=file_size,
                    error_message="Verification cancelled"
                )
            
            # Compare hashes
            if source_hash == device_hash:
                logger.info("Verification SUCCESS: hashes match")
                return VerifyResult(
                    status=VerifyStatus.SUCCESS,
                    source_hash=source_hash,
                    device_hash=device_hash,
                    bytes_verified=file_size,
                    total_bytes=file_size
                )
            else:
                logger.error("Verification FAILED: hashes do not match")
                return VerifyResult(
                    status=VerifyStatus.FAILED,
                    source_hash=source_hash,
                    device_hash=device_hash,
                    bytes_verified=file_size,
                    total_bytes=file_size,
                    error_message="Hash mismatch: written data differs from source"
                )
                
        except Exception as e:
            logger.error(f"Verification failed: {e}")
            return VerifyResult(
                status=VerifyStatus.FAILED,
                source_hash="",
                device_hash="",
                bytes_verified=0,
                total_bytes=file_size,
                error_message=str(e)
            )
    
    def _calculate_hash(self, path: str, size: int) -> str:
        """
        Calculate SHA256 hash of file/device.
        
        Args:
            path: Path to file or device
            size: Number of bytes to read
        
        Returns:
            SHA256 hex digest
        """
        sha256 = hashlib.sha256()
        bytes_read = 0
        
        with open(path, 'rb') as f:
            while bytes_read < size:
                if self._cancel_flag:
                    break
                
                # Calculate remaining bytes
                remaining = size - bytes_read
                read_size = min(self.block_size, remaining)
                
                # Read block
                data = f.read(read_size)
                if not data:
                    break
                
                # Update hash
                sha256.update(data)
                bytes_read += len(data)
                
                # Report progress
                if self._progress_callback:
                    progress = bytes_read / size
                    self._progress_callback(progress)
        
        return sha256.hexdigest()
    
    def verify_quick(
        self,
        source_path: str,
        device_path: str
    ) -> bool:
        """
        Quick verification: compare first and last 1MB only.
        Much faster but less thorough.
        
        Returns:
            True if quick check passes
        """
        quick_size = 1024 * 1024  # 1MB
        
        try:
            # Compare first 1MB
            with open(source_path, 'rb') as f:
                source_start = f.read(quick_size)
            
            with open(device_path, 'rb') as f:
                device_start = f.read(quick_size)
            
            if source_start != device_start:
                logger.error("Quick verify failed: first 1MB mismatch")
                return False
            
            # Compare last 1MB
            file_size = os.path.getsize(source_path)
            if file_size > quick_size:
                offset = file_size - quick_size
                
                with open(source_path, 'rb') as f:
                    f.seek(offset)
                    source_end = f.read(quick_size)
                
                with open(device_path, 'rb') as f:
                    f.seek(offset)
                    device_end = f.read(quick_size)
                
                if source_end != device_end:
                    logger.error("Quick verify failed: last 1MB mismatch")
                    return False
            
            logger.info("Quick verification passed")
            return True
            
        except Exception as e:
            logger.error(f"Quick verification failed: {e}")
            return False
