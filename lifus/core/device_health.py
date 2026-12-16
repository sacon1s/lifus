"""
Device health checker for Lifus.
Provides SMART data and speed tests for USB devices.
"""

import subprocess
import logging
import time
import tempfile
import os
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class SMARTData:
    """SMART health data for a device."""
    healthy: bool
    temperature: Optional[str]
    power_on_hours: Optional[str]
    power_cycle_count: Optional[str]
    reallocated_sectors: Optional[str]
    raw_read_error_rate: Optional[str]
    overall_health: str
    model: str
    serial: str


@dataclass
class SpeedTestResult:
    """Speed test result for a device."""
    write_speed_mb: float
    read_speed_mb: float
    write_time_sec: float
    read_time_sec: float
    test_size_mb: float


def get_smart_data(device_path: str) -> Optional[SMARTData]:
    """
    Get SMART data for a device using smartctl.
    Returns None if smartctl is not available or device doesn't support SMART.
    """
    try:
        # Check if smartctl is available
        result = subprocess.run(
            ["smartctl", "-H", device_path],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode != 0:
            logger.warning(f"SMART not available for {device_path}")
            return None

        output = result.stdout

        # Parse health status
        healthy = "PASSED" in output.upper()
        overall_health = "PASSED" if healthy else "UNKNOWN"

        # Get more detailed info
        result = subprocess.run(
            ["smartctl", "-A", device_path],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode != 0:
            return SMARTData(
                healthy=healthy,
                temperature=None,
                power_on_hours=None,
                power_cycle_count=None,
                reallocated_sectors=None,
                raw_read_error_rate=None,
                overall_health=overall_health,
                model="Unknown",
                serial="Unknown"
            )

        detailed_output = result.stdout
        
        # Parse attributes
        temperature = None
        power_on_hours = None
        power_cycle_count = None
        reallocated_sectors = None
        raw_read_error_rate = None
        
        for line in detailed_output.split('\n'):
            if 'Temperature_Celsius' in line or '194' in line:
                parts = line.split()
                if len(parts) >= 10:
                    temperature = parts[9]
            elif 'Power_On_Hours' in line or '9' in line:
                parts = line.split()
                if len(parts) >= 10:
                    power_on_hours = parts[9]
            elif 'Power_Cycle_Count' in line or '12' in line:
                parts = line.split()
                if len(parts) >= 10:
                    power_cycle_count = parts[9]
            elif 'Reallocated_Sector_Ct' in line or '5' in line:
                parts = line.split()
                if len(parts) >= 10:
                    reallocated_sectors = parts[9]
            elif 'Raw_Read_Error_Rate' in line or '1' in line:
                parts = line.split()
                if len(parts) >= 10:
                    raw_read_error_rate = parts[9]

        # Get model and serial
        result = subprocess.run(
            ["smartctl", "-i", device_path],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        model = "Unknown"
        serial = "Unknown"
        
        if result.returncode == 0:
            for line in result.stdout.split('\n'):
                if 'Model Number' in line or 'Device Model' in line:
                    model = line.split(':', 1)[1].strip()
                elif 'Serial Number' in line:
                    serial = line.split(':', 1)[1].strip()

        return SMARTData(
            healthy=healthy,
            temperature=temperature,
            power_on_hours=power_on_hours,
            power_cycle_count=power_cycle_count,
            reallocated_sectors=reallocated_sectors,
            raw_read_error_rate=raw_read_error_rate,
            overall_health=overall_health,
            model=model,
            serial=serial
        )

    except FileNotFoundError:
        logger.warning("smartctl not found. Install smartmontools package.")
        return None
    except Exception as e:
        logger.error(f"Failed to get SMART data: {e}")
        return None


def run_speed_test(device_path: str, test_size_mb: float = 100.0) -> Optional[SpeedTestResult]:
    """
    Run speed test on device.
    Creates a temporary file, writes it, reads it back, and measures speeds.
    """
    try:
        # Create temporary mount point
        temp_mount = tempfile.mkdtemp()
        
        # Mount device (use first partition)
        partition = f"{device_path}1"
        result = subprocess.run(
            ["mount", partition, temp_mount],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            logger.error(f"Failed to mount {partition}")
            return None
        
        test_file = os.path.join(temp_mount, "lifus_speed_test.tmp")
        test_size_bytes = int(test_size_mb * 1024 * 1024)
        
        # Write test
        start_time = time.time()
        with open(test_file, 'wb') as f:
            # Write in 1MB chunks
            chunk_size = 1024 * 1024
            chunks = test_size_bytes // chunk_size
            for _ in range(chunks):
                f.write(os.urandom(chunk_size))
            f.flush()
            os.fsync(f.fileno())
        write_time = time.time() - start_time
        
        write_speed_mb = test_size_mb / write_time if write_time > 0 else 0
        
        # Read test
        start_time = time.time()
        with open(test_file, 'rb') as f:
            while f.read(chunk_size):
                pass
        read_time = time.time() - start_time
        
        read_speed_mb = test_size_mb / read_time if read_time > 0 else 0
        
        # Cleanup
        os.remove(test_file)
        subprocess.run(["umount", temp_mount], capture_output=True)
        os.rmdir(temp_mount)
        
        return SpeedTestResult(
            write_speed_mb=round(write_speed_mb, 2),
            read_speed_mb=round(read_speed_mb, 2),
            write_time_sec=round(write_time, 2),
            read_time_sec=round(read_time, 2),
            test_size_mb=test_size_mb
        )
        
    except Exception as e:
        logger.error(f"Speed test failed: {e}")
        # Cleanup
        try:
            subprocess.run(["umount", temp_mount], capture_output=True)
            os.rmdir(temp_mount)
        except:
            pass
        return None


def secure_erase(device_path: str, method: str = "quick") -> bool:
    """
    Securely erase a device.
    
    Methods:
    - quick: Write zeros once (recommended for USB flash)
    - trim: Use blkdiscard/TRIM for SSD (if supported)
    
    Note: Multiple passes (3, 7) are NOT recommended for flash memory
    as they cause unnecessary wear without improving security.
    """
    try:
        # Get device info to determine best method
        result = subprocess.run(
            ["lsblk", "-d", "-o", "ROTA", "-n", device_path],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        is_rotational = False
        if result.returncode == 0:
            try:
                rota = int(result.stdout.strip())
                is_rotational = (rota == 1)  # 1 = HDD, 0 = SSD/USB
            except ValueError:
                pass
        
        logger.info(f"Starting erase on {device_path} (rotational={is_rotational})")
        
        if method == "trim" and not is_rotational:
            # For SSD/USB: use blkdiscard if available
            logger.info("Using TRIM/discard for flash device")
            result = subprocess.run(
                ["blkdiscard", device_path],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                logger.info("TRIM/discard completed")
                return True
            else:
                logger.warning(f"blkdiscard failed: {result.stderr}, falling back to zero fill")
                # Fall through to quick method
        
        # For all devices: single pass zero fill
        logger.info("Single pass zero fill (recommended for flash)")
        
        result = subprocess.run(
            ["dd", f"if=/dev/zero", f"of={device_path}", "bs=4M", "status=progress"],
            capture_output=True,
            text=True,
            timeout=3600
        )
        
        if result.returncode == 0:
            logger.info("Erase completed")
            return True
        else:
            logger.error(f"Erase failed: {result.stderr}")
            return False
        
    except Exception as e:
        logger.error(f"Secure erase failed: {e}")
        return False
