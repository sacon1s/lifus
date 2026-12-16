"""
USB device detection and management for Lifus.
Uses lsblk and /sys/block to enumerate removable drives.
"""

import os
import subprocess
import json
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class USBDevice:
    """Represents a removable USB storage device."""
    path: str           # e.g. /dev/sdb
    name: str           # e.g. sdb
    model: str          # device model name
    vendor: str         # device vendor
    size: int           # size in bytes
    size_human: str     # human-readable size
    removable: bool     # whether the device is removable
    partitions: List[str]  # partition paths

    @property
    def size_mb(self) -> float:
        return self.size / (1024 * 1024)

    @property
    def size_gb(self) -> float:
        return self.size / (1024 * 1024 * 1024)

    def __str__(self) -> str:
        return f"{self.path} - {self.model} ({self.size_human})"


def _human_readable_size(size_bytes: int) -> str:
    """Convert bytes to human-readable string."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def _read_sysfs(device_name: str, attribute: str) -> str:
    """Read a sysfs attribute for a block device."""
    path = f"/sys/block/{device_name}/{attribute}"
    try:
        with open(path, 'r') as f:
            return f.read().strip()
    except (FileNotFoundError, PermissionError):
        return ""


def _get_device_model(device_name: str) -> str:
    """Get the model name of a block device."""
    model = _read_sysfs(device_name, "device/model")
    return model.strip() if model else "Unknown Device"


def _get_device_vendor(device_name: str) -> str:
    """Get the vendor name of a block device."""
    vendor = _read_sysfs(device_name, "device/vendor")
    return vendor.strip() if vendor else "Unknown"


def _get_partitions(device_name: str) -> List[str]:
    """Get list of partitions for a device."""
    partitions = []
    device_path = f"/sys/block/{device_name}"
    try:
        for entry in os.listdir(device_path):
            if entry.startswith(device_name) and os.path.exists(f"/dev/{entry}"):
                partitions.append(f"/dev/{entry}")
    except (FileNotFoundError, PermissionError):
        pass
    return sorted(partitions)


def list_removable_devices() -> List[USBDevice]:
    """
    List all removable block devices (USB drives, etc.).
    Uses lsblk for reliable device enumeration.
    Only returns devices marked as removable to prevent accidental data loss.
    """
    devices: List[USBDevice] = []

    try:
        result = subprocess.run(
            ["lsblk", "-J", "-b", "-o", "NAME,SIZE,TYPE,TRAN,RM,MODEL,VENDOR,MOUNTPOINT"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode != 0:
            print(f"lsblk error: {result.stderr}")
            return devices

        data = json.loads(result.stdout)
        blockdevices = data.get("blockdevices", [])

        for dev in blockdevices:
            # Only consider disk-type devices
            if dev.get("type") != "disk":
                continue

            # CRITICAL SAFETY: Only process devices marked as removable (RM=1)
            # OR devices with USB transport type
            # This prevents accidental formatting of internal drives
            # but allows USB SSDs that may report RM=0
            is_removable = dev.get("rm") == "1" or dev.get("rm") == 1
            transport = dev.get("tran", "").lower()
            
            # Accept if:
            # 1. Marked as removable (RM=1), OR
            # 2. USB transport type (even if RM=0, some USB SSDs do this)
            is_usb = transport == "usb"
            
            if not is_removable and not is_usb:
                continue
            
            # Additional safety: reject known internal transports
            if transport in ["sata", "nvme", "scsi", "ata"]:
                # Only accept if explicitly marked as removable
                if not is_removable:
                    continue

            name = dev["name"]
            size = int(dev.get("size", 0) or 0)
            model = dev.get("model", "").strip() or _get_device_model(name)
            vendor = dev.get("vendor", "").strip() or _get_device_vendor(name)

            # Safety: skip very small devices (< 128MB) - likely not USB drives
            if size < 128 * 1024 * 1024:
                continue
            
            # Safety: skip very large devices (> 2TB) - likely not USB drives
            # Most USB drives are < 2TB
            if size > 2 * 1024 * 1024 * 1024 * 1024:
                continue

            # Get partitions
            partitions = []
            children = dev.get("children", [])
            for child in children:
                if child.get("type") == "part":
                    partitions.append(f"/dev/{child['name']}")

            if not partitions:
                partitions = _get_partitions(name)

            device = USBDevice(
                path=f"/dev/{name}",
                name=name,
                model=model,
                vendor=vendor,
                size=size,
                size_human=_human_readable_size(size),
                removable=True,
                partitions=partitions
            )
            devices.append(device)

    except FileNotFoundError:
        print("Error: lsblk not found. Install util-linux package.")
    except subprocess.TimeoutExpired:
        print("Error: lsblk timed out.")
    except json.JSONDecodeError:
        print("Error: Failed to parse lsblk output.")
    except Exception as e:
        print(f"Error listing devices: {e}")

    return devices


def is_device_mounted(device_path: str) -> bool:
    """Check if any partition of the device is currently mounted."""
    try:
        result = subprocess.run(
            ["lsblk", "-J", "-o", "NAME,MOUNTPOINT"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode != 0:
            return False

        data = json.loads(result.stdout)
        dev_name = os.path.basename(device_path)

        def check_mountpoint(devices):
            for dev in devices:
                if dev.get("mountpoint"):
                    name = dev.get("name", "")
                    if name.startswith(dev_name):
                        return True
                children = dev.get("children", [])
                if children and check_mountpoint(children):
                    return True
            return False

        return check_mountpoint(data.get("blockdevices", []))

    except Exception:
        return False


def unmount_device(device_path: str) -> bool:
    """Unmount all partitions of a device."""
    try:
        result = subprocess.run(
            ["lsblk", "-J", "-o", "NAME,MOUNTPOINT"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode != 0:
            return False

        data = json.loads(result.stdout)
        dev_name = os.path.basename(device_path)
        unmounted = True

        def unmount_partitions(devices):
            nonlocal unmounted
            for dev in devices:
                name = dev.get("name", "")
                mountpoint = dev.get("mountpoint")
                if mountpoint and name.startswith(dev_name):
                    r = subprocess.run(
                        ["udisksctl", "unmount", "-b", f"/dev/{name}"],
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    if r.returncode != 0:
                        # Fallback to umount
                        subprocess.run(
                            ["umount", f"/dev/{name}"],
                            capture_output=True,
                            text=True,
                            timeout=30
                        )
                children = dev.get("children", [])
                if children:
                    unmount_partitions(children)

        unmount_partitions(data.get("blockdevices", []))
        return unmounted

    except Exception as e:
        print(f"Error unmounting device: {e}")
        return False
