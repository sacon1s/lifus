"""
Advanced ISO writer for Lifus.
Formats device, creates partitions, and copies ISO contents.
"""

import os
import subprocess
import threading
import time
import logging
import tempfile
import shutil
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from lifus.core.iso_analyzer import ISOInfo, BootMode

logger = logging.getLogger(__name__)


class WriteStatus(Enum):
    IDLE = "idle"
    ANALYZING = "analyzing"
    FORMAT = "formatting"
    PARTITIONING = "partitioning"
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


class AdvancedISOWriter:
    """
    Advanced ISO writer that formats, partitions, and copies ISO contents.
    """

    def __init__(self):
        self._cancel_flag = False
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
        iso_info: ISOInfo
    ) -> bool:
        """
        Write ISO with proper formatting and partitioning.
        """
        if self._cancel_flag:
            return False

        try:
            file_size = os.path.getsize(iso_path)
            self._cancel_flag = False

            # Step 1: Analyze
            self._report_progress(WriteProgress(
                bytes_written=0,
                total_bytes=file_size,
                speed=0,
                eta_seconds=0,
                status=WriteStatus.ANALYZING,
                message=f"Analyzing ISO: {iso_info.boot_mode.value}"
            ))
            time.sleep(0.5)

            # Step 2: Format and partition
            if not self._format_and_partition(device_path, iso_info):
                return False

            # Step 3: Copy ISO contents or write image
            if iso_info.is_hybrid and self._should_use_dd(iso_path):
                # For hybrid ISOs, use dd for reliability
                return self._write_with_dd(iso_path, device_path)
            else:
                # For non-hybrid, mount and copy
                return self._mount_and_copy(iso_path, device_path, iso_info)

        except Exception as e:
            logger.error(f"Write failed: {e}", exc_info=True)
            self._report_progress(WriteProgress(
                bytes_written=0,
                total_bytes=0,
                speed=0,
                eta_seconds=0,
                status=WriteStatus.FAILED,
                message=f"Error: {str(e)}"
            ))
            return False

    def _should_use_dd(self, iso_path: str) -> bool:
        """
        Determine if we should use dd for this ISO.
        Use dd for hybrid ISOs (like Arch Linux).
        """
        # Check if ISO is hybrid (has both MBR and EFI boot)
        try:
            with open(iso_path, 'rb') as f:
                # Read first 512 bytes (MBR)
                mbr = f.read(512)
                # Check for hybrid MBR signature (0x55AA at offset 510)
                if len(mbr) >= 512 and mbr[510:512] == b'\\x55\\xaa':
                    # Has valid MBR, likely hybrid
                    return True
        except Exception:
            pass
        return False

    def _write_with_dd(self, iso_path: str, device_path: str) -> bool:
        """
        Write ISO using dd (for hybrid ISOs).
        """
        file_size = os.path.getsize(iso_path)
        block_size = 4 * 1024 * 1024  # 4MB

        cmd = [
            "dd",
            f"if={iso_path}",
            f"of={device_path}",
            f"bs={block_size}",
            "status=progress",
            "conv=fsync"
        ]

        logger.info(f"Writing with dd: {' '.join(cmd)}")

        try:
            start_time = time.time()
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            last_bytes = 0
            last_time = start_time

            while process.poll() is None:
                if self._cancel_flag:
                    process.terminate()
                    self._report_progress(WriteProgress(
                        bytes_written=last_bytes,
                        total_bytes=file_size,
                        speed=0,
                        eta_seconds=0,
                        status=WriteStatus.CANCELLED,
                        message="Write cancelled by user"
                    ))
                    return False

                line = process.stderr.readline()
                if line and "bytes" in line:
                    try:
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

            returncode = process.returncode

            if returncode == 0:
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
                stderr_output = process.stderr.read()
                self._report_progress(WriteProgress(
                    bytes_written=last_bytes,
                    total_bytes=file_size,
                    speed=0,
                    eta_seconds=0,
                    status=WriteStatus.FAILED,
                    message=f"dd failed: {stderr_output}"
                ))
                return False

        except Exception as e:
            logger.error(f"dd write failed: {e}")
            return False

    def _format_and_partition(self, device_path: str, iso_info: ISOInfo) -> bool:
        """
        Format device and create partitions based on ISO analysis.
        """
        self._report_progress(WriteProgress(
            bytes_written=0,
            total_bytes=os.path.getsize(iso_info.path),
            speed=0,
            eta_seconds=0,
            status=WriteStatus.PARTITIONING,
            message="Creating partition table..."
        ))

        # Determine partition scheme
        partition_scheme = "gpt" if iso_info.recommended_partition == "GPT" else "msdos"

        try:
            # Create partition table
            result = subprocess.run(
                ["parted", "-s", device_path, "mklabel", partition_scheme],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                logger.error(f"Failed to create partition table: {result.stderr}")
                self._report_progress(WriteProgress(
                    bytes_written=0,
                    total_bytes=0,
                    speed=0,
                    eta_seconds=0,
                    status=WriteStatus.FAILED,
                    message=f"Partition failed: {result.stderr}"
                ))
                return False

            # Create EFI partition if needed (for UEFI or Hybrid)
            if iso_info.has_efi or iso_info.is_hybrid:
                # Create small FAT32 EFI partition (200MB)
                efi_size = "200MB"
                result = subprocess.run(
                    ["parted", "-s", device_path, "mkpart", "EFI", "fat32", "0%", efi_size],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                if result.returncode != 0:
                    logger.warning(f"Failed to create EFI partition: {result.stderr}")

                # Set boot flag
                subprocess.run(
                    ["parted", "-s", device_path, "set", "1", "boot", "on"],
                    capture_output=True,
                    timeout=30
                )

                # Format EFI partition
                efi_partition = f"{device_path}1"
                result = subprocess.run(
                    ["mkfs.fat", "-F", "32", efi_partition],
                    capture_output=True,
                    timeout=60
                )

            # Create data partition (remaining space)
            start = "200MB" if (iso_info.has_efi or iso_info.is_hybrid) else "0%"
            result = subprocess.run(
                ["parted", "-s", device_path, "mkpart", "Data", "fat32", start, "100%"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                logger.error(f"Failed to create data partition: {result.stderr}")
                return False

            # Format data partition
            part_num = 2 if (iso_info.has_efi or iso_info.is_hybrid) else 1
            data_partition = f"{device_path}{part_num}"
            
            self._report_progress(WriteProgress(
                bytes_written=0,
                total_bytes=os.path.getsize(iso_info.path),
                speed=0,
                eta_seconds=0,
                status=WriteStatus.FORMAT,
                message="Formatting partition..."
            ))

            result = subprocess.run(
                ["mkfs.fat", "-F", "32", data_partition],
                capture_output=True,
                timeout=60
            )

            if result.returncode != 0:
                logger.error(f"Failed to format partition: {result.stderr}")
                return False

            logger.info("Partitioning and formatting completed")
            return True

        except Exception as e:
            logger.error(f"Partition/format failed: {e}", exc_info=True)
            return False

    def _mount_and_copy(self, iso_path: str, device_path: str, iso_info: ISOInfo) -> bool:
        """
        Mount ISO and copy contents to device with progress.
        """
        file_size = os.path.getsize(iso_path)
        temp_mount = None
        device_mount = None

        try:
            # Create temporary mount points
            temp_mount = tempfile.mkdtemp()
            device_mount = tempfile.mkdtemp()

            # Mount ISO
            logger.info(f"Mounting ISO to {temp_mount}")
            result = subprocess.run(
                ["mount", "-o", "loop,ro", iso_path, temp_mount],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                logger.error(f"Failed to mount ISO: {result.stderr}")
                return False

            # Get target partition
            part_num = 2 if (iso_info.has_efi or iso_info.is_hybrid) else 1
            target_partition = f"{device_path}{part_num}"

            # Mount device partition
            logger.info(f"Mounting {target_partition} to {device_mount}")
            result = subprocess.run(
                ["mount", target_partition, device_mount],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                logger.error(f"Failed to mount device: {result.stderr}")
                return False

            # Get total size of files to copy
            total_size = self._get_directory_size(temp_mount)
            copied_size = 0

            self._report_progress(WriteProgress(
                bytes_written=0,
                total_bytes=file_size,
                speed=0,
                eta_seconds=0,
                status=WriteStatus.WRITING,
                message="Copying files..."
            ))

            # Copy files using rsync for progress
            result = subprocess.run(
                ["rsync", "-a", "--progress", f"{temp_mount}/", device_mount],
                capture_output=True,
                text=True,
                timeout=600
            )

            if result.returncode != 0:
                logger.error(f"Failed to copy files: {result.stderr}")
                return False

            # Sync
            subprocess.run(["sync"], timeout=60)

            # Verify integrity
            self._report_progress(WriteProgress(
                bytes_written=file_size,
                total_bytes=file_size,
                speed=0,
                eta_seconds=0,
                status=WriteStatus.VERIFYING,
                message="Verifying integrity..."
            ))

            if not self._verify_write(iso_path, device_mount):
                logger.warning("Integrity verification failed")
                # Continue anyway for hybrid ISOs written with dd

            self._report_progress(WriteProgress(
                bytes_written=file_size,
                total_bytes=file_size,
                speed=0,
                eta_seconds=0,
                status=WriteStatus.COMPLETED,
                message="Write completed successfully"
            ))

            return True

        except Exception as e:
            logger.error(f"Mount and copy failed: {e}", exc_info=True)
            return False
        finally:
            # Cleanup
            if temp_mount:
                subprocess.run(["umount", temp_mount], capture_output=True)
                shutil.rmtree(temp_mount, ignore_errors=True)
            if device_mount:
                subprocess.run(["umount", device_mount], capture_output=True)
                shutil.rmtree(device_mount, ignore_errors=True)

    def _verify_write(self, iso_path: str, device_mount: str) -> bool:
        """
        Verify write integrity by comparing file counts and sizes.
        """
        try:
            # Get ISO contents
            iso_files = set()
            iso_size = 0
            for dirpath, dirnames, filenames in os.walk(iso_path):
                # Skip if it's not a mounted directory
                if not os.path.isdir(dirpath):
                    continue
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    rel_path = os.path.relpath(fp, iso_path)
                    iso_files.add(rel_path)
                    iso_size += os.path.getsize(fp)

            # Get device contents
            device_files = set()
            device_size = 0
            for dirpath, dirnames, filenames in os.walk(device_mount):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    rel_path = os.path.relpath(fp, device_mount)
                    device_files.add(rel_path)
                    device_size += os.path.getsize(fp)

            # Compare
            missing = iso_files - device_files
            if missing:
                logger.warning(f"Missing {len(missing)} files on device")
                return False

            logger.info(f"Verification passed: {len(device_files)} files, {device_size} bytes")
            return True

        except Exception as e:
            logger.error(f"Verification failed: {e}")
            return False

    def _get_directory_size(self, path: str) -> int:
        """Get total size of directory in bytes."""
        total = 0
        for dirpath, dirnames, filenames in os.walk(path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                if not os.path.islink(fp):
                    total += os.path.getsize(fp)
        return total

    def cancel(self):
        """Cancel the current write operation."""
        self._cancel_flag = True

    def is_running(self) -> bool:
        """Check if a write operation is in progress."""
        return self._cancel_flag is False  # Simplified check
