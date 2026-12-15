"""
Windows ISO support for Lifus.
Handles WIM files and Windows-specific boot structures.
"""

import os
import subprocess
import logging
import tempfile
import shutil
from dataclasses import dataclass
from typing import Optional, List

logger = logging.getLogger(__name__)


@dataclass
class WIMInfo:
    """Information about a WIM file."""
    path: str
    size: int
    size_human: str
    images: List[str]
    boot_wim: bool
    install_wim: bool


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


def is_windows_iso(iso_path: str) -> bool:
    """
    Check if an ISO is a Windows installation image.
    Looks for sources/install.wim or sources/install.esd
    """
    temp_mount = None
    try:
        temp_mount = tempfile.mkdtemp()
        
        result = subprocess.run(
            ["mount", "-o", "loop,ro", iso_path, temp_mount],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            return False
        
        # Check for Windows-specific files
        sources_dir = os.path.join(temp_mount, "sources")
        if not os.path.exists(sources_dir):
            return False
        
        has_install_wim = os.path.exists(os.path.join(sources_dir, "install.wim"))
        has_install_esd = os.path.exists(os.path.join(sources_dir, "install.esd"))
        has_boot_wim = os.path.exists(os.path.join(sources_dir, "boot.wim"))
        
        return has_install_wim or has_install_esd or has_boot_wim
        
    except Exception as e:
        logger.error(f"Failed to check Windows ISO: {e}")
        return False
    finally:
        if temp_mount:
            subprocess.run(["umount", temp_mount], capture_output=True)
            shutil.rmtree(temp_mount, ignore_errors=True)


def get_wim_info(wim_path: str) -> Optional[WIMInfo]:
    """
    Get information about a WIM file using wimlib-imagex.
    """
    if not os.path.exists(wim_path):
        return None
    
    try:
        # Check if wimlib-imagex is available
        result = subprocess.run(
            ["wimlib-imagex", "info", wim_path],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            logger.warning("wimlib-imagex not available or failed")
            return None
        
        # Parse output
        size = os.path.getsize(wim_path)
        images = []
        boot_wim = False
        install_wim = False
        
        in_image_section = False
        for line in result.stdout.split('\n'):
            if line.startswith('['):
                in_image_section = True
                continue
            
            if in_image_section and 'Image Name:' in line:
                name = line.split(':', 1)[1].strip()
                images.append(name)
                
                if 'boot' in name.lower():
                    boot_wim = True
                if 'install' in name.lower():
                    install_wim = True
        
        return WIMInfo(
            path=wim_path,
            size=size,
            size_human=_human_readable_size(size),
            images=images,
            boot_wim=boot_wim,
            install_wim=install_wim
        )
        
    except FileNotFoundError:
        logger.warning("wimlib-imagex not found. Install wimlib package.")
        return None
    except Exception as e:
        logger.error(f"Failed to get WIM info: {e}")
        return None


def extract_wim(wim_path: str, destination: str, image_index: int = 1) -> bool:
    """
    Extract WIM file to destination.
    """
    try:
        result = subprocess.run(
            ["wimlib-imagex", "apply", wim_path, str(image_index), destination],
            capture_output=True,
            text=True,
            timeout=3600  # 1 hour timeout
        )
        
        return result.returncode == 0
        
    except Exception as e:
        logger.error(f"Failed to extract WIM: {e}")
        return False


def prepare_windows_usb(iso_path: str, device_path: str) -> bool:
    """
    Prepare USB drive for Windows installation.
    Creates EFI partition and copies Windows files.
    """
    temp_mount = None
    
    try:
        # Mount ISO
        temp_mount = tempfile.mkdtemp()
        result = subprocess.run(
            ["mount", "-o", "loop,ro", iso_path, temp_mount],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            logger.error(f"Failed to mount ISO: {result.stderr}")
            return False
        
        # Create partition table (GPT for UEFI)
        subprocess.run(
            ["parted", "-s", device_path, "mklabel", "gpt"],
            capture_output=True,
            timeout=30
        )
        
        # Create EFI partition (FAT32, 500MB)
        subprocess.run(
            ["parted", "-s", device_path, "mkpart", "EFI", "fat32", "0%", "500MB"],
            capture_output=True,
            timeout=30
        )
        subprocess.run(
            ["parted", "-s", device_path, "set", "1", "esp", "on"],
            capture_output=True,
            timeout=30
        )
        subprocess.run(
            ["mkfs.fat", "-F", "32", f"{device_path}1"],
            capture_output=True,
            timeout=60
        )
        
        # Create data partition (NTFS, rest of space)
        subprocess.run(
            ["parted", "-s", device_path, "mkpart", "Data", "ntfs", "500MB", "100%"],
            capture_output=True,
            timeout=30
        )
        
        # Format data partition
        subprocess.run(
            ["mkfs.ntfs", "-f", f"{device_path}2"],
            capture_output=True,
            timeout=120
        )
        
        # Mount and copy files
        efi_mount = tempfile.mkdtemp()
        data_mount = tempfile.mkdtemp()
        
        subprocess.run(
            ["mount", f"{device_path}1", efi_mount],
            capture_output=True,
            timeout=30
        )
        subprocess.run(
            ["mount", f"{device_path}2", data_mount],
            capture_output=True,
            timeout=30
        )
        
        # Copy all files from ISO to data partition
        result = subprocess.run(
            ["rsync", "-a", f"{temp_mount}/", data_mount],
            capture_output=True,
            timeout=600
        )
        
        if result.returncode != 0:
            logger.error(f"Failed to copy files: {result.stderr}")
            return False
        
        # Move boot files to EFI partition
        efi_boot = os.path.join(efi_mount, "EFI", "BOOT")
        os.makedirs(efi_boot, exist_ok=True)
        
        boot_wim_src = os.path.join(data_mount, "sources", "boot.wim")
        boot_wim_dst = os.path.join(efi_boot, "boot.wim")
        
        if os.path.exists(boot_wim_src):
            shutil.copy2(boot_wim_src, boot_wim_dst)
        
        # Sync
        subprocess.run(["sync"], timeout=60)
        
        # Cleanup
        subprocess.run(["umount", efi_mount], capture_output=True)
        subprocess.run(["umount", data_mount], capture_output=True)
        shutil.rmtree(efi_mount, ignore_errors=True)
        shutil.rmtree(data_mount, ignore_errors=True)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to prepare Windows USB: {e}")
        return False
    finally:
        if temp_mount:
            subprocess.run(["umount", temp_mount], capture_output=True)
            shutil.rmtree(temp_mount, ignore_errors=True)
