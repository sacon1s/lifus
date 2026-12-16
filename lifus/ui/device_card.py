"""
Modern device card widget for Lifus.
Displays USB device information in a card layout.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont


class DeviceCard(QFrame):
    """Card widget for displaying USB device information."""
    
    selected = Signal(str)  # Emits device path
    
    def __init__(self, device_path: str, model: str, vendor: str, 
                 size_human: str, is_selected: bool = False, parent=None):
        super().__init__(parent)
        self.device_path = device_path
        self.is_selected = is_selected
        
        self.init_ui(model, vendor, size_human)
        self.update_style()
    
    def init_ui(self, model: str, vendor: str, size_human: str):
        """Initialize card UI."""
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setLineWidth(2)
        
        layout = QVBoxLayout()
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)
        
        # Header: Icon + Name
        header = QHBoxLayout()
        
        icon_label = QLabel("💾")
        icon_label.setFont(QFont("Segoe UI", 20))
        header.addWidget(icon_label)
        
        name_label = QLabel(f"<b>{vendor} {model}</b>")
        name_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        header.addWidget(name_label)
        
        header.addStretch()
        layout.addLayout(header)
        
        # Info: Path + Size
        info_layout = QHBoxLayout()
        
        path_label = QLabel(f"Path: {self.device_path}")
        path_label.setStyleSheet("color: #888; font-size: 10px;")
        info_layout.addWidget(path_label)
        
        info_layout.addStretch()
        
        size_label = QLabel(f"Size: {size_human}")
        size_label.setStyleSheet("color: #666; font-size: 10px;")
        info_layout.addWidget(size_label)
        
        layout.addLayout(info_layout)
        
        self.setLayout(layout)
    
    def update_style(self):
        """Update card style based on selection state."""
        if self.is_selected:
            self.setStyleSheet("""
                DeviceCard {
                    background-color: #2a5a8a;
                    border: 2px solid #4a9ade;
                    border-radius: 8px;
                    padding: 8px;
                }
            """)
        else:
            self.setStyleSheet("""
                DeviceCard {
                    background-color: #2d2d2d;
                    border: 2px solid #444;
                    border-radius: 8px;
                    padding: 8px;
                }
                DeviceCard:hover {
                    border-color: #666;
                }
            """)
    
    def mousePressEvent(self, event):
        """Handle card click."""
        self.selected.emit(self.device_path)
        super().mousePressEvent(event)
