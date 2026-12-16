"""
Advanced MultiBoot dialog for Lifus.
Modern interface with drag-and-drop ISO management.
"""

import os
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QProgressBar, QMessageBox, QFrame, QScrollArea,
    QWidget, QSizePolicy, QToolTip, QComboBox
)
from PySide6.QtCore import Qt, Signal, QMimeData
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QFont, QIcon

from lifus.core.multiboot_manager import MultiBootManager, ISOEntry, ISOStatus
from lifus.ui.device_card import DeviceCard
from lifus.ui.progress_widget import ProgressWidget


class ISOListWidget(QFrame):
    """Widget for displaying list of ISOs with drag-and-drop."""
    
    iso_added = Signal(str)
    iso_removed = Signal(int)
    iso_moved = Signal(int, int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            ISOListWidget {
                background-color: #1a1a1a;
                border: 2px dashed #555;
                border-radius: 8px;
                min-height: 200px;
            }
            ISOListWidget:hover {
                border-color: #4a9ade;
            }
        """)
        
        self.layout = QVBoxLayout()
        self.layout.setSpacing(8)
        self.layout.setContentsMargins(12, 12, 12, 12)
        self.setLayout(self.layout)
        
        self.empty_label = QLabel("Drag & drop ISO files here\nor click 'Add ISO' button")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color: #888; font-size: 12px;")
        self.layout.addWidget(self.empty_label)
    
    def add_iso_entry(self, entry: ISOEntry):
        """Add ISO entry widget."""
        # Remove empty label
        if self.empty_label:
            self.layout.removeWidget(self.empty_label)
            self.empty_label.hide()
        
        # Create ISO card
        card = self._create_iso_card(entry)
        self.layout.addWidget(card)
    
    def clear_entries(self):
        """Clear all ISO entries."""
        # Remove all widgets except empty label
        for i in reversed(range(self.layout.count())):
            widget = self.layout.itemAt(i).widget()
            if widget and widget != self.empty_label:
                self.layout.removeWidget(widget)
                widget.deleteLater()
        
        # Show empty label
        if self.empty_label:
            self.layout.addWidget(self.empty_label)
            self.empty_label.show()
    
    def _create_iso_card(self, entry: ISOEntry) -> QFrame:
        """Create ISO entry card."""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #2d2d2d;
                border: 1px solid #444;
                border-radius: 6px;
                padding: 8px;
            }
        """)
        
        layout = QHBoxLayout()
        layout.setSpacing(12)
        
        # Icon
        icon = QLabel("💿")
        icon.setFont(QFont("Segoe UI", 16))
        layout.addWidget(icon)
        
        # Info
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        name_label = QLabel(entry.name)
        name_label.setStyleSheet("color: white; font-weight: bold; font-size: 11px;")
        info_layout.addWidget(name_label)
        
        size_label = QLabel(f"Size: {entry.size_human}")
        size_label.setStyleSheet("color: #888; font-size: 9px;")
        info_layout.addWidget(size_label)
        
        layout.addLayout(info_layout)
        layout.addStretch()
        
        # Status
        status = self._get_status_widget(entry)
        layout.addWidget(status)
        
        # Remove button
        remove_btn = QPushButton("✕")
        remove_btn.setFixedSize(24, 24)
        remove_btn.setStyleSheet("""
            QPushButton {
                background-color: #c0392b;
                color: white;
                border: none;
                border-radius: 12px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #e74c3c;
            }
        """)
        remove_btn.setToolTip("Remove ISO")
        layout.addWidget(remove_btn)
        
        card.setLayout(layout)
        return card
    
    def _get_status_widget(self, entry: ISOEntry) -> QLabel:
        """Get status indicator widget."""
        status_map = {
            ISOStatus.ADDED: ("✓", "#27ae60"),
            ISOStatus.WRITING: ("⏳", "#f39c12"),
            ISOStatus.WRITTEN: ("✅", "#27ae60"),
            ISOStatus.ERROR: ("❌", "#e74c3c"),
            ISOStatus.REMOVING: ("🗑️", "#95a5a6"),
        }
        
        symbol, color = status_map.get(entry.status, ("?", "#888"))
        label = QLabel(symbol)
        label.setStyleSheet(f"color: {color}; font-size: 14px;")
        label.setToolTip(entry.status.value)
        return label
    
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
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.endswith('.iso'):
                self.iso_added.emit(file_path)


class AdvancedMultiBootDialog(QDialog):
    """Advanced MultiBoot dialog with modern interface."""
    
    def __init__(self, devices: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle("MultiBoot USB Creator")
        self.setMinimumSize(700, 600)
        
        self.devices = devices
        self.manager = MultiBootManager()
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize modern UI."""
        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)
        self.setLayout(layout)
        
        # Header
        header = QLabel("MultiBoot USB Creator")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.setStyleSheet("color: #4a9ade;")
        layout.addWidget(header)
        
        subtitle = QLabel("Create USB drive with multiple bootable ISOs")
        subtitle.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(subtitle)
        
        # Device selection
        device_section = QLabel("Select USB Device:")
        device_section.setStyleSheet("color: white; font-weight: bold; font-size: 12px;")
        layout.addWidget(device_section)
        
        self.device_combo = QComboBox()
        self.device_combo.setStyleSheet("""
            QComboBox {
                background-color: #2d2d2d;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 8px;
                color: white;
                font-size: 11px;
            }
        """)
        for device in self.devices:
            self.device_combo.addItem(f"{device.path} - {device.model} ({device.size_human})")
        layout.addWidget(self.device_combo)
        
        # ISO list section
        iso_section = QLabel("ISO Images:")
        iso_section.setStyleSheet("color: white; font-weight: bold; font-size: 12px;")
        layout.addWidget(iso_section)
        
        self.iso_list = ISOListWidget()
        self.iso_list.iso_added.connect(self.on_iso_added)
        layout.addWidget(self.iso_list)
        
        # Action buttons
        action_layout = QHBoxLayout()
        
        add_btn = QPushButton("+ Add ISO")
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #4a9ade;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5aaade;
            }
        """)
        add_btn.clicked.connect(self.add_iso)
        action_layout.addWidget(add_btn)
        
        clear_btn = QPushButton("Clear All")
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
        clear_btn.clicked.connect(self.clear_all)
        action_layout.addWidget(clear_btn)
        
        action_layout.addStretch()
        
        # Total size
        self.total_label = QLabel("Total: 0 MB")
        self.total_label.setStyleSheet("color: #888; font-size: 11px;")
        action_layout.addWidget(self.total_label)
        
        layout.addLayout(action_layout)
        
        # Progress
        self.progress = ProgressWidget()
        layout.addWidget(self.progress)
        
        # Create button
        create_btn = QPushButton("Create MultiBoot USB")
        create_btn.setMinimumHeight(44)
        create_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
            QPushButton:disabled {
                background-color: #555;
            }
        """)
        create_btn.clicked.connect(self.create_multiboot)
        layout.addWidget(create_btn)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)
    
    def add_iso(self):
        """Add ISO via file dialog."""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "Select ISO Images", "", "ISO Images (*.iso);;All Files (*)"
        )
        
        for path in file_paths:
            self.on_iso_added(path)
    
    def on_iso_added(self, path: str):
        """Handle ISO added."""
        if self.manager.add_iso(path):
            entry = self.manager.entries[-1]
            self.iso_list.add_iso_entry(entry)
            self.update_total()
    
    def clear_all(self):
        """Clear all ISOs."""
        self.manager.clear_all()
        self.iso_list.clear_entries()
        self.update_total()
    
    def update_total(self):
        """Update total size label."""
        total_mb = self.manager.get_total_size() / (1024 * 1024)
        count = self.manager.get_entry_count()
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
        self.progress.set_status("Not implemented yet", "#f39c12")
    
    def closeEvent(self, event):
        """Handle close."""
        event.accept()
