"""
Advanced MultiBoot dialog for Lifus.
Matches the style of the main window.
"""

import os
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QFileDialog, QProgressBar,
    QGroupBox, QMessageBox, QFrame, QComboBox, QSizePolicy, QWidget
)
from PySide6.QtCore import Qt, Signal, QMimeData
from PySide6.QtGui import QDragEnterEvent, QDropEvent

from lifus.core.multiboot_manager import MultiBootManager, ISOEntry, ISOStatus


class ISOListFrame(QFrame):
    """Frame for displaying ISO list with drag-and-drop."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        
        layout = QVBoxLayout()
        layout.setSpacing(4)
        layout.setContentsMargins(8, 8, 8, 8)
        self.setLayout(layout)
        
        self.empty_label = QLabel("Drag & drop ISO files here or click 'Add ISO'")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color: gray; padding: 20px;")
        layout.addWidget(self.empty_label)
    
    def add_iso_widget(self, name: str, size_human: str, status: str):
        """Add ISO entry widget."""
        if self.empty_label:
            self.empty_label.hide()
        
        row = QFrame()
        row.setStyleSheet("background-color: #2d2d2d; border: 1px solid #555; border-radius: 3px;")
        row_layout = QHBoxLayout()
        row_layout.setContentsMargins(8, 4, 8, 4)
        
        icon = QLabel("💿")
        row_layout.addWidget(icon)
        
        info = QVBoxLayout()
        info.setSpacing(0)
        
        name_label = QLabel(name)
        name_label.setStyleSheet("color: white; font-weight: bold;")
        info.addWidget(name_label)
        
        size_label = QLabel(f"Size: {size_human}")
        size_label.setStyleSheet("color: gray; font-size: 10px;")
        info.addWidget(size_label)
        
        row_layout.addLayout(info)
        row_layout.addStretch()
        
        status_label = QLabel(status)
        status_label.setStyleSheet("color: #888;")
        row_layout.addWidget(status_label)
        
        row.setLayout(row_layout)
        self.layout().addWidget(row)
    
    def clear_widgets(self):
        """Clear all ISO widgets."""
        layout = self.layout()
        while layout.count() > 1:
            item = layout.takeAt(1)
            if item.widget():
                item.widget().deleteLater()
        
        if self.empty_label:
            self.empty_label.show()
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter."""
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().endswith('.iso'):
                    event.acceptProposedAction()
                    return
        event.ignore()
    
    def dropEvent(self, event: QDropEvent):
        """Handle drop."""
        # This will be handled by parent dialog
        pass


class AdvancedMultiBootDialog(QDialog):
    """Advanced MultiBoot dialog matching main window style."""
    
    def __init__(self, devices: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Lifus - MultiBoot USB Creator")
        self.setMinimumSize(600, 500)
        
        self.devices = devices
        self.manager = MultiBootManager()
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI matching main window style."""
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        self.setLayout(layout)
        
        # Device selection group
        device_group = QGroupBox("Device")
        device_layout = QGridLayout()
        
        device_layout.addWidget(QLabel("Device:"), 0, 0)
        self.device_combo = QComboBox()
        self.device_combo.setMinimumWidth(300)
        for device in self.devices:
            self.device_combo.addItem(f"{device.path} [{device.vendor} {device.model}] - {device.size_human}")
        device_layout.addWidget(self.device_combo, 0, 1)
        
        device_group.setLayout(device_layout)
        layout.addWidget(device_group)
        
        # ISO selection group
        iso_group = QGroupBox("ISO Images")
        iso_layout = QVBoxLayout()
        
        self.iso_list = ISOListFrame()
        iso_layout.addWidget(self.iso_list)
        
        # Buttons row
        button_row = QHBoxLayout()
        
        add_btn = QPushButton("+ Add ISO")
        add_btn.clicked.connect(self.add_iso)
        button_row.addWidget(add_btn)
        
        clear_btn = QPushButton("Clear All")
        clear_btn.clicked.connect(self.clear_all)
        button_row.addWidget(clear_btn)
        
        button_row.addStretch()
        
        self.total_label = QLabel("Total: 0 ISOs, 0 MB")
        button_row.addWidget(self.total_label)
        
        iso_layout.addLayout(button_row)
        iso_group.setLayout(iso_layout)
        layout.addWidget(iso_group)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("Ready")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)
        
        # Action buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        create_btn = QPushButton("Create MultiBoot USB")
        create_btn.setFixedWidth(180)
        create_btn.setMinimumHeight(40)
        create_btn.clicked.connect(self.create_multiboot)
        button_layout.addWidget(create_btn)
        
        close_btn = QPushButton("Close")
        close_btn.setFixedWidth(120)
        close_btn.setMinimumHeight(40)
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
    
    def add_iso(self):
        """Add ISO via file dialog."""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "Select ISO Images", "", "ISO Images (*.iso);;All Files (*)"
        )
        
        for path in file_paths:
            if self.manager.add_iso(path):
                entry = self.manager.entries[-1]
                self.iso_list.add_iso_widget(entry.name, entry.size_human, "Added")
                self.update_total()
    
    def clear_all(self):
        """Clear all ISOs."""
        self.manager.clear_all()
        self.iso_list.clear_widgets()
        self.update_total()
    
    def update_total(self):
        """Update total size label."""
        count = self.manager.get_entry_count()
        total_mb = self.manager.get_total_size() / (1024 * 1024)
        self.total_label.setText(f"Total: {count} ISOs, {total_mb:.0f} MB")
    
    def create_multiboot(self):
        """Create multi-boot USB."""
        if self.manager.get_entry_count() == 0:
            QMessageBox.warning(self, "Warning", "Please add at least one ISO image.")
            return
        
        reply = QMessageBox.warning(
            self, "Confirm",
            "ALL DATA ON THE SELECTED DEVICE WILL BE ERASED!\n\n"
            f"Create MultiBoot USB with {self.manager.get_entry_count()} ISO(s)?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # TODO: Implement actual creation
        self.status_label.setText("Not implemented yet")
    
    def closeEvent(self, event):
        """Handle close."""
        event.accept()
