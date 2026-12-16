"""
Lifus - Linux Bootable USB Creator
A Linux port of Rufus for creating bootable USB drives.
Runs as regular user, uses pkexec/polkit for disk operations.
"""

import sys
import os

# Add project root to path if running from source
if __name__ == "__main__":
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from lifus.ui.main_window import MainWindow
from lifus.core.config import ConfigManager
from lifus.core.theme import ThemeManager


def main():
    """Main entry point for Lifus application."""
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("Lifus")
    app.setApplicationVersion("0.2.0-alpha")
    app.setOrganizationName("Lifus")

    # Load configuration
    config = ConfigManager()
    
    # Apply saved theme
    saved_theme = config.get_theme()
    if saved_theme == ThemeManager.LIGHT_THEME:
        ThemeManager.apply_light_theme(app)
    else:
        ThemeManager.apply_dark_theme(app)

    # Set application style
    app.setStyle("Fusion")

    window = MainWindow(config)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
