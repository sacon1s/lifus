"""
Profile manager for Lifus.
Export and import user profiles/settings.
"""

import json
import os
import logging
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)


@dataclass
class Profile:
    """User profile/settings."""
    name: str
    created_at: str
    partition_scheme: str
    filesystem: str
    cluster_size: int
    theme: str
    language: str
    auto_refresh: bool
    notifications_enabled: bool
    sounds_enabled: bool


class ProfileManager:
    """Manages user profiles."""
    
    def __init__(self, profiles_dir: str = None):
        if profiles_dir is None:
            profiles_dir = os.path.expanduser("~/.config/lifus/profiles")
        
        self.profiles_dir = profiles_dir
        os.makedirs(profiles_dir, exist_ok=True)
    
    def save_profile(self, profile: Profile) -> str:
        """Save profile to file. Returns file path."""
        filename = f"{profile.name.replace(' ', '_').lower()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = os.path.join(self.profiles_dir, filename)
        
        try:
            with open(filepath, 'w') as f:
                json.dump(asdict(profile), f, indent=2)
            logger.info(f"Profile saved: {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save profile: {e}")
            return ""
    
    def load_profile(self, filepath: str) -> Optional[Profile]:
        """Load profile from file."""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            return Profile(**data)
        except Exception as e:
            logger.error(f"Failed to load profile: {e}")
            return None
    
    def list_profiles(self) -> list:
        """List all saved profiles."""
        profiles = []
        
        if os.path.exists(self.profiles_dir):
            for filename in os.listdir(self.profiles_dir):
                if filename.endswith('.json'):
                    filepath = os.path.join(self.profiles_dir, filename)
                    profile = self.load_profile(filepath)
                    if profile:
                        profiles.append(profile)
        
        return profiles
    
    def delete_profile(self, filepath: str) -> bool:
        """Delete profile file."""
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                logger.info(f"Profile deleted: {filepath}")
                return True
        except Exception as e:
            logger.error(f"Failed to delete profile: {e}")
        return False
    
    def export_profiles(self, destination: str) -> bool:
        """Export all profiles to a single JSON file."""
        try:
            profiles = self.list_profiles()
            data = [asdict(p) for p in profiles]
            
            with open(destination, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Profiles exported: {destination}")
            return True
        except Exception as e:
            logger.error(f"Failed to export profiles: {e}")
            return False
    
    def import_profiles(self, source: str) -> int:
        """Import profiles from JSON file. Returns count of imported profiles."""
        try:
            with open(source, 'r') as f:
                data = json.load(f)
            
            count = 0
            for profile_data in data:
                profile = Profile(**profile_data)
                self.save_profile(profile)
                count += 1
            
            logger.info(f"Imported {count} profiles from: {source}")
            return count
        except Exception as e:
            logger.error(f"Failed to import profiles: {e}")
            return 0
