"""
Theme manager for Lifus.
Supports multiple themes.
"""

from PySide6.QtWidgets import QApplication, QPushButton, QComboBox, QSpinBox
from PySide6.QtGui import QPalette, QColor
from PySide6.QtCore import Qt


class ThemeManager:
    """Manages application themes."""

    DARK_THEME = "dark"
    LIGHT_THEME = "light"
    BLUE_THEME = "blue"
    GREEN_THEME = "green"
    RED_THEME = "red"
    
    AVAILABLE_THEMES = [DARK_THEME, LIGHT_THEME, BLUE_THEME, GREEN_THEME, RED_THEME]

    @staticmethod
    def apply_theme(app: QApplication, theme_name: str):
        """Apply theme by name."""
        if theme_name == ThemeManager.DARK_THEME:
            ThemeManager.apply_dark_theme(app)
        elif theme_name == ThemeManager.LIGHT_THEME:
            ThemeManager.apply_light_theme(app)
        elif theme_name == ThemeManager.BLUE_THEME:
            ThemeManager.apply_blue_theme(app)
        elif theme_name == ThemeManager.GREEN_THEME:
            ThemeManager.apply_green_theme(app)
        elif theme_name == ThemeManager.RED_THEME:
            ThemeManager.apply_red_theme(app)
        else:
            ThemeManager.apply_dark_theme(app)

    @staticmethod
    def apply_dark_theme(app: QApplication):
        """Apply dark theme."""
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
        app.setStyleSheet(ThemeManager._get_dark_stylesheet())

    @staticmethod
    def apply_light_theme(app: QApplication):
        """Apply light theme."""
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
        app.setStyleSheet(ThemeManager._get_light_stylesheet())

    @staticmethod
    def apply_blue_theme(app: QApplication):
        """Apply blue theme."""
        app.setStyle("Fusion")
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(20, 40, 80))
        palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Base, QColor(30, 60, 120))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(40, 80, 160))
        palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Button, QColor(50, 100, 200))
        palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Highlight, QColor(100, 150, 255))
        app.setPalette(palette)
        app.setStyleSheet(ThemeManager._get_blue_stylesheet())

    @staticmethod
    def apply_green_theme(app: QApplication):
        """Apply green theme."""
        app.setStyle("Fusion")
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(20, 60, 20))
        palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Base, QColor(30, 90, 30))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(40, 120, 40))
        palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Button, QColor(50, 150, 50))
        palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Highlight, QColor(100, 200, 100))
        app.setPalette(palette)
        app.setStyleSheet(ThemeManager._get_green_stylesheet())

    @staticmethod
    def apply_red_theme(app: QApplication):
        """Apply red theme."""
        app.setStyle("Fusion")
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(80, 20, 20))
        palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Base, QColor(120, 30, 30))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(160, 40, 40))
        palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Button, QColor(200, 50, 50))
        palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
        palette.setColor(QPalette.ColorRole.Highlight, QColor(255, 100, 100))
        app.setPalette(palette)
        app.setStyleSheet(ThemeManager._get_red_stylesheet())

    @staticmethod
    def _get_dark_stylesheet() -> str:
        """Get dark theme stylesheet."""
        return """
            QPushButton {
                background-color: #3c3c3c;
                border: 1px solid #555555;
                padding: 5px 15px;
                color: white;
                min-width: 80px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #2a2a2a;
            }
            QComboBox, QSpinBox {
                background-color: #2d2d2d;
                border: 1px solid #555555;
                padding: 3px;
                color: white;
                border-radius: 3px;
            }
            QGroupBox {
                border: 1px solid #555555;
                border-radius: 3px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """

    @staticmethod
    def _get_light_stylesheet() -> str:
        """Get light theme stylesheet."""
        return """
            QPushButton {
                background-color: #e0e0e0;
                border: 1px solid #aaaaaa;
                padding: 5px 15px;
                color: black;
                min-width: 80px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #d0d0d0;
            }
            QPushButton:pressed {
                background-color: #c0c0c0;
            }
            QComboBox, QSpinBox {
                background-color: white;
                border: 1px solid #aaaaaa;
                padding: 3px;
                color: black;
                border-radius: 3px;
            }
            QGroupBox {
                border: 1px solid #aaaaaa;
                border-radius: 3px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """

    @staticmethod
    def _get_blue_stylesheet() -> str:
        """Get blue theme stylesheet."""
        return """
            QPushButton {
                background-color: #3264c8;
                border: 1px solid #4a8ae8;
                padding: 5px 15px;
                color: white;
                min-width: 80px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #4a8ae8;
            }
            QComboBox, QSpinBox {
                background-color: #1e3c78;
                border: 1px solid #4a8ae8;
                padding: 3px;
                color: white;
                border-radius: 3px;
            }
            QGroupBox {
                border: 1px solid #4a8ae8;
                border-radius: 3px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """

    @staticmethod
    def _get_green_stylesheet() -> str:
        """Get green theme stylesheet."""
        return """
            QPushButton {
                background-color: #329632;
                border: 1px solid #4ac84a;
                padding: 5px 15px;
                color: white;
                min-width: 80px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #4ac84a;
            }
            QComboBox, QSpinBox {
                background-color: #1e5a1e;
                border: 1px solid #4ac84a;
                padding: 3px;
                color: white;
                border-radius: 3px;
            }
            QGroupBox {
                border: 1px solid #4ac84a;
                border-radius: 3px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """

    @staticmethod
    def _get_red_stylesheet() -> str:
        """Get red theme stylesheet."""
        return """
            QPushButton {
                background-color: #c83232;
                border: 1px solid #e84a4a;
                padding: 5px 15px;
                color: white;
                min-width: 80px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #e84a4a;
            }
            QComboBox, QSpinBox {
                background-color: #781e1e;
                border: 1px solid #e84a4a;
                padding: 3px;
                color: white;
                border-radius: 3px;
            }
            QGroupBox {
                border: 1px solid #e84a4a;
                border-radius: 3px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """

    @staticmethod
    def toggle_theme(app: QApplication, current_theme: str) -> str:
        """Toggle between dark and light themes."""
        if current_theme == ThemeManager.DARK_THEME:
            ThemeManager.apply_light_theme(app)
            return ThemeManager.LIGHT_THEME
        else:
            ThemeManager.apply_dark_theme(app)
            return ThemeManager.DARK_THEME
