"""
Theme selection dialog for Lifus.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QGroupBox, QCheckBox, QSlider
)
from PySide6.QtCore import Qt, Signal

from lifus.core.theme import ThemeManager


class ThemeDialog(QDialog):
    """Dialog for selecting theme and appearance options."""
    
    theme_changed = Signal(str)
    
    def __init__(self, current_theme: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Appearance Settings")
        self.setMinimumSize(400, 300)
        self.current_theme = current_theme
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Theme selection
        theme_group = QGroupBox("Theme")
        theme_layout = QVBoxLayout()
        
        self.theme_combo = QComboBox()
        for theme in ThemeManager.AVAILABLE_THEMES:
            self.theme_combo.addItem(theme.capitalize(), theme)
        
        # Set current theme
        index = ThemeManager.AVAILABLE_THEMES.index(self.current_theme)
        self.theme_combo.setCurrentIndex(index)
        
        self.theme_combo.currentTextChanged.connect(self.on_theme_changed)
        theme_layout.addWidget(self.theme_combo)
        
        theme_group.setLayout(theme_layout)
        layout.addWidget(theme_group)
        
        # Sound settings
        sound_group = QGroupBox("Sounds")
        sound_layout = QVBoxLayout()
        
        self.sound_enabled = QCheckBox("Enable sound notifications")
        self.sound_enabled.setChecked(True)
        sound_layout.addWidget(self.sound_enabled)
        
        volume_layout = QHBoxLayout()
        volume_layout.addWidget(QLabel("Volume:"))
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        volume_layout.addWidget(self.volume_slider)
        sound_layout.addLayout(volume_layout)
        
        sound_group.setLayout(sound_layout)
        layout.addWidget(sound_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        apply_btn = QPushButton("Apply")
        apply_btn.clicked.connect(self.apply_and_close)
        button_layout.addWidget(apply_btn)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def on_theme_changed(self, theme_name: str):
        """Handle theme selection."""
        self.theme_changed.emit(theme_name)
    
    def apply_and_close(self):
        """Apply settings and close."""
        self.accept()
    
    def get_theme(self) -> str:
        """Get selected theme."""
        return self.theme_combo.currentData()
    
    def get_sound_enabled(self) -> bool:
        """Get sound enabled state."""
        return self.sound_enabled.isChecked()
    
    def get_volume(self) -> float:
        """Get volume level."""
        return self.volume_slider.value() / 100.0
