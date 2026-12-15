"""
ISO preview module for Lifus.
Shows contents of ISO images before writing.
"""

import os
import subprocess
import logging
import tempfile
import shutil
from dataclasses import dataclass
from typing import List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ISOFileEntry:
    """Represents a file in an ISO."""
    path: str
    size: int
    size_human: str
    is_directory: bool


@dataclass
class ISOPreview:
    """Preview information for an ISO."""
    total_files: int
    total_size: int
    total_size_human: str
    files: List[ISOFileEntry]
    boot_files: List[str]
    has_efi: bool
    has_bios: bool
    volume_label: str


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


def preview_iso(iso_path: str) -> Optional[ISOPreview]:
    """
    Preview contents of an ISO image.
    Returns file list and boot information.
    """
    if not os.path.exists(iso_path):
        return None
    
    temp_mount = None
    
    try:
        # Create temporary mount point
        temp_mount = tempfile.mkdtemp()
        
        # Mount ISO
        result = subprocess.run(
            ["mount", "-o", "loop,ro", iso_path, temp_mount],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            logger.error(f"Failed to mount ISO: {result.stderr}")
            return None
        
        # Walk directory tree
        files = []
        boot_files = []
        total_size = 0
        has_efi = False
        has_bios = False
        
        for dirpath, dirnames, filenames in os.walk(temp_mount):
            # Directories
            for dirname in dirnames:
                full_path = os.path.join(dirpath, dirname)
                rel_path = os.path.relpath(full_path, temp_mount)
                
                files.append(ISOFileEntry(
                    path=rel_path,
                    size=0,
                    size_human="0 B",
                    is_directory=True
                ))
            
            # Files
            for filename in filenames:
                full_path = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(full_path, temp_mount)
                
                try:
                    size = os.path.getsize(full_path)
                except:
                    size = 0
                
                total_size += size
                
                files.append(ISOFileEntry(
                    path=rel_path,
                    size=size,
                    size_human=_human_readable_size(size),
                    is_directory=False
                ))
                
                # Check for boot files
                lower_path = rel_path.lower()
                if 'efi/boot' in lower_path or 'bootia32.efi' in lower_path or 'bootx64.efi' in lower_path:
                    boot_files.append(rel_path)
                    has_efi = True
                if 'isolinux' in lower_path or 'syslinux' in lower_path or 'grub' in lower_path:
                    boot_files.append(rel_path)
                    has_bios = True
        
        # Sort files by path
        files.sort(key=lambda x: x.path)
        
        # Get volume label
        volume_label = "Unknown"
        result = subprocess.run(
            ["isoinfo", "-d", "-i", iso_path],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            for line in result.stdout.split('\n'):
                if 'Volume id:' in line:
                    volume_label = line.split(':', 1)[1].strip()
                    break
        
        return ISOPreview(
            total_files=len([f for f in files if not f.is_directory]),
            total_size=total_size,
            total_size_human=_human_readable_size(total_size),
            files=files,
            boot_files=boot_files,
            has_efi=has_efi,
            has_bios=has_bios,
            volume_label=volume_label
        )
        
    except Exception as e:
        logger.error(f"Failed to preview ISO: {e}")
        return None
    finally:
        # Cleanup
        if temp_mount:
            subprocess.run(["umount", temp_mount], capture_output=True)
            shutil.rmtree(temp_mount, ignore_errors=True)
