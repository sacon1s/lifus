"""
Multi-boot USB dialog for Lifus.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QComboBox, QFileDialog,
    QProgressBar, QMessageBox, QGroupBox
)
from PySide6.QtCore import Qt, QThread, Signal

from lifus.core.multiboot import MultiBootCreator


class MultiBootWorker(QThread):
    """Worker thread for multi-boot creation."""
    progress = Signal(str, int)
    finished = Signal(bool, str)
    
    def __init__(self, creator: MultiBootCreator, device_path: str):
        super().__init__()
        self.creator = creator
        self.device_path = device_path
    
    def run(self):
        def progress_callback(message: str, percentage: int):
            self.progress.emit(message, percentage)
        
        success = self.creator.create_multiboot_usb(self.device_path, progress_callback)
        
        if success:
            self.finished.emit(True, f"Multi-boot USB created with {len(self.creator.iso_entries)} ISOs")
        else:
            self.finished.emit(False, "Failed to create multi-boot USB")


class MultiBootDialog(QDialog):
    """Dialog for creating multi-boot USB drives."""
    
    def __init__(self, devices: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Multi-Boot USB Creator")
        self.setMinimumSize(600, 500)
        
        self.devices = devices
        self.creator = MultiBootCreator()
        self.worker = None
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Device selection
        device_group = QGroupBox("USB Device")
        device_layout = QVBoxLayout()
        
        self.device_combo = QComboBox()
        for device in self.devices:
            self.device_combo.addItem(f"{device.path} - {device.model} ({device.size_human})")
        device_layout.addWidget(self.device_combo)
        
        device_group.setLayout(device_layout)
        layout.addWidget(device_group)
        
        # ISO list
        iso_group = QGroupBox("ISO Images")
        iso_layout = QVBoxLayout()
        
        self.iso_list = QListWidget()
        iso_layout.addWidget(self.iso_list)
        
        button_layout = QHBoxLayout()
        
        add_btn = QPushButton("Add ISO...")
        add_btn.clicked.connect(self.add_iso)
        button_layout.addWidget(add_btn)
        
        remove_btn = QPushButton("Remove Selected")
        remove_btn.clicked.connect(self.remove_iso)
        button_layout.addWidget(remove_btn)
        
        button_layout.addStretch()
        
        self.total_label = QLabel("Total: 0 MB")
        button_layout.addWidget(self.total_label)
        
        iso_layout.addLayout(button_layout)
        iso_group.setLayout(iso_layout)
        layout.addWidget(iso_group)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)
        
        # Action buttons
        action_layout = QHBoxLayout()
        action_layout.addStretch()
        
        self.create_btn = QPushButton("Create Multi-Boot USB")
        self.create_btn.clicked.connect(self.create_multiboot)
        action_layout.addWidget(self.create_btn)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        action_layout.addWidget(close_btn)
        
        layout.addLayout(action_layout)
    
    def add_iso(self):
        """Add ISO to list."""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select ISO Images",
            "",
            "ISO Images (*.iso);;All Files (*)"
        )
        
        for path in file_paths:
            if self.creator.add_iso(path):
                item = QListWidgetItem(os.path.basename(path))
                item.setData(Qt.UserRole, path)
                self.iso_list.addItem(item)
        
        self.update_total()
    
    def remove_iso(self):
        """Remove selected ISO."""
        current_row = self.iso_list.currentRow()
        if current_row >= 0:
            self.iso_list.takeItem(current_row)
            self.creator.remove_iso(current_row)
            self.update_total()
    
    def update_total(self):
        """Update total size label."""
        total = self.creator.get_total_size()
        total_mb = total / (1024 * 1024)
        self.total_label.setText(f"Total: {total_mb:.0f} MB")
    
    def create_multiboot(self):
        """Start multi-boot creation."""
        if not self.creator.iso_entries:
            QMessageBox.warning(self, "Warning", "Please add at least one ISO image.")
            return
        
        if not self.devices:
            QMessageBox.warning(self, "Warning", "No USB devices found.")
            return
        
        device_index = self.device_combo.currentIndex()
        if device_index < 0:
            return
        
        device = self.devices[device_index]
        
        # Confirm
        reply = QMessageBox.warning(
            self,
            "Confirm",
            f"ALL DATA ON {device.path} WILL BE ERASED!\n\n"
            f"Create multi-boot USB with {len(self.creator.iso_entries)} ISO(s)?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # Disable UI
        self.create_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        
        # Start worker
        self.worker = MultiBootWorker(self.creator, device.path)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.start()
    
    def on_progress(self, message: str, percentage: int):
        """Handle progress update."""
        self.progress_bar.setValue(percentage)
        self.status_label.setText(message)
    
    def on_finished(self, success: bool, message: str):
        """Handle completion."""
        self.create_btn.setEnabled(True)
        
        if success:
            QMessageBox.information(self, "Success", message)
        else:
            QMessageBox.critical(self, "Error", message)
        
        self.status_label.setText(message)
    
    def closeEvent(self, event):
        """Handle close."""
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Warning", "Operation in progress. Please wait.")
            event.ignore()
        else:
            event.accept()
