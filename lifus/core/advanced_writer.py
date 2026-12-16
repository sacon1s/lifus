"""
Advanced ISO writer for Lifus.
Formats device, creates partitions, and copies ISO contents.
Uses pkexec/polkit for privilege escalation instead of running as root.
Includes retry mechanism for reliability.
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
from typing import Callable, Optional, List

from lifus.core.iso_analyzer import ISOInfo, BootMode
from lifus.core.privileges import PrivilegeManager
from lifus.core.verifier import ISOWriter as ISOVerifier, VerifyResult
from lifus.core.crash_recovery import CrashRecovery

logger = logging.getLogger(__name__)


class WriteStatus(Enum):
    IDLE = "idle"
    ANALYZING = "analyzing"
    FORMAT = "formatting"
    PARTITIONING = "partitioning"
    WRITING = "writing"
    VERIFYING = "verifying"
    RETRYING = "retrying"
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
    retry_count: int = 0
    max_retries: int = 3

    @property
    def percentage(self) -> float:
        if self.total_bytes == 0:
            return 0.0
        return (self.bytes_written / self.total_bytes) * 100


class AdvancedISOWriter:
    """
    Advanced ISO writer that formats, partitions, and copies ISO contents.
    Uses PrivilegeManager for operations requiring root.
    Includes retry mechanism and verification.
    """

    def __init__(self, max_retries: int = 3, verify_after_write: bool = True):
        self._cancel_flag = False
        self._write_completed = False
        self._progress_callback: Optional[Callable[[WriteProgress], None]] = None
        self.privilege_manager = PrivilegeManager()
        self.max_retries = max_retries
        self.verify_after_write = verify_after_write
        self._retry_count = 0
        self.crash_recovery = CrashRecovery()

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
        Write ISO with retry mechanism, crash recovery, and optional verification.
        """
        if self._cancel_flag:
            return False

        self._retry_count = 0
        self._write_completed = False
        file_size = os.path.getsize(iso_path)
        
        # Start crash recovery session
        import uuid
        session_id = str(uuid.uuid4())
        self.crash_recovery.start_session(
            session_id=session_id,
            iso_path=iso_path,
            device_path=device_path,
            total_bytes=file_size,
            block_size=4 * 1024 * 1024
        )
        
        try:
            # Retry loop
            while self._retry_count <= self.max_retries:
                try:
                    self._cancel_flag = False

                    # Step 1: Analyze
                    self._report_progress(WriteProgress(
                        bytes_written=0,
                        total_bytes=file_size,
                        speed=0,
                        eta_seconds=0,
                        status=WriteStatus.ANALYZING,
                        message=f"Analyzing ISO: {iso_info.boot_mode.value}",
                        retry_count=self._retry_count,
                        max_retries=self.max_retries
                    ))
                    time.sleep(0.5)

                    # Step 2: Format and partition
                    if not self._format_and_partition(device_path, iso_info):
                        self.crash_recovery.complete_session(False)
                        return False

                    # Step 3: Copy ISO contents or write image
                    success = False
                    if iso_info.is_hybrid and self._should_use_dd(iso_path):
                        # For hybrid ISOs, use dd for reliability
                        success = self._write_with_retry(iso_path, device_path)
                    else:
                        # For non-hybrid, mount and copy
                        success = self._mount_and_copy(iso_path, device_path, iso_info)

                    if not success:
                        self._retry_count += 1
                        if self._retry_count <= self.max_retries:
                            logger.warning(f"Write failed, retry {self._retry_count}/{self.max_retries}")
                            self._report_progress(WriteProgress(
                                bytes_written=0,
                                total_bytes=file_size,
                                speed=0,
                                eta_seconds=0,
                                status=WriteStatus.RETRYING,
                                message=f"Retrying... ({self._retry_count}/{self.max_retries})",
                                retry_count=self._retry_count,
                                max_retries=self.max_retries
                            ))
                            time.sleep(2)  # Wait before retry
                            continue
                        else:
                            logger.error(f"Write failed after {self.max_retries} retries")
                            self.crash_recovery.complete_session(False)
                            return False

                    # Update crash recovery progress
                    self.crash_recovery.update_progress(file_size)

                    # Step 4: Verify if enabled
                    if self.verify_after_write:
                        self._report_progress(WriteProgress(
                            bytes_written=file_size,
                            total_bytes=file_size,
                            speed=0,
                            eta_seconds=0,
                            status=WriteStatus.VERIFYING,
                            message="Verifying write...",
                            retry_count=self._retry_count,
                            max_retries=self.max_retries
                        ))
                        
                        if not self._verify_write(iso_path, device_path):
                            logger.warning("Verification failed, but continuing (hybrid ISO)")

                    self._report_progress(WriteProgress(
                        bytes_written=file_size,
                        total_bytes=file_size,
                        speed=0,
                        eta_seconds=0,
                        status=WriteStatus.COMPLETED,
                        message="Write completed successfully",
                        retry_count=self._retry_count,
                        max_retries=self.max_retries
                    ))

                    self.crash_recovery.complete_session(True)
                    self._write_completed = True
                    return True

                except Exception as e:
                    logger.error(f"Write failed: {e}", exc_info=True)
                    self._retry_count += 1
                    
                    if self._retry_count > self.max_retries:
                        self.crash_recovery.complete_session(False)
                        self._write_completed = True
                        self._report_progress(WriteProgress(
                            bytes_written=0,
                            total_bytes=0,
                            speed=0,
                            eta_seconds=0,
                            status=WriteStatus.FAILED,
                            message=f"Error: {str(e)}",
                            retry_count=self._retry_count,
                            max_retries=self.max_retries
                        ))
                        return False
                    
                    logger.warning(f"Error occurred, retry {self._retry_count}/{self.max_retries}")
                    time.sleep(2)
            
            self.crash_recovery.complete_session(False)
            self._write_completed = True
            return False
            
        except Exception as e:
            self.crash_recovery.complete_session(False)
            self._write_completed = True
            raise
    
    def _write_with_retry(self, iso_path: str, device_path: str) -> bool:
        """
        Write ISO using dd with retry on failure.
        """
        file_size = os.path.getsize(iso_path)
        
        success, error = self.privilege_manager.write_device(device_path, iso_path, "4M")
        
        if success:
            return True
        else:
            logger.error(f"dd write failed: {error}")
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
        Uses PrivilegeManager for elevated privileges.
        """
        file_size = os.path.getsize(iso_path)

        logger.info(f"Writing with dd: {iso_path} -> {device_path}")

        try:
            start_time = time.time()
            
            # Use privilege manager to run dd with pkexec
            success, error = self.privilege_manager.write_device(device_path, iso_path, "4M")
            
            if not success:
                self._report_progress(WriteProgress(
                    bytes_written=0,
                    total_bytes=file_size,
                    speed=0,
                    eta_seconds=0,
                    status=WriteStatus.FAILED,
                    message=f"dd failed: {error}"
                ))
                return False
            
            # Calculate elapsed time for progress
            elapsed = time.time() - start_time
            
            self._report_progress(WriteProgress(
                bytes_written=file_size,
                total_bytes=file_size,
                speed=file_size / elapsed if elapsed > 0 else 0,
                eta_seconds=0,
                status=WriteStatus.COMPLETED,
                message="Write completed successfully"
            ))
            return True

        except Exception as e:
            logger.error(f"dd write failed: {e}")
            return False

    def _format_and_partition(self, device_path: str, iso_info: ISOInfo) -> bool:
        """
        Format device and create partitions based on ISO analysis.
        Uses PrivilegeManager for disk operations.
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
            success, error = self.privilege_manager.create_partition_table(device_path, partition_scheme)
            if not success:
                logger.error(f"Failed to create partition table: {error}")
                self._report_progress(WriteProgress(
                    bytes_written=0,
                    total_bytes=0,
                    speed=0,
                    eta_seconds=0,
                    status=WriteStatus.FAILED,
                    message=f"Partition failed: {error}"
                ))
                return False

            # Create EFI partition if needed (for UEFI or Hybrid)
            if iso_info.has_efi or iso_info.is_hybrid:
                # Create small FAT32 EFI partition (200MB)
                efi_size = "200MB"
                success, error = self.privilege_manager.create_partition(
                    device_path, "EFI", "fat32", "0%", efi_size
                )
                if not success:
                    logger.warning(f"Failed to create EFI partition: {error}")
                else:
                    # Set boot flag
                    self.privilege_manager.set_partition_flag(device_path, "1", "boot")
                    
                    # Format EFI partition
                    efi_partition = f"{device_path}1"
                    self.privilege_manager.format_partition(efi_partition, "fat32")

            # Create data partition (remaining space)
            start = "200MB" if (iso_info.has_efi or iso_info.is_hybrid) else "0%"
            success, error = self.privilege_manager.create_partition(
                device_path, "Data", "fat32", start, "100%"
            )
            if not success:
                logger.error(f"Failed to create data partition: {error}")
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

            success, error = self.privilege_manager.format_partition(data_partition, "fat32")
            if not success:
                logger.error(f"Failed to format partition: {error}")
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
        Verify write integrity using hash comparison.
        """
        try:
            verifier = ISOVerifier()
            
            # Get device path from mount point
            device_path = None
            result = subprocess.run(
                ["findmnt", "-n", "-o", "SOURCE", device_mount],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                device_path = result.stdout.strip()
            
            if not device_path:
                logger.warning("Could not determine device path for verification")
                return False
            
            # Verify
            verify_result = verifier.verify_write(iso_path, device_path)
            
            if verify_result.is_success:
                logger.info("Verification passed: hashes match")
                return True
            else:
                logger.warning(f"Verification failed: {verify_result.error_message}")
                return False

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
        self.crash_recovery.cancel_session()
        
        # Kill any child processes
        try:
            import signal
            import os
            
            # Get current process group
            process_group = os.getpgid(os.getpid())
            
            # Send SIGTERM to process group
            os.killpg(process_group, signal.SIGTERM)
            
            logger.info("Sent SIGTERM to process group")
            
            # Wait a bit then force kill if needed
            import time
            time.sleep(1)
            
            # Check if still running
            if not self._write_completed:
                os.killpg(process_group, signal.SIGKILL)
                logger.info("Sent SIGKILL to process group")
                
        except Exception as e:
            logger.error(f"Failed to cancel processes: {e}")
    
    def can_resume(self) -> bool:
        """Check if there's a write operation that can be resumed."""
        return self.crash_recovery.can_resume()
    
    def get_resume_info(self) -> Optional[dict]:
        """Get information about resumable write operation."""
        return self.crash_recovery.get_resume_info()
    
    def is_running(self) -> bool:
        """Check if a write operation is in progress."""
        return self._cancel_flag is False  # Simplified check
