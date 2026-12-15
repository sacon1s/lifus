"""
ISO Download dialog for Lifus.
Allows downloading popular Linux distributions.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QProgressBar, QGroupBox, QMessageBox, QFileDialog
)
from PySide6.QtCore import Qt, QThread, Signal

from lifus.core.iso_downloader import ISODownloader, ISODownload, AVAILABLE_ISOS


class DownloadWorker(QThread):
    """Worker thread for ISO download."""
    progress = Signal(float)
    finished = Signal(object)
    error = Signal(str)
    
    def __init__(self, iso_download: ISODownload, output_dir: str):
        super().__init__()
        self.iso_download = iso_download
        self.output_dir = output_dir
        self._cancel_flag = False
        self._downloader = None
    
    def cancel(self):
        """Cancel download."""
        self._cancel_flag = True
        if self._downloader:
            self._downloader.cancel()
    
    def run(self):
        self._downloader = ISODownloader()
        self._downloader.set_progress_callback(self.progress.emit)
        
        # Check for cancellation
        if self._cancel_flag:
            return
        
        result = self._downloader.download_iso(self.iso_download, self.output_dir)
        
        if result and not self._cancel_flag:
            self.finished.emit(result)
        elif self._cancel_flag:
            self.error.emit("Download cancelled")


class DownloadDialog(QDialog):
    """Dialog for downloading ISO images."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Download ISO")
        self.setMinimumSize(500, 300)
        
        self.worker = None
        self.downloaded_path = None
        
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # ISO selection
        iso_group = QGroupBox("Select Distribution")
        iso_layout = QVBoxLayout()
        
        self.iso_combo = QComboBox()
        for iso in AVAILABLE_ISOS:
            self.iso_combo.addItem(f"{iso.name} ({iso.size_mb} MB)", iso)
        iso_layout.addWidget(self.iso_combo)
        
        iso_group.setLayout(iso_layout)
        layout.addWidget(iso_group)
        
        # Download location
        location_group = QGroupBox("Download Location")
        location_layout = QHBoxLayout()
        
        self.location_label = QLabel("~/Downloads")
        location_layout.addWidget(self.location_label)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_location)
        location_layout.addWidget(browse_btn)
        
        location_group.setLayout(location_layout)
        layout.addWidget(location_group)
        
        # Progress
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.progress)
        
        # Status
        self.status_label = QLabel("Ready to download")
        layout.addWidget(self.status_label)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.download_btn = QPushButton("Download")
        self.download_btn.clicked.connect(self.start_download)
        button_layout.addWidget(self.download_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.cancel_download)
        button_layout.addWidget(cancel_btn)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)

    def browse_location(self):
        """Browse for download location."""
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "Select Download Directory",
            "~/Downloads"
        )
        if dir_path:
            self.location_label.setText(dir_path)

    def start_download(self):
        """Start download."""
        iso_download = self.iso_combo.currentData()
        output_dir = self.location_label.text()
        
        self.download_btn.setEnabled(False)
        self.progress.setValue(0)
        self.status_label.setText(f"Downloading {iso_download.name}...")
        
        self.worker = DownloadWorker(iso_download, output_dir)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def cancel_download(self):
        """Cancel download."""
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.status_label.setText("Download cancelled")
            self.download_btn.setEnabled(True)

    def on_progress(self, value: float):
        """Handle download progress."""
        self.progress.setValue(int(value * 100))

    def on_finished(self, path: str):
        """Handle download completion."""
        self.downloaded_path = path
        self.status_label.setText(f"Download complete: {path}")
        self.download_btn.setEnabled(True)
        self.progress.setValue(100)
        QMessageBox.information(self, "Success", f"ISO downloaded to:\n{path}")

    def on_error(self, error_msg: str):
        """Handle download error."""
        self.status_label.setText("Download failed")
        self.download_btn.setEnabled(True)
        QMessageBox.critical(self, "Error", error_msg)

    def closeEvent(self, event):
        """Handle close."""
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Warning", "Download in progress. Please wait or cancel.")
            event.ignore()
        else:
            event.accept()
