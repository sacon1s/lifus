"""
Auto-update system for Lifus.
Checks for new versions and provides update functionality.
"""

import json
import logging
import os
import subprocess
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Callable

logger = logging.getLogger(__name__)


@dataclass
class VersionInfo:
    """Information about a release version."""
    version: str
    release_date: str
    download_url: str
    changelog: str
    is_latest: bool


class UpdateChecker:
    """Checks for application updates."""
    
    GITHUB_API_URL = "https://api.github.com/repos/sacon1s/lifus/releases/latest"
    CURRENT_VERSION = "0.2.0"
    
    def __init__(self):
        self._progress_callback: Optional[Callable[[str], None]] = None
    
    def set_progress_callback(self, callback: Callable[[str], None]):
        """Set callback for progress updates."""
        self._progress_callback = callback
    
    def _report_progress(self, message: str):
        """Report progress to callback."""
        if self._progress_callback:
            self._progress_callback(message)
    
    def check_for_updates(self) -> Optional[VersionInfo]:
        """
        Check for updates on GitHub.
        Returns VersionInfo if update available, None otherwise.
        """
        try:
            self._report_progress("Checking for updates...")
            
            # Use curl to fetch latest release info
            result = subprocess.run(
                ["curl", "-s", self.GITHUB_API_URL],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                logger.error("Failed to check for updates")
                return None
            
            data = json.loads(result.stdout)
            
            # Parse release info
            version = data.get("tag_name", "v0.0.0").lstrip("v")
            release_date = data.get("published_at", "")
            changelog = data.get("body", "No changelog available")
            
            # Get download URL (first asset)
            assets = data.get("assets", [])
            download_url = assets[0]["browser_download_url"] if assets else ""
            
            # Check if update available
            is_latest = self._is_newer_version(version, self.CURRENT_VERSION)
            
            if is_latest:
                self._report_progress(f"Update available: v{version}")
            
            return VersionInfo(
                version=version,
                release_date=release_date,
                download_url=download_url,
                changelog=changelog,
                is_latest=is_latest
            )
            
        except Exception as e:
            logger.error(f"Update check failed: {e}")
            return None
    
    def _is_newer_version(self, new_version: str, current_version: str) -> bool:
        """Check if new version is newer than current."""
        try:
            new_parts = [int(x) for x in new_version.split(".")]
            current_parts = [int(x) for x in current_version.split(".")]
            
            for new, current in zip(new_parts, current_parts):
                if new > current:
                    return True
                elif new < current:
                    return False
            
            return False
        except Exception:
            return False
    
    def download_update(self, url: str, destination: str) -> bool:
        """
        Download update package.
        Returns True if successful.
        """
        try:
            self._report_progress("Downloading update...")
            
            result = subprocess.run(
                ["curl", "-L", "-o", destination, url],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                self._report_progress("Download complete")
                return True
            else:
                logger.error("Download failed")
                return False
                
        except Exception as e:
            logger.error(f"Download failed: {e}")
            return False
    
    def get_update_history(self) -> list:
        """Get update check history."""
        history_file = os.path.expanduser("~/.config/lifus/update_history.json")
        
        if os.path.exists(history_file):
            try:
                with open(history_file, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        
        return []
    
    def save_update_check(self, version_checked: str, update_available: bool):
        """Save update check to history."""
        history_file = os.path.expanduser("~/.config/lifus/update_history.json")
        
        history = self.get_update_history()
        
        history.append({
            "timestamp": datetime.now().isoformat(),
            "version_checked": version_checked,
            "update_available": update_available
        })
        
        # Keep only last 50 entries
        history = history[-50:]
        
        try:
            os.makedirs(os.path.dirname(history_file), exist_ok=True)
            with open(history_file, "w") as f:
                json.dump(history, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save update history: {e}")
