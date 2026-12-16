"""
Bad block checker for Lifus.
Tests USB device for bad sectors before writing.
"""

import logging
import os
import subprocess
import tempfile
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional, List

logger = logging.getLogger(__name__)


class BlockStatus(Enum):
    """Status of a block test."""
    GOOD = "good"
    BAD = "bad"
    SLOW = "slow"
    UNTESTED = "untested"


@dataclass
class BlockResult:
    """Result of testing a block."""
    offset: int
    size: int
    status: BlockStatus
    read_time_ms: float
    write_time_ms: float


@dataclass
class BadBlockReport:
    """Report of bad block test."""
    device_path: str
    total_blocks: int
    good_blocks: int
    bad_blocks: int
    slow_blocks: int
    block_size: int
    test_duration_sec: float
    results: List[BlockResult]
    
    @property
    def is_healthy(self) -> bool:
        return self.bad_blocks == 0
    
    @property
    def health_percentage(self) -> float:
        if self.total_blocks == 0:
            return 0.0
        return (self.good_blocks / self.total_blocks) * 100


class BadBlockChecker:
    """Checks device for bad blocks."""
    
    def __init__(self, block_size: int = 1024 * 1024):
        """
        Initialize checker.
        
        Args:
            block_size: Block size for testing (default 1MB)
        """
        self.block_size = block_size
        self._cancel_flag = False
        self._progress_callback: Optional[Callable[[float], None]] = None
    
    def set_progress_callback(self, callback: Callable[[float], None]):
        """Set progress callback (0.0 to 1.0)."""
        self._progress_callback = callback
    
    def cancel(self):
        """Cancel test."""
        self._cancel_flag = True
    
    def check_device(
        self,
        device_path: str,
        test_size_mb: Optional[int] = None
    ) -> BadBlockReport:
        """
        Check device for bad blocks.
        
        Args:
            device_path: Device to test (e.g., /dev/sdb)
            test_size_mb: Size to test in MB (None = entire device)
        
        Returns:
            BadBlockReport with results
        """
        self._cancel_flag = False
        
        if not os.path.exists(device_path):
            raise FileNotFoundError(f"Device not found: {device_path}")
        
        # Get device size
        try:
            with open(device_path, 'rb') as f:
                f.seek(0, 2)
                device_size = f.tell()
        except Exception as e:
            raise RuntimeError(f"Cannot access device: {e}")
        
        # Determine test size
        if test_size_mb:
            test_size = test_size_mb * 1024 * 1024
            test_size = min(test_size, device_size)
        else:
            test_size = device_size
        
        total_blocks = test_size // self.block_size
        
        logger.info(f"Starting bad block test on {device_path}")
        logger.info(f"Test size: {test_size / (1024*1024):.1f} MB")
        logger.info(f"Block size: {self.block_size} bytes")
        logger.info(f"Total blocks: {total_blocks}")
        
        import time
        start_time = time.time()
        
        results = []
        good_blocks = 0
        bad_blocks = 0
        slow_blocks = 0
        
        # Test each block
        for i in range(total_blocks):
            if self._cancel_flag:
                logger.info("Bad block test cancelled")
                break
            
            offset = i * self.block_size
            result = self._test_block(device_path, offset)
            results.append(result)
            
            # Count statuses
            if result.status == BlockStatus.GOOD:
                good_blocks += 1
            elif result.status == BlockStatus.BAD:
                bad_blocks += 1
            elif result.status == BlockStatus.SLOW:
                slow_blocks += 1
            
            # Report progress
            if self._progress_callback:
                progress = (i + 1) / total_blocks
                self._progress_callback(progress)
        
        test_duration = time.time() - start_time
        
        report = BadBlockReport(
            device_path=device_path,
            total_blocks=len(results),
            good_blocks=good_blocks,
            bad_blocks=bad_blocks,
            slow_blocks=slow_blocks,
            block_size=self.block_size,
            test_duration_sec=test_duration,
            results=results
        )
        
        logger.info(f"Bad block test completed in {test_duration:.1f}s")
        logger.info(f"Good: {good_blocks}, Bad: {bad_blocks}, Slow: {slow_blocks}")
        
        return report
    
    def _test_block(self, device_path: str, offset: int) -> BlockResult:
        """
        Test a single block for read/write errors.
        
        Args:
            device_path: Device path
            offset: Block offset in bytes
        
        Returns:
            BlockResult with test results
        """
        import time
        
        # Test write
        write_start = time.time()
        try:
            with open(device_path, 'r+b') as f:
                f.seek(offset)
                test_data = os.urandom(self.block_size)
                f.write(test_data)
                f.flush()
        except Exception as e:
            write_time = (time.time() - write_start) * 1000
            logger.warning(f"Write failed at offset {offset}: {e}")
            return BlockResult(
                offset=offset,
                size=self.block_size,
                status=BlockStatus.BAD,
                read_time_ms=0,
                write_time_ms=write_time
            )
        
        write_time = (time.time() - write_start) * 1000
        
        # Test read
        read_start = time.time()
        try:
            with open(device_path, 'rb') as f:
                f.seek(offset)
                read_data = f.read(self.block_size)
        except Exception as e:
            read_time = (time.time() - read_start) * 1000
            logger.warning(f"Read failed at offset {offset}: {e}")
            return BlockResult(
                offset=offset,
                size=self.block_size,
                status=BlockStatus.BAD,
                read_time_ms=read_time,
                write_time_ms=write_time
            )
        
        read_time = (time.time() - read_start) * 1000
        
        # Verify data
        if read_data == test_data:
            # Check if slow (> 100ms per block is slow)
            if read_time > 100 or write_time > 100:
                return BlockResult(
                    offset=offset,
                    size=self.block_size,
                    status=BlockStatus.SLOW,
                    read_time_ms=read_time,
                    write_time_ms=write_time
                )
            else:
                return BlockResult(
                    offset=offset,
                    size=self.block_size,
                    status=BlockStatus.GOOD,
                    read_time_ms=read_time,
                    write_time_ms=write_time
                )
        else:
            logger.warning(f"Data mismatch at offset {offset}")
            return BlockResult(
                offset=offset,
                size=self.block_size,
                status=BlockStatus.BAD,
                read_time_ms=read_time,
                write_time_ms=write_time
            )
    
    def quick_check(self, device_path: str) -> bool:
        """
        Quick check: test first and last 10MB only.
        
        Returns:
            True if quick check passes
        """
        quick_size = 10 * 1024 * 1024  # 10MB
        
        try:
            # Test first 10MB
            for offset in range(0, quick_size, self.block_size):
                result = self._test_block(device_path, offset)
                if result.status == BlockStatus.BAD:
                    return False
            
            # Test last 10MB
            with open(device_path, 'rb') as f:
                f.seek(0, 2)
                device_size = f.tell()
            
            start_offset = max(0, device_size - quick_size)
            for offset in range(start_offset, device_size, self.block_size):
                result = self._test_block(device_path, offset)
                if result.status == BlockStatus.BAD:
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Quick check failed: {e}")
            return False
