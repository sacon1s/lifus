"""
Update dialog for Lifus.
Shows update information and download progress.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QTextEdit, QMessageBox
)
from PySide6.QtCore import Qt, QThread, Signal

from lifus.core.updater import UpdateChecker, VersionInfo


class UpdateWorker(QThread):
    """Worker thread for checking updates."""
    finished = Signal(object)
    error = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.checker = UpdateChecker()
    
    def run(self):
        try:
            result = self.checker.check_for_updates()
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class UpdateDialog(QDialog):
    """Dialog for checking and downloading updates."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Check for Updates")
        self.setMinimumSize(500, 400)
        
        self.version_info = None
        self.worker = None
        
        self.init_ui()
        self.check_updates()
    
    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Status label
        self.status_label = QLabel("Checking for updates...")
        layout.addWidget(self.status_label)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # Indeterminate
        layout.addWidget(self.progress)
        
        # Version info
        self.version_group = QVBoxLayout()
        layout.addLayout(self.version_group)
        
        # Changelog
        self.changelog = QTextEdit()
        self.changelog.setReadOnly(True)
        self.changelog.setMaximumHeight(200)
        layout.addWidget(self.changelog)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.update_btn = QPushButton("Update")
        self.update_btn.setEnabled(False)
        self.update_btn.clicked.connect(self.download_update)
        button_layout.addWidget(self.update_btn)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def check_updates(self):
        """Start checking for updates."""
        self.worker = UpdateWorker()
        self.worker.finished.connect(self.on_update_check_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()
    
    def on_update_check_finished(self, version_info: VersionInfo):
        """Handle update check result."""
        self.progress.setRange(0, 100)
        self.progress.setValue(100)
        
        if version_info is None:
            self.status_label.setText("Failed to check for updates")
            return
        
        if version_info.is_latest:
            self.version_info = version_info
            self.status_label.setText(f"Update available: v{version_info.version}")
            self.changelog.setPlainText(version_info.changelog)
            self.update_btn.setEnabled(True)
        else:
            self.status_label.setText("You have the latest version")
            self.update_btn.setEnabled(False)
    
    def download_update(self):
        """Download and install update."""
        if not self.version_info:
            return
        
        reply = QMessageBox.question(
            self,
            "Confirm Update",
            f"Download and install v{self.version_info.version}?\n\n"
            "The application will need to be restarted after update.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        
        if reply == QMessageBox.Yes:
            # Open download page in browser
            import subprocess
            subprocess.run(["xdg-open", self.version_info.download_url])
            
            QMessageBox.information(
                self,
                "Download Started",
                f"Update download started in your browser.\n\n"
                f"Follow the installation instructions in the release notes."
            )
            
            self.close()
    
    def on_error(self, error_msg):
        """Handle error."""
        self.status_label.setText("Error checking for updates")
        QMessageBox.critical(self, "Error", error_msg)
    
    def closeEvent(self, event):
        """Handle close."""
        if self.worker and self.worker.isRunning():
            event.ignore()
        else:
            event.accept()
