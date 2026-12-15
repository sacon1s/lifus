"""
Theme manager for Lifus.
Supports dark and light themes.
"""

from PySide6.QtWidgets import QApplication, QPushButton, QComboBox, QSpinBox
from PySide6.QtGui import QPalette, QColor
from PySide6.QtCore import Qt


class ThemeManager:
    """Manages application themes."""

    DARK_THEME = "dark"
    LIGHT_THEME = "light"

    @staticmethod
    def apply_dark_theme(app: QApplication):
        """Apply dark theme to application."""
        app.setStyle("Fusion")

        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(30, 30, 30))
        palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Base, QColor(45, 45, 45))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
        palette.setColor(QPalette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Button, QColor(60, 60, 60))
        palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
        palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
        palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)

        app.setPalette(palette)

        # Apply stylesheet for better button appearance
        app.setStyleSheet("""
            QPushButton {
                background-color: #3c3c3c;
                border: 1px solid #555555;
                padding: 5px 15px;
                color: white;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #2a2a2a;
            }
            QPushButton:disabled {
                background-color: #2a2a2a;
                color: #666666;
            }
            QComboBox {
                background-color: #2d2d2d;
                border: 1px solid #555555;
                padding: 3px;
                color: white;
            }
            QComboBox:hover {
                border: 1px solid #777777;
            }
            QComboBox::drop-down {
                border: none;
            }
            QSpinBox {
                background-color: #2d2d2d;
                border: 1px solid #555555;
                padding: 3px;
                color: white;
            }
            QGroupBox {
                border: 1px solid #555555;
                border-radius: 3px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

    @staticmethod
    def apply_light_theme(app: QApplication):
        """Apply light theme to application."""
        app.setStyle("Fusion")

        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(240, 240, 240))
        palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.black)
        palette.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(240, 240, 240))
        palette.setColor(QPalette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.black)
        palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.black)
        palette.setColor(QPalette.ColorRole.Button, QColor(220, 220, 220))
        palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.black)
        palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
        palette.setColor(QPalette.ColorRole.Link, QColor(0, 0, 255))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(0, 120, 215))
        palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.white)

        app.setPalette(palette)

        # Apply stylesheet for better button appearance
        app.setStyleSheet("""
            QPushButton {
                background-color: #e0e0e0;
                border: 1px solid #aaaaaa;
                padding: 5px 15px;
                color: black;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #d0d0d0;
            }
            QPushButton:pressed {
                background-color: #c0c0c0;
            }
            QPushButton:disabled {
                background-color: #f0f0f0;
                color: #999999;
            }
            QComboBox {
                background-color: white;
                border: 1px solid #aaaaaa;
                padding: 3px;
                color: black;
            }
            QComboBox:hover {
                border: 1px solid #888888;
            }
            QComboBox::drop-down {
                border: none;
            }
            QSpinBox {
                background-color: white;
                border: 1px solid #aaaaaa;
                padding: 3px;
                color: black;
            }
            QGroupBox {
                border: 1px solid #aaaaaa;
                border-radius: 3px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

    @staticmethod
    def toggle_theme(app: QApplication, current_theme: str) -> str:
        """Toggle between dark and light themes."""
        if current_theme == ThemeManager.DARK_THEME:
            ThemeManager.apply_light_theme(app)
            return ThemeManager.LIGHT_THEME
        else:
            ThemeManager.apply_dark_theme(app)
            return ThemeManager.DARK_THEME
