"""
ISO download module for Lifus.
Downloads ISO images from the internet.
"""

import os
import subprocess
import logging
import tempfile
from typing import Optional, Callable
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ISODownload:
    """ISO download information."""
    name: str
    url: str
    size_mb: float
    sha256: Optional[str]


# Popular Linux distributions
AVAILABLE_ISOS = [
    ISODownload(
        name="Ubuntu 24.04 LTS",
        url="https://releases.ubuntu.com/24.04/ubuntu-24.04-desktop-amd64.iso",
        size_mb=5700,
        sha256=None
    ),
    ISODownload(
        name="Fedora 40",
        url="https://download.fedoraproject.org/pub/fedora/linux/releases/40/Workstation/x86_64/iso/Fedora-Workstation-Live-x86_64-40-1.14.iso",
        size_mb=2100,
        sha256=None
    ),
    ISODownload(
        name="Debian 12",
        url="https://cdimage.debian.org/debian-cd/current/amd64/iso-dvd/debian-12.5.0-amd64-DVD-1.iso",
        size_mb=3800,
        sha256=None
    ),
    ISODownload(
        name="Arch Linux",
        url="https://archlinux.mirror.digitalpacific.com.au/iso/latest/archlinux-x86_64.iso",
        size_mb=850,
        sha256=None
    ),
    ISODownload(
        name="Linux Mint 21.3",
        url="https://mirrors.edge.kernel.org/linuxmint/stable/21.3/linuxmint-21.3-cinnamon-64bit.iso",
        size_mb=2800,
        sha256=None
    ),
    ISODownload(
        name="Kali Linux",
        url="https://cdimage.kali.org/kali-2024.1/kali-linux-2024.1-installer-amd64.iso",
        size_mb=3900,
        sha256=None
    ),
]


class ISODownloader:
    """Downloads ISO images."""

    def __init__(self):
        self._cancel_flag = False
        self._progress_callback: Optional[Callable[[float], None]] = None

    def set_progress_callback(self, callback: Callable[[float], None]):
        """Set progress callback (0.0 to 1.0)."""
        self._progress_callback = callback

    def cancel(self):
        """Cancel download."""
        self._cancel_flag = True

    def download_iso(self, iso_download: ISODownload, output_dir: str) -> Optional[str]:
        """
        Download ISO image.
        
        Args:
            iso_download: ISO to download
            output_dir: Directory to save ISO
        
        Returns:
            Path to downloaded ISO, or None if failed
        """
        self._cancel_flag = False
        
        try:
            # Create output directory
            os.makedirs(output_dir, exist_ok=True)
            
            # Extract filename from URL
            filename = iso_download.url.split('/')[-1]
            output_path = os.path.join(output_dir, filename)
            
            logger.info(f"Downloading {iso_download.name}...")
            logger.info(f"URL: {iso_download.url}")
            logger.info(f"Size: {iso_download.size_mb} MB")
            
            # Use wget with progress
            cmd = [
                "wget",
                "-c",  # Continue partial download
                "-O", output_path,
                "--show-progress",
                iso_download.url
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=7200  # 2 hours timeout
            )
            
            if result.returncode != 0:
                logger.error(f"Download failed: {result.stderr}")
                return None
            
            # Verify size
            if os.path.exists(output_path):
                actual_size = os.path.getsize(output_path)
                expected_size = iso_download.size_mb * 1024 * 1024
                
                if abs(actual_size - expected_size) > 10 * 1024 * 1024:  # 10MB tolerance
                    logger.warning(f"Size mismatch: expected {expected_size}, got {actual_size}")
                
                logger.info(f"Download complete: {output_path}")
                return output_path
            else:
                logger.error("Download file not found")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error("Download timed out")
            return None
        except Exception as e:
            logger.error(f"Download failed: {e}")
            return None
