"""
ISO compression module for Lifus.
Creates compressed ISO images.
"""

import os
import subprocess
import logging
import tempfile
import shutil

logger = logging.getLogger(__name__)


def compress_iso(iso_path: str, output_path: str, compression: str = "gzip") -> bool:
    """
    Compress an ISO image.
    
    Args:
        iso_path: Path to ISO file
        output_path: Path for compressed output
        compression: Compression method (gzip, bzip2, xz)
    
    Returns:
        True if successful
    """
    try:
        if not os.path.exists(iso_path):
            logger.error(f"ISO file not found: {iso_path}")
            return False
        
        # Select compression command
        if compression == "gzip":
            cmd = ["gzip", "-k", "-f", "-c", iso_path]
            ext = ".gz"
        elif compression == "bzip2":
            cmd = ["bzip2", "-k", "-f", "-c", iso_path]
            ext = ".bz2"
        elif compression == "xz":
            cmd = ["xz", "-k", "-f", "-c", iso_path]
            ext = ".xz"
        else:
            logger.error(f"Unknown compression: {compression}")
            return False
        
        # Add extension to output if not present
        if not output_path.endswith(ext):
            output_path += ext
        
        logger.info(f"Compressing {iso_path} with {compression}...")
        
        # Compress
        with open(output_path, 'wb') as out_file:
            result = subprocess.run(
                cmd,
                stdout=out_file,
                stderr=subprocess.PIPE,
                timeout=3600  # 1 hour timeout
            )
        
        if result.returncode != 0:
            logger.error(f"Compression failed")
            return False
        
        # Show results
        original_size = os.path.getsize(iso_path)
        compressed_size = os.path.getsize(output_path)
        ratio = (1 - compressed_size / original_size) * 100
        
        logger.info(f"Compression complete:")
        logger.info(f"  Original: {original_size / (1024*1024):.1f} MB")
        logger.info(f"  Compressed: {compressed_size / (1024*1024):.1f} MB")
        logger.info(f"  Ratio: {ratio:.1f}%")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to compress ISO: {e}")
        return False


def create_iso_from_directory(directory: str, output_path: str, volume_label: str = "LIFUS") -> bool:
    """
    Create ISO from directory.
    
    Args:
        directory: Source directory
        output_path: Output ISO path
        volume_label: Volume label
    
    Returns:
        True if successful
    """
    try:
        if not os.path.exists(directory):
            logger.error(f"Directory not found: {directory}")
            return False
        
        # Check if mkisofs or genisoimage is available
        mkisofs = None
        for cmd in ["mkisofs", "genisoimage"]:
            result = subprocess.run(["which", cmd], capture_output=True)
            if result.returncode == 0:
                mkisofs = cmd
                break
        
        if mkisofs is None:
            logger.error("mkisofs/genisoimage not found. Install cdrtools package.")
            return False
        
        logger.info(f"Creating ISO from {directory}...")
        
        result = subprocess.run(
            [mkisofs, "-o", output_path, "-V", volume_label, 
             "-R", "-J", directory],
            capture_output=True,
            text=True,
            timeout=3600
        )
        
        if result.returncode != 0:
            logger.error(f"ISO creation failed: {result.stderr}")
            return False
        
        size = os.path.getsize(output_path)
        logger.info(f"ISO created: {output_path} ({size / (1024*1024):.1f} MB)")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to create ISO: {e}")
        return False
