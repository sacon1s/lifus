"""
Statistics module for Lifus.
Tracks usage statistics and saves to JSON file.
"""

import json
import os
import logging
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Optional

logger = logging.getLogger(__name__)


@dataclass
class WriteRecord:
    """Record of a write operation."""
    timestamp: str
    iso_path: str
    iso_name: str
    device_path: str
    device_model: str
    device_size_mb: float
    partition_scheme: str
    file_system: str
    boot_mode: str
    success: bool
    duration_seconds: float
    error_message: str = ""


@dataclass
class Statistics:
    """Application statistics."""
    total_writes: int
    successful_writes: int
    failed_writes: int
    total_bytes_written: int
    most_used_iso: str
    most_used_device: str
    average_duration: float
    records: List[WriteRecord]


class StatsManager:
    """Manages application statistics."""

    def __init__(self, stats_file: str = "lifus_stats.json"):
        self.stats_file = stats_file
        self.records: List[WriteRecord] = []
        self.load()

    def load(self):
        """Load statistics from file."""
        if os.path.exists(self.stats_file):
            try:
                with open(self.stats_file, 'r') as f:
                    data = json.load(f)
                    self.records = [WriteRecord(**r) for r in data.get('records', [])]
                logger.info(f"Loaded {len(self.records)} write records")
            except Exception as e:
                logger.error(f"Failed to load stats: {e}")

    def save(self):
        """Save statistics to file."""
        try:
            data = {
                'records': [asdict(r) for r in self.records]
            }
            with open(self.stats_file, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info(f"Saved {len(self.records)} write records")
        except Exception as e:
            logger.error(f"Failed to save stats: {e}")

    def add_record(self, record: WriteRecord):
        """Add a write record."""
        self.records.append(record)
        self.save()

    def get_statistics(self) -> Statistics:
        """Calculate and return statistics."""
        if not self.records:
            return Statistics(
                total_writes=0,
                successful_writes=0,
                failed_writes=0,
                total_bytes_written=0,
                most_used_iso="N/A",
                most_used_device="N/A",
                average_duration=0.0,
                records=[]
            )

        total = len(self.records)
        successful = sum(1 for r in self.records if r.success)
        failed = total - successful
        
        # Calculate average duration
        durations = [r.duration_seconds for r in self.records]
        avg_duration = sum(durations) / len(durations) if durations else 0.0

        # Most used ISO
        iso_counts = {}
        for r in self.records:
            iso_counts[r.iso_name] = iso_counts.get(r.iso_name, 0) + 1
        most_used_iso = max(iso_counts, key=iso_counts.get) if iso_counts else "N/A"

        # Most used device
        device_counts = {}
        for r in self.records:
            device_counts[r.device_model] = device_counts.get(r.device_model, 0) + 1
        most_used_device = max(device_counts, key=device_counts.get) if device_counts else "N/A"

        return Statistics(
            total_writes=total,
            successful_writes=successful,
            failed_writes=failed,
            total_bytes_written=0,  # Would need to track file sizes
            most_used_iso=most_used_iso,
            most_used_device=most_used_device,
            average_duration=round(avg_duration, 2),
            records=self.records
        )
