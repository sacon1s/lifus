"""
Modern progress widget for Lifus.
Shows write progress with speed, ETA, and status.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont


class ProgressWidget(QWidget):
    """Modern progress widget with detailed information."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        """Initialize progress UI."""
        layout = QVBoxLayout()
        layout.setSpacing(6)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #555;
                border-radius: 4px;
                text-align: center;
                background-color: #1a1a1a;
                color: white;
                font-size: 11px;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #4a9ade, stop: 1 #2a5a8a);
                border-radius: 2px;
            }
        """)
        layout.addWidget(self.progress_bar)
        
        # Status row
        status_layout = QHBoxLayout()
        
        self.status_label = QLabel("Ready")
        self.status_label.setFont(QFont("Segoe UI", 10))
        status_layout.addWidget(self.status_label)
        
        status_layout.addStretch()
        
        self.speed_label = QLabel("")
        self.speed_label.setStyleSheet("color: #888; font-size: 9px;")
        status_layout.addWidget(self.speed_label)
        
        self.eta_label = QLabel("")
        self.eta_label.setStyleSheet("color: #888; font-size: 9px;")
        status_layout.addWidget(self.eta_label)
        
        layout.addLayout(status_layout)
        
        self.setLayout(layout)
    
    def update_progress(self, percentage: float, speed_mb: float = 0, 
                       eta_seconds: float = 0, message: str = ""):
        """Update progress display."""
        self.progress_bar.setValue(int(percentage))
        
        if message:
            self.status_label.setText(message)
        
        if speed_mb > 0:
            self.speed_label.setText(f"⚡ {speed_mb:.1f} MB/s")
        else:
            self.speed_label.setText("")
        
        if eta_seconds > 0:
            minutes = int(eta_seconds // 60)
            seconds = int(eta_seconds % 60)
            self.eta_label.setText(f"⏱️ {minutes}:{seconds:02d}")
        else:
            self.eta_label.setText("")
    
    def set_status(self, status: str, color: str = "white"):
        """Set status message with color."""
        self.status_label.setText(status)
        self.status_label.setStyleSheet(f"color: {color}; font-size: 10px;")
    
    def reset(self):
        """Reset progress to initial state."""
        self.progress_bar.setValue(0)
        self.status_label.setText("Ready")
        self.status_label.setStyleSheet("color: white; font-size: 10px;")
        self.speed_label.setText("")
        self.eta_label.setText("")
