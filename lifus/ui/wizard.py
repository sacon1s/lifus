"""
Setup Wizard for Lifus.
Step-by-step guide for new users.
"""

from PySide6.QtWidgets import (
    QWizard, QWizardPage, QVBoxLayout, QHBoxLayout, QLabel, 
    QComboBox, QPushButton, QRadioButton, QGroupBox,
    QFileDialog, QLineEdit, QCheckBox
)
from PySide6.QtGui import QAction
from PySide6.QtCore import Qt, Signal


class WelcomePage(QWizardPage):
    """Welcome page of the wizard."""
    
    def __init__(self):
        super().__init__()
        self.setTitle("Welcome to Lifus!")
        
        layout = QVBoxLayout()
        
        label = QLabel(
            "This wizard will help you create a bootable USB drive.\n\n"
            "Click 'Next' to continue."
        )
        label.setWordWrap(True)
        layout.addWidget(label)
        
        self.setLayout(layout)


class DevicePage(QWizardPage):
    """Device selection page."""
    
    def __init__(self, devices=None):
        super().__init__()
        self.setTitle("Select USB Device")
        self.devices = devices or []
        
        layout = QVBoxLayout()
        
        label = QLabel("Choose the USB device to write to:")
        layout.addWidget(label)
        
        self.device_combo = QComboBox()
        for device in self.devices:
            self.device_combo.addItem(f"{device.path} - {device.model} ({device.size_human})")
        layout.addWidget(self.device_combo)
        
        warning = QLabel("⚠️ All data on the selected device will be erased!")
        warning.setStyleSheet("color: red; font-weight: bold;")
        layout.addWidget(warning)
        
        self.setLayout(layout)
    
    def validatePage(self):
        """Validate device selection."""
        return self.device_combo.currentIndex() >= 0
    
    def get_device_index(self):
        """Get selected device index."""
        return self.device_combo.currentIndex()


class ISOPage(QWizardPage):
    """ISO selection page."""
    
    def __init__(self):
        super().__init__()
        self.setTitle("Select ISO Image")
        
        layout = QVBoxLayout()
        
        label = QLabel("Choose the ISO file to write:")
        layout.addWidget(label)
        
        iso_layout = QHBoxLayout()
        self.iso_path = QLineEdit()
        self.iso_path.setReadOnly(True)
        iso_layout.addWidget(self.iso_path)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_iso)
        iso_layout.addWidget(browse_btn)
        
        layout.addLayout(iso_layout)
        
        self.setLayout(layout)
    
    def browse_iso(self):
        """Open file dialog to select ISO."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select ISO Image",
            "",
            "ISO Images (*.iso *.img);;All Files (*)"
        )
        if file_path:
            self.iso_path.setText(file_path)
            self.setField("iso_path", file_path)
    
    def validatePage(self):
        """Validate ISO selection."""
        return bool(self.iso_path.text())
    
    def get_iso_path(self):
        """Get selected ISO path."""
        return self.iso_path.text()


class OptionsPage(QWizardPage):
    """Options configuration page."""
    
    def __init__(self):
        super().__init__()
        self.setTitle("Configure Options")
        
        layout = QVBoxLayout()
        
        # Partition scheme
        partition_group = QGroupBox("Partition Scheme")
        partition_layout = QVBoxLayout()
        
        self.mbr_radio = QRadioButton("MBR (BIOS or UEFI)")
        self.gpt_radio = QRadioButton("GPT (UEFI only)")
        self.mbr_radio.setChecked(True)
        
        partition_layout.addWidget(self.mbr_radio)
        partition_layout.addWidget(self.gpt_radio)
        partition_group.setLayout(partition_layout)
        layout.addWidget(partition_group)
        
        # File system
        fs_group = QGroupBox("File System")
        fs_layout = QVBoxLayout()
        
        self.fs_combo = QComboBox()
        self.fs_combo.addItems(["FAT32", "NTFS", "exFAT", "ext4"])
        fs_layout.addWidget(self.fs_combo)
        fs_group.setLayout(fs_layout)
        layout.addWidget(fs_group)
        
        self.setLayout(layout)
    
    def get_partition_scheme(self):
        """Get selected partition scheme."""
        return "GPT" if self.gpt_radio.isChecked() else "MBR"
    
    def get_filesystem(self):
        """Get selected filesystem."""
        return self.fs_combo.currentText()


class SummaryPage(QWizardPage):
    """Summary page before writing."""
    
    def __init__(self):
        super().__init__()
        self.setTitle("Summary")
        
        layout = QVBoxLayout()
        
        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label)
        
        warning = QLabel("⚠️ Click 'Finish' to start writing. This will erase all data on the device!")
        warning.setStyleSheet("color: red; font-weight: bold;")
        layout.addWidget(warning)
        
        self.setLayout(layout)
    
    def initializePage(self):
        """Initialize summary."""
        wizard = self.wizard()
        device_idx = wizard.get_field("device_index")
        iso_path = wizard.get_field("iso_path")
        partition = wizard.get_field("partition_scheme")
        filesystem = wizard.get_field("filesystem")
        
        summary = (
            f"<b>Device:</b> Index {device_idx}<br>"
            f"<b>ISO:</b> {iso_path}<br>"
            f"<b>Partition Scheme:</b> {partition}<br>"
            f"<b>File System:</b> {filesystem}"
        )
        self.summary_label.setText(summary)


class SetupWizard(QWizard):
    """Main setup wizard."""
    
    write_started = Signal(dict)
    
    def __init__(self, devices=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Lifus Setup Wizard")
        self.setMinimumSize(600, 400)
        
        self._fields = {}
        
        # Add pages
        self.addPage(WelcomePage())
        self.addPage(DevicePage(devices))
        self.addPage(ISOPage())
        self.addPage(OptionsPage())
        self.addPage(SummaryPage())
        
        self.setOption(QWizard.WizardOption.IndependentPages, False)
    
    def get_field(self, name):
        """Get field value."""
        return self._fields.get(name)
    
    def set_field(self, name, value):
        """Set field value."""
        self._fields[name] = value
    
    def nextId(self):
        """Handle next button."""
        current_id = self.currentId()
        
        # Store fields before moving to next page
        if current_id == 1:  # Device page
            device_page = self.page(1)
            self.set_field("device_index", device_page.get_device_index())
        elif current_id == 2:  # ISO page
            iso_page = self.page(2)
            self.set_field("iso_path", iso_page.get_iso_path())
        elif current_id == 3:  # Options page
            options_page = self.page(3)
            self.set_field("partition_scheme", options_page.get_partition_scheme())
            self.set_field("filesystem", options_page.get_filesystem())
        
        return super().nextId()
    
    def accept(self):
        """Handle finish button."""
        # Emit signal with all settings
        settings = {
            "device_index": self.get_field("device_index"),
            "iso_path": self.get_field("iso_path"),
            "partition_scheme": self.get_field("partition_scheme"),
            "filesystem": self.get_field("filesystem")
        }
        self.write_started.emit(settings)
        super().accept()
