"""
Multi-boot USB creator for Lifus.
Create USB drives with multiple ISO images (Ventoy-style).
"""

import os
import subprocess
import logging
import shutil
from dataclasses import dataclass
from typing import List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ISOEntry:
    """ISO entry in multi-boot USB."""
    path: str
    name: str
    size: int
    size_human: str


class MultiBootCreator:
    """Creates multi-boot USB drives."""
    
    def __init__(self):
        self.iso_entries: List[ISOEntry] = []
    
    def add_iso(self, iso_path: str) -> bool:
        """Add ISO to multi-boot list."""
        if not os.path.exists(iso_path):
            logger.error(f"ISO not found: {iso_path}")
            return False
        
        name = os.path.basename(iso_path)
        size = os.path.getsize(iso_path)
        size_human = self._human_size(size)
        
        self.iso_entries.append(ISOEntry(
            path=iso_path,
            name=name,
            size=size,
            size_human=size_human
        ))
        
        logger.info(f"Added ISO: {name} ({size_human})")
        return True
    
    def remove_iso(self, index: int) -> bool:
        """Remove ISO from list."""
        if 0 <= index < len(self.iso_entries):
            removed = self.iso_entries.pop(index)
            logger.info(f"Removed ISO: {removed.name}")
            return True
        return False
    
    def get_total_size(self) -> int:
        """Get total size of all ISOs."""
        return sum(entry.size for entry in self.iso_entries)
    
    def get_total_size_human(self) -> str:
        """Get total size in human format."""
        return self._human_size(self.get_total_size())
    
    def create_multiboot_usb(self, device_path: str, progress_callback=None) -> bool:
        """
        Create multi-boot USB drive.
        
        Creates:
        - EFI partition with GRUB bootloader
        - Data partition with ISO files
        - GRUB menu with all ISOs
        """
        try:
            if not self.iso_entries:
                logger.error("No ISOs added")
                return False
            
            # Report progress
            if progress_callback:
                progress_callback("Creating partition table...", 0)
            
            # Create partition table (GPT for UEFI compatibility)
            result = subprocess.run(
                ["parted", "-s", device_path, "mklabel", "gpt"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                logger.error(f"Failed to create partition table: {result.stderr}")
                return False
            
            # Create EFI partition (500MB FAT32)
            if progress_callback:
                progress_callback("Creating EFI partition...", 10)
            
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
            
            # Create data partition (remaining space, exFAT for large files)
            if progress_callback:
                progress_callback("Creating data partition...", 20)
            
            subprocess.run(
                ["parted", "-s", device_path, "mkpart", "Data", "exfat", "500MB", "100%"],
                capture_output=True,
                timeout=30
            )
            
            # Try to format as exFAT, fallback to FAT32
            result = subprocess.run(
                ["mkfs.exfat", f"{device_path}2"],
                capture_output=True,
                timeout=120
            )
            
            if result.returncode != 0:
                logger.warning("exFAT not available, using FAT32")
                subprocess.run(
                    ["mkfs.fat", "-F", "32", f"{device_path}2"],
                    capture_output=True,
                    timeout=120
                )
            
            # Mount partitions
            if progress_callback:
                progress_callback("Mounting partitions...", 30)
            
            efi_mount = self._create_temp_mount()
            data_mount = self._create_temp_mount()
            
            subprocess.run(["mount", f"{device_path}1", efi_mount], timeout=30)
            subprocess.run(["mount", f"{device_path}2", data_mount], timeout=30)
            
            # Install GRUB to EFI partition
            if progress_callback:
                progress_callback("Installing GRUB bootloader...", 40)
            
            self._install_grub_multiboot(efi_mount)
            
            # Copy ISOs to data partition
            total_isos = len(self.iso_entries)
            for i, entry in enumerate(self.iso_entries):
                progress = 40 + int((i / total_isos) * 50)
                if progress_callback:
                    progress_callback(f"Copying {entry.name}...", progress)
                
                dest_path = os.path.join(data_mount, entry.name)
                shutil.copy2(entry.path, dest_path)
            
            # Create GRUB menu
            if progress_callback:
                progress_callback("Creating boot menu...", 90)
            
            self._create_grub_menu(efi_mount, data_mount, self.iso_entries)
            
            # Sync and cleanup
            if progress_callback:
                progress_callback("Finalizing...", 95)
            
            subprocess.run(["sync"], timeout=60)
            
            subprocess.run(["umount", efi_mount], capture_output=True)
            subprocess.run(["umount", data_mount], capture_output=True)
            
            shutil.rmtree(efi_mount, ignore_errors=True)
            shutil.rmtree(data_mount, ignore_errors=True)
            
            if progress_callback:
                progress_callback("Complete!", 100)
            
            logger.info(f"Multi-boot USB created with {total_isos} ISOs")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create multi-boot USB: {e}")
            return False
    
    def _install_grub_multiboot(self, efi_mount: str):
        """Install GRUB for multi-boot."""
        # Create directory structure
        grub_dir = os.path.join(efi_mount, "EFI", "BOOT")
        os.makedirs(grub_dir, exist_ok=True)
        
        # Copy GRUB EFI binary
        grub_efi = "/usr/share/grub/x86_64-efi/grub.efi"
        if os.path.exists(grub_efi):
            shutil.copy2(grub_efi, os.path.join(grub_dir, "BOOTx64.EFI"))
        
        # Create minimal GRUB config
        grub_cfg = os.path.join(grub_dir, "grub.cfg")
        with open(grub_cfg, 'w') as f:
            f.write("""
# Multi-boot GRUB configuration
# Generated by Lifus

set timeout=10
set default=0

# Search for data partition
search --set=root --file /lifus_menu.cfg

if [ -f /lifus_menu.cfg ]; then
    configfile /lifus_menu.cfg
fi
""")
    
    def _create_grub_menu(self, efi_mount: str, data_mount: str, iso_entries: List[ISOEntry]):
        """Create GRUB menu for all ISOs."""
        # Create menu in data partition root
        menu_path = os.path.join(data_mount, "lifus_menu.cfg")
        
        with open(menu_path, 'w') as f:
            f.write("# Lifus Multi-Boot Menu\n")
            f.write("# Generated by Lifus\n\n")
            f.write("set timeout=15\n")
            f.write("set default=0\n\n")
            
            # Add menu entries for each ISO
            for i, entry in enumerate(iso_entries):
                menu_name = entry.name.replace('.iso', '').replace('_', ' ').title()
                
                f.write(f"menuentry \"{menu_name}\" {{\n")
                f.write(f"    set isofile=\"/{entry.name}\"\n")
                f.write(f"    loopback loop $isofile\n")
                
                # Try to detect ISO type and add appropriate boot parameters
                if self._is_linux_iso(entry.name):
                    f.write(f"    linux (loop)/boot/vmlinuz boot=live findiso=$isofile\n")
                    f.write(f"    initrd (loop)/boot/initrd.img\n")
                elif self._is_windows_iso(entry.name):
                    f.write(f"    chainloader (loop)/efi/boot/bootx64.efi\n")
                else:
                    # Generic fallback
                    f.write(f"    chainloader (loop)/efi/boot/bootx64.efi\n")
                
                f.write("}\n\n")
    
    def _is_linux_iso(self, filename: str) -> bool:
        """Check if ISO is likely Linux."""
        linux_distros = ['ubuntu', 'debian', 'fedora', 'arch', 'mint', 'kali', 'centos', 'opensuse']
        return any(distro in filename.lower() for distro in linux_distros)
    
    def _is_windows_iso(self, filename: str) -> bool:
        """Check if ISO is likely Windows."""
        return 'windows' in filename.lower() or 'win' in filename.lower()
    
    def _create_temp_mount(self) -> str:
        """Create temporary mount point."""
        import tempfile
        return tempfile.mkdtemp()
    
    def _human_size(self, size_bytes: int) -> str:
        """Convert bytes to human-readable size."""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
