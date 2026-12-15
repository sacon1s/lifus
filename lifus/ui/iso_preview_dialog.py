"""
ISO Preview dialog for Lifus.
Shows contents of ISO images in a tree view.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTreeWidget, QTreeWidgetItem, QGroupBox, QProgressBar
)
from PySide6.QtCore import Qt

from lifus.core.iso_preview import preview_iso, ISOPreview


class ISOPreviewDialog(QDialog):
    """Dialog to preview ISO contents."""

    def __init__(self, iso_path: str, parent=None):
        super().__init__(parent)
        self.iso_path = iso_path
        self.setWindowTitle(f"ISO Preview - {iso_path.split('/')[-1]}")
        self.setMinimumSize(600, 500)
        
        self.init_ui()
        self.load_preview()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Info group
        info_group = QGroupBox("ISO Information")
        info_layout = QVBoxLayout()
        
        self.volume_label = QLabel("Volume: Unknown")
        self.size_label = QLabel("Size: Unknown")
        self.files_label = QLabel("Files: 0")
        self.boot_label = QLabel("Boot: Unknown")
        
        info_layout.addWidget(self.volume_label)
        info_layout.addWidget(self.size_label)
        info_layout.addWidget(self.files_label)
        info_layout.addWidget(self.boot_label)
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # Indeterminate
        layout.addWidget(self.progress)
        
        # File tree
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Name", "Size", "Type"])
        layout.addWidget(self.tree)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)

    def load_preview(self):
        """Load and display ISO preview."""
        preview = preview_iso(self.iso_path)
        
        if not preview:
            self.volume_label.setText("Error: Failed to preview ISO")
            self.progress.hide()
            return
        
        # Update info
        self.volume_label.setText(f"Volume: {preview.volume_label}")
        self.size_label.setText(f"Size: {preview.total_size_human}")
        self.files_label.setText(f"Files: {preview.total_files}")
        
        boot_modes = []
        if preview.has_efi:
            boot_modes.append("UEFI")
        if preview.has_bios:
            boot_modes.append("BIOS")
        
        boot_text = ", ".join(boot_modes) if boot_modes else "None"
        self.boot_label.setText(f"Boot: {boot_text}")
        
        # Populate tree
        self.tree.clear()
        
        for file in preview.files:
            item = QTreeWidgetItem()
            
            # Name
            name = file.path.split('/')[-1]
            item.setText(0, name)
            
            # Size
            if file.is_directory:
                item.setText(1, "")
                item.setText(2, "Directory")
            else:
                item.setText(1, file.size_human)
                item.setText(2, "File")
            
            # Add to appropriate parent
            parts = file.path.split('/')
            if len(parts) > 1:
                # Find or create parent
                parent = self.tree
                for part in parts[:-1]:
                    # Search for existing parent
                    found = False
                    for i in range(parent.topLevelItemCount() if parent == self.tree else parent.childCount()):
                        child = parent.topLevelItem(i) if parent == self.tree else parent.child(i)
                        if child.text(0) == part:
                            parent = child
                            found = True
                            break
                    
                    if not found:
                        new_item = QTreeWidgetItem()
                        new_item.setText(0, part)
                        new_item.setText(2, "Directory")
                        if parent == self.tree:
                            self.tree.addTopLevelItem(new_item)
                        else:
                            parent.addChild(new_item)
                        parent = new_item
                
                if parent == self.tree:
                    self.tree.addTopLevelItem(item)
                else:
                    parent.addChild(item)
            else:
                self.tree.addTopLevelItem(item)
        
        # Expand first few levels
        self.tree.expandToDepth(2)
        
        # Hide progress
        self.progress.hide()
