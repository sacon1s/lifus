"""
Command-line interface for Lifus.
Provides automated USB writing from terminal.
"""

import argparse
import os
import sys
import logging
from typing import List

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lifus.core.device_manager import list_removable_devices, USBDevice
from lifus.core.iso_analyzer import analyze_iso, ISOInfo
from lifus.core.advanced_writer import AdvancedISOWriter, WriteProgress, WriteStatus


def list_devices():
    """List available USB devices."""
    devices = list_removable_devices()
    
    if not devices:
        print("No removable USB devices found.")
        return
    
    print("Available USB devices:")
    print("-" * 60)
    for i, device in enumerate(devices):
        print(f"[{i}] {device.path}")
        print(f"    Model: {device.vendor} {device.model}")
        print(f"    Size: {device.size_human}")
        print(f"    Partitions: {', '.join(device.partitions) if device.partitions else 'None'}")
        print()


def analyze_iso_command(iso_path: str):
    """Analyze ISO file."""
    if not os.path.exists(iso_path):
        print(f"Error: ISO file not found: {iso_path}")
        return
    
    print(f"Analyzing: {iso_path}")
    print("-" * 60)
    
    try:
        info = analyze_iso(iso_path)
        
        print(f"Volume Label: {info.volume_label}")
        print(f"Size: {info.size_human}")
        print(f"Boot Mode: {info.boot_mode.value}")
        print(f"Has EFI: {info.has_efi}")
        print(f"Has BIOS: {info.has_bios}")
        print(f"Is Hybrid: {info.is_hybrid}")
        print(f"\nRecommended Settings:")
        print(f"  Partition Scheme: {info.recommended_partition}")
        print(f"  File System: {info.recommended_filesystem}")
        
    except Exception as e:
        print(f"Error analyzing ISO: {e}")


def write_iso_command(iso_path: str, device_path: str, filesystem: str = "FAT32"):
    """Write ISO to device."""
    if not os.path.exists(iso_path):
        print(f"Error: ISO file not found: {iso_path}")
        return
    
    # Find device
    devices = list_removable_devices()
    device = None
    
    for d in devices:
        if d.path == device_path:
            device = d
            break
    
    if not device:
        print(f"Error: Device not found: {device_path}")
        print("Available devices:")
        list_devices()
        return
    
    # Analyze ISO
    print(f"Analyzing ISO...")
    try:
        iso_info = analyze_iso(iso_path)
        print(f"  Boot Mode: {iso_info.boot_mode.value}")
        print(f"  Recommended: {iso_info.recommended_partition} + {iso_info.recommended_filesystem}")
    except Exception as e:
        print(f"Warning: Could not analyze ISO: {e}")
        iso_info = None
    
    # Confirm
    print(f"\nWARNING: All data on {device.path} will be erased!")
    print(f"ISO: {iso_path}")
    print(f"Device: {device.vendor} {device.model} ({device.size_human})")
    print(f"Filesystem: {filesystem}")
    print()
    
    confirm = input("Continue? (yes/no): ").strip().lower()
    if confirm != 'yes':
        print("Aborted.")
        return
    
    # Write
    print("\nWriting ISO to device...")
    writer = AdvancedISOWriter()
    
    def progress_callback(progress: WriteProgress):
        percentage = int(progress.percentage)
        speed_mb = progress.speed / (1024 * 1024)
        
        if progress.status == WriteStatus.WRITING:
            print(f"\r  Progress: {percentage}% | Speed: {speed_mb:.1f} MB/s | {progress.message}", end='', flush=True)
        elif progress.status == WriteStatus.COMPLETED:
            print(f"\r  Progress: 100% - Complete!")
        elif progress.status == WriteStatus.FAILED:
            print(f"\n  Failed: {progress.message}")
    
    writer.set_progress_callback(progress_callback)
    
    if iso_info:
        success = writer.write_iso(iso_path, device_path, iso_info)
    else:
        # Fallback to simple write
        success = writer._write_with_dd(iso_path, device_path)
    
    if success:
        print("\n✓ Write completed successfully!")
    else:
        print("\n✗ Write failed!")
        sys.exit(1)


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser."""
    parser = argparse.ArgumentParser(
        prog='lifus-cli',
        description='Lifus - Linux Bootable USB Creator (CLI)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s list                           List USB devices
  %(prog)s analyze ubuntu.iso             Analyze ISO file
  %(prog)s write ubuntu.iso /dev/sdb      Write ISO to device
  %(prog)s write ubuntu.iso /dev/sdb -f NTFS  Write with NTFS filesystem
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # List command
    subparsers.add_parser('list', help='List available USB devices')
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze ISO file')
    analyze_parser.add_argument('iso', help='Path to ISO file')
    
    # Write command
    write_parser = subparsers.add_parser('write', help='Write ISO to USB device')
    write_parser.add_argument('iso', help='Path to ISO file')
    write_parser.add_argument('device', help='Device path (e.g., /dev/sdb)')
    write_parser.add_argument('-f', '--filesystem', default='FAT32', 
                             help='Filesystem (FAT32, NTFS, exFAT, ext4)')
    
    return parser


def main():
    """Main CLI entry point."""
    parser = create_parser()
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    if args.command == 'list':
        list_devices()
    
    elif args.command == 'analyze':
        analyze_iso_command(args.iso)
    
    elif args.command == 'write':
        write_iso_command(args.iso, args.device, args.filesystem)
    
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
