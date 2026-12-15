"""
EFI bootloader installation for Lifus.
Installs GRUB and Syslinux bootloaders.
"""

import os
import subprocess
import logging
import tempfile
import shutil

logger = logging.getLogger(__name__)


def install_grub(device_path: str, partition: str, efi_partition: str = None) -> bool:
    """
    Install GRUB bootloader.
    
    Args:
        device_path: Device path (e.g., /dev/sdb)
        partition: Boot partition (e.g., /dev/sdb1)
        efi_partition: EFI system partition (optional, for UEFI)
    
    Returns:
        True if successful
    """
    try:
        # Check if grub-install is available
        result = subprocess.run(
            ["which", "grub-install"],
            capture_output=True
        )
        
        if result.returncode != 0:
            logger.error("grub-install not found. Install grub package.")
            return False
        
        temp_mount = tempfile.mkdtemp()
        
        # Mount partition
        subprocess.run(
            ["mount", partition, temp_mount],
            capture_output=True,
            timeout=30
        )
        
        # Install GRUB for BIOS
        if efi_partition is None:
            result = subprocess.run(
                ["grub-install", "--boot-directory", temp_mount, device_path],
                capture_output=True,
                text=True,
                timeout=60
            )
        else:
            # Install GRUB for UEFI
            efi_mount = tempfile.mkdtemp()
            subprocess.run(
                ["mount", efi_partition, efi_mount],
                capture_output=True,
                timeout=30
            )
            
            result = subprocess.run(
                ["grub-install", "--boot-directory", temp_mount, 
                 "--efi-directory", efi_mount, "--target", "x86_64-efi"],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            subprocess.run(["umount", efi_mount], capture_output=True)
            shutil.rmtree(efi_mount, ignore_errors=True)
        
        subprocess.run(["umount", temp_mount], capture_output=True)
        shutil.rmtree(temp_mount, ignore_errors=True)
        
        if result.returncode != 0:
            logger.error(f"GRUB installation failed: {result.stderr}")
            return False
        
        logger.info("GRUB installed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to install GRUB: {e}")
        return False


def install_syslinux(partition: str) -> bool:
    """
    Install Syslinux bootloader.
    
    Args:
        partition: Boot partition (e.g., /dev/sdb1)
    
    Returns:
        True if successful
    """
    try:
        # Check if syslinux is available
        result = subprocess.run(
            ["which", "syslinux"],
            capture_output=True
        )
        
        if result.returncode != 0:
            logger.error("syslinux not found. Install syslinux package.")
            return False
        
        # Install Syslinux
        result = subprocess.run(
            ["syslinux", partition],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode != 0:
            logger.error(f"Syslinux installation failed: {result.stderr}")
            return False
        
        # Create syslinux.cfg if not exists
        temp_mount = tempfile.mkdtemp()
        subprocess.run(
            ["mount", partition, temp_mount],
            capture_output=True,
            timeout=30
        )
        
        syslinux_cfg = os.path.join(temp_mount, "syslinux.cfg")
        if not os.path.exists(syslinux_cfg):
            with open(syslinux_cfg, 'w') as f:
                f.write("""DEFAULT linux
LABEL linux
  KERNEL /vmlinuz
  APPEND initrd=/initrd.img
""")
        
        subprocess.run(["umount", temp_mount], capture_output=True)
        shutil.rmtree(temp_mount, ignore_errors=True)
        
        logger.info("Syslinux installed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to install Syslinux: {e}")
        return False


def create_grub_config(partition: str, iso_name: str = "Linux") -> bool:
    """
    Create GRUB configuration file.
    """
    try:
        temp_mount = tempfile.mkdtemp()
        subprocess.run(
            ["mount", partition, temp_mount],
            capture_output=True,
            timeout=30
        )
        
        grub_dir = os.path.join(temp_mount, "boot", "grub")
        os.makedirs(grub_dir, exist_ok=True)
        
        grub_cfg = os.path.join(grub_dir, "grub.cfg")
        with open(grub_cfg, 'w') as f:
            f.write(f"""# GRUB configuration created by Lifus
set timeout=10
set default=0

menuentry "{iso_name} Live" {{
    search --set=root --file /vmlinuz
    linux /vmlinuz boot=live
    initrd /initrd.img
}}
""")
        
        subprocess.run(["umount", temp_mount], capture_output=True)
        shutil.rmtree(temp_mount, ignore_errors=True)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to create GRUB config: {e}")
        return False
