"""
Crash recovery module for Lifus.
Saves write progress to allow resuming after interruption.
"""

import json
import logging
import os
import time
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class WriteSession:
    """Represents a write session that can be resumed."""
    session_id: str
    iso_path: str
    device_path: str
    total_bytes: int
    bytes_written: int
    block_size: int
    timestamp: str
    status: str  # "in_progress", "completed", "failed"
    
    @property
    def percentage(self) -> float:
        if self.total_bytes == 0:
            return 0.0
        return (self.bytes_written / self.total_bytes) * 100
    
    @property
    def is_complete(self) -> bool:
        return self.bytes_written >= self.total_bytes
    
    @property
    def can_resume(self) -> bool:
        return self.status == "in_progress" and not self.is_complete


class CrashRecovery:
    """Manages crash recovery for write operations."""
    
    RECOVERY_FILE = "/tmp/lifus_recovery.json"
    
    def __init__(self):
        self._session: Optional[WriteSession] = None
    
    def start_session(
        self,
        session_id: str,
        iso_path: str,
        device_path: str,
        total_bytes: int,
        block_size: int = 4 * 1024 * 1024
    ) -> WriteSession:
        """
        Start a new write session.
        
        Args:
            session_id: Unique session identifier
            iso_path: Source ISO file
            device_path: Target device
            total_bytes: Total bytes to write
            block_size: Block size for writing
        
        Returns:
            WriteSession object
        """
        self._session = WriteSession(
            session_id=session_id,
            iso_path=iso_path,
            device_path=device_path,
            total_bytes=total_bytes,
            bytes_written=0,
            block_size=block_size,
            timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
            status="in_progress"
        )
        
        self._save_session()
        logger.info(f"Started write session: {session_id}")
        
        return self._session
    
    def update_progress(self, bytes_written: int):
        """
        Update write progress.
        
        Args:
            bytes_written: Number of bytes written so far
        """
        if self._session:
            self._session.bytes_written = bytes_written
            self._save_session()
    
    def complete_session(self, success: bool):
        """
        Mark session as completed.
        
        Args:
            success: Whether write was successful
        """
        if self._session:
            self._session.status = "completed" if success else "failed"
            self._save_session()
            logger.info(f"Session completed: {self._session.session_id} (success={success})")
    
    def cancel_session(self):
        """Cancel current session and remove recovery file."""
        if self._session:
            self._session.status = "cancelled"
            self._save_session()
            self.clear_recovery()
            logger.info(f"Session cancelled: {self._session.session_id}")
    
    def get_current_session(self) -> Optional[WriteSession]:
        """Get current session from recovery file."""
        if not os.path.exists(self.RECOVERY_FILE):
            return None
        
        try:
            with open(self.RECOVERY_FILE, 'r') as f:
                data = json.load(f)
            
            self._session = WriteSession(**data)
            return self._session
            
        except Exception as e:
            logger.error(f"Failed to load recovery session: {e}")
            return None
    
    def can_resume(self) -> bool:
        """Check if there's a resumable session."""
        session = self.get_current_session()
        return session is not None and session.can_resume
    
    def clear_recovery(self):
        """Clear recovery file."""
        if os.path.exists(self.RECOVERY_FILE):
            os.remove(self.RECOVERY_FILE)
            logger.info("Recovery file cleared")
    
    def _save_session(self):
        """Save current session to recovery file."""
        if not self._session:
            return
        
        try:
            data = {
                'session_id': self._session.session_id,
                'iso_path': self._session.iso_path,
                'device_path': self._session.device_path,
                'total_bytes': self._session.total_bytes,
                'bytes_written': self._session.bytes_written,
                'block_size': self._session.block_size,
                'timestamp': self._session.timestamp,
                'status': self._session.status
            }
            
            with open(self.RECOVERY_FILE, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save recovery session: {e}")
    
    def get_resume_info(self) -> Optional[dict]:
        """
        Get information for resuming write.
        
        Returns:
            Dict with resume information or None
        """
        session = self.get_current_session()
        if not session or not session.can_resume:
            return None
        
        return {
            'session_id': session.session_id,
            'iso_path': session.iso_path,
            'device_path': session.device_path,
            'bytes_written': session.bytes_written,
            'total_bytes': session.total_bytes,
            'percentage': session.percentage,
            'can_resume': True
        }
