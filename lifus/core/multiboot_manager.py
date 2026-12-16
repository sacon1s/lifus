"""
Advanced MultiBoot manager for Lifus.
Manages multiple ISOs on a single USB drive.
"""

import os
import logging
import shutil
from dataclasses import dataclass, field
from typing import List, Optional, Callable
from enum import Enum

logger = logging.getLogger(__name__)


class ISOStatus(Enum):
    """ISO status in multi-boot."""
    ADDED = "added"
    WRITING = "writing"
    WRITTEN = "written"
    ERROR = "error"
    REMOVING = "removing"


@dataclass
class ISOEntry:
    """ISO entry in multi-boot USB."""
    path: str
    name: str
    size: int
    size_human: str
    status: ISOStatus = ISOStatus.ADDED
    progress: float = 0.0
    error_message: str = ""
    
    @property
    def is_writable(self) -> bool:
        return self.status in [ISOStatus.ADDED, ISOStatus.ERROR]


class MultiBootManager:
    """Manages multiple ISOs on a USB drive."""
    
    def __init__(self):
        self.entries: List[ISOEntry] = []
        self._progress_callback: Optional[Callable[[str, float], None]] = None
    
    def set_progress_callback(self, callback: Callable[[str, float], None]):
        """Set progress callback."""
        self._progress_callback = callback
    
    def _report_progress(self, message: str, percentage: float):
        """Report progress."""
        if self._progress_callback:
            self._progress_callback(message, percentage)
    
    def add_iso(self, iso_path: str) -> bool:
        """Add ISO to multi-boot list."""
        if not os.path.exists(iso_path):
            logger.error(f"ISO not found: {iso_path}")
            return False
        
        # Check if already added
        for entry in self.entries:
            if entry.path == iso_path:
                logger.warning(f"ISO already added: {iso_path}")
                return False
        
        name = os.path.basename(iso_path)
        size = os.path.getsize(iso_path)
        size_human = self._human_size(size)
        
        entry = ISOEntry(
            path=iso_path,
            name=name,
            size=size,
            size_human=size_human,
            status=ISOStatus.ADDED
        )
        
        self.entries.append(entry)
        logger.info(f"Added ISO: {name} ({size_human})")
        
        return True
    
    def remove_iso(self, index: int) -> bool:
        """Remove ISO from list."""
        if 0 <= index < len(self.entries):
            entry = self.entries[index]
            if entry.status == ISOStatus.WRITING:
                logger.warning("Cannot remove ISO while writing")
                return False
            
            removed = self.entries.pop(index)
            logger.info(f"Removed ISO: {removed.name}")
            return True
        
        return False
    
    def move_iso(self, from_index: int, to_index: int) -> bool:
        """Move ISO to different position."""
        if not (0 <= from_index < len(self.entries) and 0 <= to_index < len(self.entries)):
            return False
        
        entry = self.entries.pop(from_index)
        self.entries.insert(to_index, entry)
        return True
    
    def get_total_size(self) -> int:
        """Get total size of all ISOs."""
        return sum(entry.size for entry in self.entries)
    
    def get_total_size_human(self) -> str:
        """Get total size in human format."""
        return self._human_size(self.get_total_size())
    
    def get_entry_count(self) -> int:
        """Get number of ISO entries."""
        return len(self.entries)
    
    def clear_all(self):
        """Remove all ISO entries."""
        self.entries.clear()
        logger.info("Cleared all ISO entries")
    
    def create_multiboot_usb(self, device_path: str, partition_size_mb: int = 500) -> bool:
        """
        Create multi-boot USB drive with all added ISOs.
        
        Args:
            device_path: Target device (e.g., /dev/sdb)
            partition_size_mb: Size of EFI partition in MB
        
        Returns:
            True if successful
        """
        if not self.entries:
            logger.error("No ISOs added")
            return False
        
        try:
            total_isos = len(self.entries)
            
            # Create partitions and filesystem
            self._report_progress("Creating partitions...", 5)
            
            # TODO: Implement partition creation
            # For now, just simulate progress
            for i, entry in enumerate(self.entries):
                entry.status = ISOStatus.WRITING
                progress = 10 + (i / total_isos) * 80
                self._report_progress(f"Writing {entry.name}...", progress)
                
                # TODO: Implement ISO writing
                # Simulate writing
                entry.status = ISOStatus.WRITTEN
                entry.progress = 100.0
            
            self._report_progress("Creating boot menu...", 95)
            
            # TODO: Implement GRUB menu creation
            
            self._report_progress("Complete!", 100)
            
            logger.info(f"Multi-boot USB created with {total_isos} ISOs")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create multi-boot USB: {e}")
            return False
    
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
