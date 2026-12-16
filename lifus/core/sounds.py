"""
Sound notifications for Lifus.
Plays sounds for various events.
"""

import os
import subprocess
import logging
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class SoundEvent(Enum):
    """Sound event types."""
    WRITE_COMPLETE = "write_complete"
    WRITE_FAILED = "write_failed"
    BUTTON_CLICK = "button_click"
    ERROR = "error"
    NOTIFICATION = "notification"


class SoundManager:
    """Manages sound notifications."""
    
    # Default sound paths (Linux system sounds)
    SOUND_PATHS = {
        SoundEvent.WRITE_COMPLETE: "/usr/share/sounds/freedesktop/stereo/complete.oga",
        SoundEvent.WRITE_FAILED: "/usr/share/sounds/freedesktop/stereo/dialog-error.oga",
        SoundEvent.BUTTON_CLICK: "/usr/share/sounds/freedesktop/stereo/button-pressed.oga",
        SoundEvent.ERROR: "/usr/share/sounds/freedesktop/stereo/dialog-error.oga",
        SoundEvent.NOTIFICATION: "/usr/share/sounds/freedesktop/stereo/message-new-instant.oga",
    }
    
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._volume = 1.0
    
    def set_enabled(self, enabled: bool):
        """Enable or disable sounds."""
        self.enabled = enabled
    
    def set_volume(self, volume: float):
        """Set volume (0.0 to 1.0)."""
        self._volume = max(0.0, min(1.0, volume))
    
    def play(self, event: SoundEvent):
        """Play sound for event."""
        if not self.enabled:
            return
        
        sound_path = self.SOUND_PATHS.get(event)
        
        if not sound_path or not os.path.exists(sound_path):
            logger.debug(f"Sound file not found: {sound_path}")
            return
        
        try:
            # Use paplay (PulseAudio) or aplay (ALSA)
            if subprocess.run(["which", "paplay"], capture_output=True).returncode == 0:
                subprocess.run(
                    ["paplay", "--volume", str(int(self._volume * 65536)), sound_path],
                    capture_output=True,
                    timeout=5
                )
            elif subprocess.run(["which", "aplay"], capture_output=True).returncode == 0:
                subprocess.run(
                    ["aplay", sound_path],
                    capture_output=True,
                    timeout=5
                )
            else:
                logger.debug("No audio player found")
        except Exception as e:
            logger.error(f"Failed to play sound: {e}")
    
    def play_write_complete(self):
        """Play write complete sound."""
        self.play(SoundEvent.WRITE_COMPLETE)
    
    def play_write_failed(self):
        """Play write failed sound."""
        self.play(SoundEvent.WRITE_FAILED)
    
    def play_button_click(self):
        """Play button click sound."""
        self.play(SoundEvent.BUTTON_CLICK)
    
    def play_error(self):
        """Play error sound."""
        self.play(SoundEvent.ERROR)
    
    def play_notification(self):
        """Play notification sound."""
        self.play(SoundEvent.NOTIFICATION)
