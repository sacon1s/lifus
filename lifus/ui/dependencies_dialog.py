"""
Dependencies dialog for Lifus.
Shows and installs system dependencies.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTreeWidget, QTreeWidgetItem, QGroupBox, QMessageBox, QTextEdit
)
from PySide6.QtCore import Qt

from lifus.core.dependencies import DependencyInstaller


class DependenciesDialog(QDialog):
    """Dialog for managing system dependencies."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("System Dependencies")
        self.setMinimumSize(600, 500)
        
        self.installer = DependencyInstaller()
        
        self.init_ui()
        self.check_dependencies()
    
    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Package manager info
        info_label = QLabel(f"Package Manager: {self.installer.package_manager.value if self.installer.package_manager else 'Not detected'}")
        layout.addWidget(info_label)
        
        # Dependencies tree
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Package", "Status", "Description"])
        layout.addWidget(self.tree)
        
        # Install buttons
        button_layout = QHBoxLayout()
        
        install_required_btn = QPushButton("Install Required")
        install_required_btn.clicked.connect(self.install_required)
        button_layout.addWidget(install_required_btn)
        
        install_selected_btn = QPushButton("Install Selected")
        install_selected_btn.clicked.connect(self.install_selected)
        button_layout.addWidget(install_selected_btn)
        
        button_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
        
        # Output
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumHeight(100)
        layout.addWidget(self.output)
    
    def check_dependencies(self):
        """Check and display dependencies."""
        self.tree.clear()
        
        status = self.installer.check_dependencies()
        
        # Required packages
        for package, installed in status['required'].items():
            item = QTreeWidgetItem()
            item.setText(0, package)
            item.setText(1, "✓ Installed" if installed else "✗ Missing")
            item.setText(2, "Required")
            
            if not installed:
                item.setForeground(1, Qt.red)
                item.setCheckState(0, Qt.Checked)
            else:
                item.setForeground(1, Qt.green)
            
            self.tree.addTopLevelItem(item)
        
        # Optional packages
        optional_header = QTreeWidgetItem()
        optional_header.setText(0, "Optional Packages")
        optional_header.setExpanded(True)
        self.tree.addTopLevelItem(optional_header)
        
        for package, info in status['optional'].items():
            item = QTreeWidgetItem()
            item.setText(0, package)
            item.setText(1, "✓ Installed" if info['installed'] else "✗ Missing")
            item.setText(2, info['description'])
            
            if not info['installed']:
                item.setForeground(1, Qt.red)
                item.setCheckState(0, Qt.Unchecked)
            else:
                item.setForeground(1, Qt.green)
            
            optional_header.addChild(item)
    
    def install_required(self):
        """Install required dependencies."""
        reply = QMessageBox.question(
            self,
            "Install Required",
            "Install all required dependencies?\nThis requires sudo privileges.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        
        if reply == QMessageBox.Yes:
            self.output.append("Installing required dependencies...")
            success = self.installer.install_required()
            
            if success:
                self.output.append("✓ Required dependencies installed successfully")
                QMessageBox.information(self, "Success", "Required dependencies installed!")
                self.check_dependencies()
            else:
                self.output.append("✗ Failed to install dependencies")
                QMessageBox.critical(self, "Error", "Failed to install dependencies!")
    
    def install_selected(self):
        """Install selected optional dependencies."""
        selected_packages = []
        
        # Traverse tree
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            
            # Check top-level items
            if item.checkState(0) == Qt.Checked:
                selected_packages.append(item.text(0))
            
            # Check children
            for j in range(item.childCount()):
                child = item.child(j)
                if child.checkState(0) == Qt.Checked:
                    selected_packages.append(child.text(0))
        
        if not selected_packages:
            QMessageBox.warning(self, "Warning", "Please select packages to install.")
            return
        
        reply = QMessageBox.question(
            self,
            "Install Selected",
            f"Install {len(selected_packages)} package(s)?\nThis requires sudo privileges.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        
        if reply == QMessageBox.Yes:
            self.output.append(f"Installing: {', '.join(selected_packages)}")
            
            for package in selected_packages:
                success = self.installer.install_optional(package)
                if success:
                    self.output.append(f"  ✓ {package}")
                else:
                    self.output.append(f"  ✗ {package}")
            
            QMessageBox.information(self, "Complete", "Installation complete!")
            self.check_dependencies()
