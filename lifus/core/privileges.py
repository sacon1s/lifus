"""
Privilege escalation helper for Lifus.
Uses pkexec/polkit to run commands requiring root privileges.
"""

import subprocess
import logging
import os
from typing import List, Optional, Tuple

logger = logging.getLogger(__name__)


class PrivilegeError(Exception):
    """Raised when privilege escalation fails."""
    pass


class PrivilegeManager:
    """Manages privilege escalation for disk operations."""
    
    def __init__(self):
        self._check_pkexec()
    
    def _check_pkexec(self):
        """Check if pkexec is available."""
        result = subprocess.run(
            ["which", "pkexec"],
            capture_output=True
        )
        self.pkexec_available = (result.returncode == 0)
        
        if not self.pkexec_available:
            logger.warning("pkexec not found. Some operations will require sudo.")
    
    def run_privileged(self, cmd: List[str], timeout: int = 300) -> Tuple[bool, str, str]:
        """
        Run command with elevated privileges using pkexec.
        
        Args:
            cmd: Command to run (will be prefixed with pkexec)
            timeout: Timeout in seconds
        
        Returns:
            Tuple of (success, stdout, stderr)
        """
        if not self.pkexec_available:
            # Fallback to sudo if pkexec not available
            return self._run_with_sudo(cmd, timeout)
        
        # Build pkexec command
        pkexec_cmd = ["pkexec"] + cmd
        
        logger.info(f"Running privileged command: {' '.join(pkexec_cmd)}")
        
        try:
            result = subprocess.run(
                pkexec_cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            if result.returncode == 0:
                logger.info("Privileged command completed successfully")
                return (True, result.stdout, result.stderr)
            else:
                error_msg = result.stderr.strip() if result.stderr else "Unknown error"
                logger.error(f"Privileged command failed: {error_msg}")
                return (False, result.stdout, error_msg)
                
        except subprocess.TimeoutExpired:
            error_msg = f"Command timed out after {timeout}s"
            logger.error(error_msg)
            return (False, "", error_msg)
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Privileged command failed: {error_msg}")
            return (False, "", error_msg)
    
    def _run_with_sudo(self, cmd: List[str], timeout: int = 300) -> Tuple[bool, str, str]:
        """Fallback to sudo if pkexec not available."""
        sudo_cmd = ["sudo"] + cmd
        
        try:
            result = subprocess.run(
                sudo_cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            if result.returncode == 0:
                return (True, result.stdout, result.stderr)
            else:
                return (False, result.stdout, result.stderr)
                
        except Exception as e:
            return (False, "", str(e))
    
    def write_device(self, device_path: str, image_path: str, block_size: str = "4M") -> Tuple[bool, str]:
        """
        Write image to device using dd with elevated privileges.
        
        Args:
            device_path: Target device (e.g., /dev/sdb)
            image_path: Source image file
            block_size: Block size for dd (default 4M)
        
        Returns:
            Tuple of (success, error_message)
        """
        cmd = [
            "dd",
            f"if={image_path}",
            f"of={device_path}",
            f"bs={block_size}",
            "status=progress",
            "conv=fsync"
        ]
        
        success, stdout, stderr = self.run_privileged(cmd, timeout=7200)  # 2 hour timeout for large images
        
        return (success, stderr)
    
    def create_partition_table(self, device_path: str, label_type: str = "gpt") -> Tuple[bool, str]:
        """
        Create partition table on device.
        
        Args:
            device_path: Target device
            label_type: Partition table type (gpt or msdos)
        
        Returns:
            Tuple of (success, error_message)
        """
        cmd = [
            "parted", "-s", device_path, "mklabel", label_type
        ]
        
        success, stdout, stderr = self.run_privileged(cmd)
        return (success, stderr)
    
    def create_partition(self, device_path: str, name: str, fs_type: str, start: str, end: str) -> Tuple[bool, str]:
        """
        Create partition on device.
        
        Args:
            device_path: Target device
            name: Partition name
            fs_type: Filesystem type (fat32, ntfs, ext4)
            start: Start position (e.g., 0%, 500MB)
            end: End position (e.g., 100%, 500MB)
        
        Returns:
            Tuple of (success, error_message)
        """
        cmd = [
            "parted", "-s", device_path, "mkpart", name, fs_type, start, end
        ]
        
        success, stdout, stderr = self.run_privileged(cmd)
        return (success, stderr)
    
    def set_partition_flag(self, device_path: str, partition: str, flag: str, state: str = "on") -> Tuple[bool, str]:
        """
        Set partition flag (e.g., boot, esp).
        """
        cmd = [
            "parted", "-s", device_path, "set", partition, flag, state
        ]
        
        success, stdout, stderr = self.run_privileged(cmd)
        return (success, stderr)
    
    def format_partition(self, partition_path: str, fs_type: str) -> Tuple[bool, str]:
        """
        Format partition with filesystem.
        
        Args:
            partition_path: Partition path (e.g., /dev/sdb1)
            fs_type: Filesystem type (fat32, ntfs, ext4, exfat)
        
        Returns:
            Tuple of (success, error_message)
        """
        if fs_type == "fat32":
            cmd = ["mkfs.fat", "-F", "32", partition_path]
        elif fs_type == "ntfs":
            cmd = ["mkfs.ntfs", "-f", partition_path]
        elif fs_type == "ext4":
            cmd = ["mkfs.ext4", partition_path]
        elif fs_type == "exfat":
            cmd = ["mkfs.exfat", partition_path]
        else:
            return (False, f"Unknown filesystem: {fs_type}")
        
        success, stdout, stderr = self.run_privileged(cmd, timeout=120)
        return (success, stderr)
    
    def mount_device(self, device_path: str, mount_point: str, options: str = "") -> Tuple[bool, str]:
        """
        Mount device (requires root for some operations).
        
        Note: For regular user mounting, use udisksctl instead.
        """
        cmd = ["mount"]
        if options:
            cmd.extend(["-o", options])
        cmd.extend([device_path, mount_point])
        
        success, stdout, stderr = self.run_privileged(cmd, timeout=30)
        return (success, stderr)
    
    def unmount_device(self, device_path: str) -> Tuple[bool, str]:
        """
        Unmount device.
        """
        # Try udisksctl first (doesn't require root)
        result = subprocess.run(
            ["udisksctl", "unmount", "-b", device_path],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            return (True, "")
        
        # Fallback to umount with pkexec
        cmd = ["umount", device_path]
        success, stdout, stderr = self.run_privileged(cmd, timeout=30)
        return (success, stderr)
    
    def sync_device(self) -> Tuple[bool, str]:
        """
        Sync all pending writes.
        """
        cmd = ["sync"]
        success, stdout, stderr = self.run_privileged(cmd, timeout=60)
        return (success, stderr)
    
    def blkdiscard(self, device_path: str) -> Tuple[bool, str]:
        """
        Discard all blocks on device (TRIM for SSD/USB).
        """
        cmd = ["blkdiscard", device_path]
        success, stdout, stderr = self.run_privileged(cmd, timeout=300)
        return (success, stderr)
