"""
Bad block check dialog for Lifus.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QTextEdit, QGroupBox, QMessageBox, QComboBox
)
from PySide6.QtCore import Qt, QThread, Signal

from lifus.core.bad_blocks import BadBlockChecker, BadBlockReport


class BadBlockWorker(QThread):
    """Worker thread for bad block checking."""
    progress = Signal(float)
    finished = Signal(object)
    error = Signal(str)
    
    def __init__(self, device_path: str, test_size_mb: int = None):
        super().__init__()
        self.device_path = device_path
        self.test_size_mb = test_size_mb
    
    def run(self):
        try:
            checker = BadBlockChecker()
            checker.set_progress_callback(self.progress.emit)
            
            report = checker.check_device(self.device_path, self.test_size_mb)
            self.finished.emit(report)
            
        except Exception as e:
            self.error.emit(str(e))


class BadBlockDialog(QDialog):
    """Dialog for checking bad blocks on device."""
    
    def __init__(self, device_path: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bad Block Check")
        self.setMinimumSize(500, 400)
        
        self.device_path = device_path
        self.worker = None
        self.checker = BadBlockChecker()
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Device info
        info_label = QLabel(f"Device: {self.device_path}")
        layout.addWidget(info_label)
        
        # Test size selection
        size_group = QGroupBox("Test Size")
        size_layout = QVBoxLayout()
        
        self.size_combo = QComboBox()
        self.size_combo.addItem("Quick (20MB - first and last 10MB)")
        self.size_combo.addItem("Small (100MB)")
        self.size_combo.addItem("Medium (500MB)")
        self.size_combo.addItem("Large (1GB)")
        self.size_combo.addItem("Full Device")
        self.size_combo.setCurrentIndex(1)  # Default to 100MB
        size_layout.addWidget(self.size_combo)
        
        size_group.setLayout(size_layout)
        layout.addWidget(size_group)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)
        
        # Results
        results_group = QGroupBox("Results")
        results_layout = QVBoxLayout()
        
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setMaximumHeight(150)
        results_layout.addWidget(self.results_text)
        
        results_group.setLayout(results_layout)
        layout.addWidget(results_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.check_btn = QPushButton("Start Check")
        self.check_btn.clicked.connect(self.start_check)
        button_layout.addWidget(self.check_btn)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_check)
        button_layout.addWidget(self.cancel_btn)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def start_check(self):
        """Start bad block check."""
        self.check_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Testing...")
        self.results_text.clear()
        
        # Get test size
        size_index = self.size_combo.currentIndex()
        test_size = [20, 100, 500, 1024, None][size_index]
        
        self.worker = BadBlockWorker(self.device_path, test_size)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()
    
    def cancel_check(self):
        """Cancel check."""
        if self.worker:
            self.worker.checker.cancel()
            self.status_label.setText("Cancelling...")
    
    def on_progress(self, value: float):
        """Handle progress update."""
        self.progress_bar.setValue(int(value * 100))
    
    def on_finished(self, report: BadBlockReport):
        """Handle check completion."""
        self.check_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.progress_bar.setValue(100)
        
        # Display results
        results = f"""Bad Block Test Results
{'='*40}
Device: {report.device_path}
Block Size: {report.block_size / (1024*1024):.1f} MB
Test Duration: {report.test_duration_sec:.1f}s

Total Blocks: {report.total_blocks}
Good Blocks: {report.good_blocks}
Bad Blocks: {report.bad_blocks}
Slow Blocks: {report.slow_blocks}

Health: {report.health_percentage:.1f}%
Status: {'HEALTHY' if report.is_healthy else 'UNHEALTHY - DO NOT USE'}
"""
        self.results_text.setPlainText(results)
        self.status_label.setText("Check complete")
        
        # Show warning if bad blocks found
        if not report.is_healthy:
            QMessageBox.warning(
                self,
                "Bad Blocks Found",
                f"Found {report.bad_blocks} bad block(s)!\n\n"
                f"This device is NOT reliable for writing.\n"
                f"Please use a different USB drive."
            )
    
    def on_error(self, error_msg: str):
        """Handle error."""
        self.check_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.status_label.setText("Error")
        
        self.results_text.setPlainText(f"Error: {error_msg}")
        QMessageBox.critical(self, "Error", error_msg)
    
    def closeEvent(self, event):
        """Handle close."""
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Warning", "Check in progress. Please wait or cancel.")
            event.ignore()
        else:
            event.accept()
