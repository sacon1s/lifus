"""
ISO writer module for Lifus.
Handles writing ISO/IMG files to USB devices using dd.
"""

import os
import subprocess
import threading
import time
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

# Configure logging to file and console
LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "lifus.log")

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, mode='w'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class WriteStatus(Enum):
    IDLE = "idle"
    WRITING = "writing"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class WriteProgress:
    """Progress information for write operation."""
    bytes_written: int
    total_bytes: int
    speed: float  # bytes per second
    eta_seconds: float
    status: WriteStatus
    message: str = ""

    @property
    def percentage(self) -> float:
        if self.total_bytes == 0:
            return 0.0
        return (self.bytes_written / self.total_bytes) * 100


class ISOWriter:
    """
    Writes ISO/IMG files to USB devices.
    Supports progress tracking and cancellation.
    """

    def __init__(self):
        self._process: Optional[subprocess.Popen] = None
        self._cancel_flag = False
        self._thread: Optional[threading.Thread] = None
        self._progress_callback: Optional[Callable[[WriteProgress], None]] = None

    def set_progress_callback(self, callback: Callable[[WriteProgress], None]):
        """Set callback for progress updates."""
        self._progress_callback = callback

    def _report_progress(self, progress: WriteProgress):
        """Report progress to callback if set."""
        if self._progress_callback:
            self._progress_callback(progress)

    def write_iso(
        self,
        iso_path: str,
        device_path: str,
        block_size: int = 4 * 1024 * 1024,  # 4MB default
        sync: bool = True
    ) -> bool:
        """
        Write an ISO file to a device.

        Args:
            iso_path: Path to the ISO/IMG file
            device_path: Path to the target device (e.g., /dev/sdb)
            block_size: Block size for dd operation (default 4MB)
            sync: Whether to sync after write

        Returns:
            True if successful, False otherwise
        """
        if not os.path.exists(iso_path):
            error_msg = f"File not found: {iso_path}"
            logger.error(error_msg)
            self._report_progress(WriteProgress(
                bytes_written=0,
                total_bytes=0,
                speed=0,
                eta_seconds=0,
                status=WriteStatus.FAILED,
                message=error_msg
            ))
            return False

        if not os.path.exists(device_path):
            error_msg = f"Device not found: {device_path}"
            logger.error(error_msg)
            self._report_progress(WriteProgress(
                bytes_written=0,
                total_bytes=0,
                speed=0,
                eta_seconds=0,
                status=WriteStatus.FAILED,
                message=error_msg
            ))
            return False

        file_size = os.path.getsize(iso_path)
        self._cancel_flag = False

        logger.info(f"Starting write: {iso_path} -> {device_path}")
        logger.info(f"File size: {file_size} bytes ({file_size / (1024*1024):.1f} MB)")
        logger.info(f"Block size: {block_size} bytes")

        # Build dd command
        cmd = [
            "dd",
            f"if={iso_path}",
            f"of={device_path}",
            f"bs={block_size}",
            "status=progress"
        ]
        
        logger.info(f"Command: {' '.join(cmd)}")

        self._report_progress(WriteProgress(
            bytes_written=0,
            total_bytes=file_size,
            speed=0,
            eta_seconds=0,
            status=WriteStatus.WRITING,
            message="Starting write..."
        ))

        try:
            logger.info("Starting dd process...")
            start_time = time.time()
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            logger.info(f"dd process started with PID: {self._process.pid}")

            # Monitor progress
            last_bytes = 0
            last_time = start_time

            while self._process.poll() is None:
                if self._cancel_flag:
                    self._process.terminate()
                    self._report_progress(WriteProgress(
                        bytes_written=last_bytes,
                        total_bytes=file_size,
                        speed=0,
                        eta_seconds=0,
                        status=WriteStatus.CANCELLED,
                        message="Write cancelled by user"
                    ))
                    return False

                # Read stderr for progress info
                line = self._process.stderr.readline()
                if line and "bytes" in line:
                    try:
                        # Parse dd progress output
                        # Format: "XXXX bytes (X.X MB, X.X MiB) copied, X.X s, X.X MB/s"
                        parts = line.split()
                        if parts:
                            bytes_str = parts[0].replace(",", "")
                            bytes_written = int(bytes_str)
                            current_time = time.time()
                            elapsed = current_time - last_time

                            if elapsed > 0:
                                speed = (bytes_written - last_bytes) / elapsed
                                remaining = file_size - bytes_written
                                eta = remaining / speed if speed > 0 else 0

                                self._report_progress(WriteProgress(
                                    bytes_written=bytes_written,
                                    total_bytes=file_size,
                                    speed=speed,
                                    eta_seconds=eta,
                                    status=WriteStatus.WRITING,
                                    message=f"Writing... {bytes_written / (1024*1024):.1f} MB"
                                ))

                            last_bytes = bytes_written
                            last_time = current_time
                    except (ValueError, IndexError):
                        pass

                time.sleep(0.1)

            # Check final status
            returncode = self._process.returncode
            logger.info(f"dd process finished with return code: {returncode}")

            if returncode == 0:
                logger.info("Write completed successfully")
                self._report_progress(WriteProgress(
                    bytes_written=file_size,
                    total_bytes=file_size,
                    speed=0,
                    eta_seconds=0,
                    status=WriteStatus.COMPLETED,
                    message="Write completed successfully"
                ))
                return True
            else:
                stderr_output = self._process.stderr.read()
                error_msg = f"dd failed with code {returncode}: {stderr_output}"
                logger.error(error_msg)
                self._report_progress(WriteProgress(
                    bytes_written=last_bytes,
                    total_bytes=file_size,
                    speed=0,
                    eta_seconds=0,
                    status=WriteStatus.FAILED,
                    message=error_msg
                ))
                return False

        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            logger.error(error_msg, exc_info=True)
            self._report_progress(WriteProgress(
                bytes_written=0,
                total_bytes=file_size,
                speed=0,
                eta_seconds=0,
                status=WriteStatus.FAILED,
                message=error_msg
            ))
            return False

    def write_iso_async(
        self,
        iso_path: str,
        device_path: str,
        block_size: int = 4 * 1024 * 1024,
        sync: bool = True
    ) -> threading.Thread:
        """
        Write ISO asynchronously in a background thread.

        Returns:
            The thread object
        """
        self._thread = threading.Thread(
            target=self.write_iso,
            args=(iso_path, device_path, block_size, sync),
            daemon=True
        )
        self._thread.start()
        return self._thread

    def cancel(self):
        """Cancel the current write operation."""
        self._cancel_flag = True
        if self._process:
            self._process.terminate()

    def is_running(self) -> bool:
        """Check if a write operation is in progress."""
        return self._thread is not None and self._thread.is_alive()


def format_device(device_path: str, filesystem: str = "fat32") -> bool:
    """
    Format a device with the specified filesystem.

    Args:
        device_path: Path to the device partition (e.g., /dev/sdb1)
        filesystem: Filesystem type (fat32, ntfs, ext4)

    Returns:
        True if successful, False otherwise
    """
    # Create partition table and single partition
    try:
        # Create new partition table
        subprocess.run(
            ["parted", "-s", device_path, "mklabel", "msdos"],
            capture_output=True,
            timeout=30
        )

        # Create single partition
        subprocess.run(
            ["parted", "-s", device_path, "mkpart", "primary", filesystem, "0%", "100%"],
            capture_output=True,
            timeout=30
        )

        # Format partition
        partition = f"{device_path}1"
        if filesystem == "fat32":
            cmd = ["mkfs.fat", "-F", "32", partition]
        elif filesystem == "ntfs":
            cmd = ["mkfs.ntfs", "-f", partition]
        elif filesystem == "ext4":
            cmd = ["mkfs.ext4", partition]
        else:
            return False

        result = subprocess.run(cmd, capture_output=True, timeout=60)
        return result.returncode == 0

    except Exception as e:
        print(f"Format error: {e}")
        return False
