"""
Device safety validator for Lifus.
Ensures safe device selection before write operations.
"""

import os
import logging
import subprocess
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional

logger = logging.getLogger(__name__)


class DeviceRisk(Enum):
    """Risk level of a device."""
    SAFE = "safe"
    CAUTION = "caution"
    DANGEROUS = "dangerous"
    BLOCKED = "blocked"


@dataclass
class DeviceValidation:
    """Validation result for a device."""
    device_path: str
    is_removable: bool
    is_usb: bool
    is_system_disk: bool
    is_mounted: bool
    has_os: bool
    size_gb: float
    risk: DeviceRisk
    warnings: List[str]
    can_write: bool


class DeviceValidator:
    """Validates device safety before write operations."""
    
    # Known system disk patterns
    SYSTEM_PATTERNS = [
        "/dev/sda",  # Usually system disk
        "/dev/nvme0",  # Usually system NVMe
    ]
    
    # Minimum USB size (128MB)
    MIN_USB_SIZE_MB = 128
    
    # Maximum USB size (2TB)
    MAX_USB_SIZE_TB = 2
    
    def __init__(self):
        self.system_root = self._find_system_root()
    
    def _find_system_root(self) -> Optional[str]:
        """Find the device where system root (/) is mounted."""
        try:
            result = subprocess.run(
                ["findmnt", "-n", "-o", "SOURCE", "/"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                device = result.stdout.strip()
                # Get base device (e.g., /dev/sda1 -> /dev/sda)
                if device:
                    return self._get_base_device(device)
        except Exception as e:
            logger.warning(f"Failed to find system root: {e}")
        return None
    
    def _get_base_device(self, partition: str) -> str:
        """Get base device from partition (e.g., /dev/sda1 -> /dev/sda)."""
        if partition.startswith("/dev/"):
            part = partition[5:]
            # Remove partition number
            base = ''.join(c for c in part if not c.isdigit())
            return f"/dev/{base}"
        return partition
    
    def validate_device(self, device_path: str) -> DeviceValidation:
        """
        Validate device safety before write.
        
        Args:
            device_path: Device path (e.g., /dev/sdb)
        
        Returns:
            DeviceValidation with risk assessment
        """
        warnings = []
        is_removable = False
        is_usb = False
        is_system_disk = False
        is_mounted = False
        has_os = False
        size_gb = 0.0
        
        try:
            # Get device info from lsblk
            result = subprocess.run(
                ["lsblk", "-J", "-b", "-o", "NAME,SIZE,TYPE,TRAN,RM,MOUNTPOINTS"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                return DeviceValidation(
                    device_path=device_path,
                    is_removable=False,
                    is_usb=False,
                    is_system_disk=False,
                    is_mounted=False,
                    has_os=False,
                    size_gb=0,
                    risk=DeviceRisk.BLOCKED,
                    warnings=["Failed to get device info"],
                    can_write=False
                )
            
            import json
            data = json.loads(result.stdout)
            
            # Find device in list
            device_info = None
            for dev in data.get("blockdevices", []):
                if f"/dev/{dev['name']}" == device_path:
                    device_info = dev
                    break
            
            if not device_info:
                return DeviceValidation(
                    device_path=device_path,
                    is_removable=False,
                    is_usb=False,
                    is_system_disk=False,
                    is_mounted=False,
                    has_os=False,
                    size_gb=0,
                    risk=DeviceRisk.BLOCKED,
                    warnings=["Device not found in lsblk"],
                    can_write=False
                )
            
            # Extract properties
            is_removable = device_info.get("rm") == "1" or device_info.get("rm") == 1
            transport = device_info.get("tran", "").lower()
            is_usb = transport == "usb"
            size_bytes = int(device_info.get("size", 0))
            size_gb = size_bytes / (1024 ** 3)
            
            # Check if system disk
            if self.system_root and device_path.startswith(self.system_root):
                is_system_disk = True
                warnings.append("⚠️ This may be the system disk!")
            
            # Check if device is in system patterns
            for pattern in self.SYSTEM_PATTERNS:
                if device_path.startswith(pattern):
                    is_system_disk = True
                    warnings.append(f"⚠️ Device matches system pattern: {pattern}")
            
            # Check mount points
            mount_points = device_info.get("mountpoints", [])
            if isinstance(mount_points, list):
                is_mounted = any(mp for mp in mount_points if mp)
                
                # Check for OS indicators
                for mp in mount_points:
                    if mp and os.path.exists(mp):
                        # Check for OS directories
                        if os.path.exists(os.path.join(mp, "etc")) or \
                           os.path.exists(os.path.join(mp, "Windows")):
                            has_os = True
                            warnings.append("⚠️ Device contains OS files!")
            
            # Check children (partitions)
            children = device_info.get("children", [])
            for child in children:
                child_mounts = child.get("mountpoints", [])
                if isinstance(child_mounts, list):
                    for mp in child_mounts:
                        if mp and os.path.exists(mp):
                            is_mounted = True
                            if os.path.exists(os.path.join(mp, "etc")) or \
                               os.path.exists(os.path.join(mp, "Windows")):
                                has_os = True
            
            if is_mounted:
                warnings.append("⚠️ Device is currently mounted")
            
            # Determine risk level
            risk = self._calculate_risk(
                is_removable=is_removable,
                is_usb=is_usb,
                is_system_disk=is_system_disk,
                is_mounted=is_mounted,
                has_os=has_os,
                size_gb=size_gb
            )
            
            can_write = risk in [DeviceRisk.SAFE, DeviceRisk.CAUTION]
            
            return DeviceValidation(
                device_path=device_path,
                is_removable=is_removable,
                is_usb=is_usb,
                is_system_disk=is_system_disk,
                is_mounted=is_mounted,
                has_os=has_os,
                size_gb=size_gb,
                risk=risk,
                warnings=warnings,
                can_write=can_write
            )
            
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return DeviceValidation(
                device_path=device_path,
                is_removable=False,
                is_usb=False,
                is_system_disk=False,
                is_mounted=False,
                has_os=False,
                size_gb=0,
                risk=DeviceRisk.BLOCKED,
                warnings=[f"Validation error: {str(e)}"],
                can_write=False
            )
    
    def _calculate_risk(
        self,
        is_removable: bool,
        is_usb: bool,
        is_system_disk: bool,
        is_mounted: bool,
        has_os: bool,
        size_gb: float
    ) -> DeviceRisk:
        """Calculate device risk level."""
        
        # BLOCKED: System disk or has OS
        if is_system_disk or has_os:
            return DeviceRisk.BLOCKED
        
        # DANGEROUS: Not removable and not USB
        if not is_removable and not is_usb:
            return DeviceRisk.DANGEROUS
        
        # CAUTION: Mounted or unusual size
        if is_mounted:
            return DeviceRisk.CAUTION
        
        if size_gb < (self.MIN_USB_SIZE_MB / 1024) or size_gb > self.MAX_USB_SIZE_TB:
            return DeviceRisk.CAUTION
        
        # SAFE: Removable USB, not mounted, no OS
        if is_removable or is_usb:
            return DeviceRisk.SAFE
        
        return DeviceRisk.DANGEROUS
    
    def is_safe_to_write(self, device_path: str) -> tuple[bool, List[str]]:
        """
        Quick check if device is safe to write.
        
        Returns:
            Tuple of (is_safe, warnings)
        """
        validation = self.validate_device(device_path)
        return validation.can_write, validation.warnings
