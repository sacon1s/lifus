"""
Configuration manager for Lifus.
Saves and loads user preferences.
"""

import json
import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages application configuration."""

    def __init__(self, config_file: str = None):
        if config_file is None:
            config_dir = Path.home() / ".config" / "lifus"
            config_dir.mkdir(exist_ok=True)
            config_file = str(config_dir / "config.json")
        
        self.config_file = config_file
        self.config = self.load()

    def load(self) -> dict:
        """Load configuration from file."""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load config: {e}")
        
        # Default configuration
        return {
            'theme': 'dark',
            'language': 'en',
            'last_iso_dir': str(Path.home() / "Downloads"),
            'default_filesystem': 'FAT32',
            'default_partition_scheme': 'MBR'
        }

    def save(self):
        """Save configuration to file."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save config: {e}")

    def get(self, key: str, default=None):
        """Get configuration value."""
        return self.config.get(key, default)

    def set(self, key: str, value):
        """Set configuration value."""
        self.config[key] = value
        self.save()

    def get_theme(self) -> str:
        """Get saved theme."""
        return self.get('theme', 'dark')

    def set_theme(self, theme: str):
        """Save theme."""
        self.set('theme', theme)

    def get_language(self) -> str:
        """Get saved language."""
        return self.get('language', 'en')

    def set_language(self, language: str):
        """Save language."""
        self.set('language', language)
