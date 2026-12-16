"""
System tray icon for Lifus.
Provides system tray integration with context menu.
"""

from PySide6.QtWidgets import (
    QSystemTrayIcon, QMenu, QApplication, QMessageBox
)
from PySide6.QtGui import QIcon, QAction
from PySide6.QtCore import QObject, Signal, Qt


class TrayIcon(QObject):
    """System tray icon manager."""
    
    show_window = Signal()
    quit_app = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.tray_icon = None
        self.setup_tray()
    
    def setup_tray(self):
        """Setup system tray icon and menu."""
        # Check if system tray is available
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        
        # Create tray icon
        self.tray_icon = QSystemTrayIcon(self)
        
        # Try to set icon (use default if not available)
        icon = QIcon.fromTheme("drive-removable-media", QIcon())
        if icon.isNull():
            # Create a simple colored icon
            from PySide6.QtGui import QPixmap, QPainter, QColor
            pixmap = QPixmap(32, 32)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            painter.setBrush(QColor(42, 130, 218))
            painter.drawEllipse(0, 0, 32, 32)
            painter.end()
            icon = QIcon(pixmap)
        
        self.tray_icon.setIcon(icon)
        self.tray_icon.setToolTip("Lifus - Bootable USB Creator")
        
        # Create context menu
        context_menu = QMenu()
        
        show_action = QAction("Show Lifus", self)
        show_action.triggered.connect(self.show_window.emit)
        context_menu.addAction(show_action)
        
        context_menu.addSeparator()
        
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_app.emit)
        context_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(context_menu)
        
        # Handle double-click
        self.tray_icon.activated.connect(self.on_activated)
        
        # Show tray icon
        self.tray_icon.show()
    
    def on_activated(self, reason):
        """Handle tray icon activation."""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_window.emit()
    
    def show_message(self, title: str, message: str, icon_type=None):
        """Show notification message."""
        if self.tray_icon:
            if icon_type is None:
                icon_type = QSystemTrayIcon.MessageIcon.Information
            self.tray_icon.showMessage(title, message, icon_type, 3000)
    
    def hide(self):
        """Hide tray icon."""
        if self.tray_icon:
            self.tray_icon.hide()
    
    def show(self):
        """Show tray icon."""
        if self.tray_icon:
            self.tray_icon.show()
