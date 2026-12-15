"""
ISO analyzer module for Lifus.
Analyzes ISO images to determine partition scheme and boot mode.
"""

import os
import subprocess
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class BootMode(Enum):
    BIOS = "BIOS"
    UEFI = "UEFI"
    HYBRID = "Hybrid (BIOS + UEFI)"
    UNKNOWN = "Unknown"


@dataclass
class ISOInfo:
    """Information about an ISO image."""
    path: str
    size: int
    size_human: str
    boot_mode: BootMode
    has_efi: bool
    has_bios: bool
    is_hybrid: bool
    volume_label: str
    file_system: str
    recommended_partition: str
    recommended_filesystem: str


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


def analyze_iso(iso_path: str) -> ISOInfo:
    """
    Analyze an ISO image to determine its boot mode and characteristics.
    """
    if not os.path.exists(iso_path):
        raise FileNotFoundError(f"ISO file not found: {iso_path}")

    size = os.path.getsize(iso_path)
    size_human = _human_readable_size(size)

    has_efi = False
    has_bios = False
    is_hybrid = False
    volume_label = "Unknown"
    file_system = "ISO9660"

    # Try to use isoinfo to analyze ISO
    try:
        result = subprocess.run(
            ["isoinfo", "-d", "-i", iso_path],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            output = result.stdout
            # Parse volume label
            for line in output.split('\n'):
                if 'Volume id:' in line:
                    volume_label = line.split(':', 1)[1].strip()
                    break
    except FileNotFoundError:
        logger.warning("isoinfo not found, using basic analysis")
    except Exception as e:
        logger.warning(f"Failed to analyze ISO with isoinfo: {e}")

    # Check for EFI boot files using 7z or bsdtar
    try:
        result = subprocess.run(
            ["7z", "l", iso_path],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            output = result.stdout
            if 'efi/boot' in output.lower() or 'EFI/BOOT' in output:
                has_efi = True
            if 'isolinux' in output.lower() or 'syslinux' in output.lower():
                has_bios = True
    except FileNotFoundError:
        # Try bsdtar
        try:
            result = subprocess.run(
                ["bsdtar", "tf", iso_path],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                output = result.stdout
                if 'efi/boot' in output.lower() or 'EFI/BOOT' in output:
                    has_efi = True
                if 'isolinux' in output.lower() or 'syslinux' in output.lower():
                    has_bios = True
        except FileNotFoundError:
            logger.warning("Neither 7z nor bsdtar found")

    # If we couldn't detect, try reading first few sectors
    if not has_efi and not has_bios:
        try:
            with open(iso_path, 'rb') as f:
                # Read first 100KB to check for hybrid signature
                header = f.read(102400)
                # Check for EFI signature
                if b'\\xefi' in header.lower() or b'EFI' in header:
                    has_efi = True
                # Check for BIOS boot signature
                if b'isolinux' in header.lower() or b'ISOLINUX' in header:
                    has_bios = True
        except Exception as e:
            logger.warning(f"Failed to read ISO header: {e}")

    # Determine boot mode
    if has_efi and has_bios:
        boot_mode = BootMode.HYBRID
        is_hybrid = True
    elif has_efi:
        boot_mode = BootMode.UEFI
    elif has_bios:
        boot_mode = BootMode.BIOS
    else:
        boot_mode = BootMode.UNKNOWN

    # Recommendations based on analysis
    if is_hybrid:
        recommended_partition = "GPT"
        recommended_filesystem = "FAT32"
    elif has_efi:
        recommended_partition = "GPT"
        recommended_filesystem = "FAT32"
    elif has_bios:
        recommended_partition = "MBR"
        recommended_filesystem = "FAT32"
    else:
        recommended_partition = "MBR"
        recommended_filesystem = "FAT32"

    return ISOInfo(
        path=iso_path,
        size=size,
        size_human=size_human,
        boot_mode=boot_mode,
        has_efi=has_efi,
        has_bios=has_bios,
        is_hybrid=is_hybrid,
        volume_label=volume_label,
        file_system=file_system,
        recommended_partition=recommended_partition,
        recommended_filesystem=recommended_filesystem
    )
