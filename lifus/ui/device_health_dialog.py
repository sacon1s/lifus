"""
Device Health dialog for Lifus.
Shows SMART data and runs speed tests.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QProgressBar, QTextEdit, QComboBox, QMessageBox
)
from PySide6.QtCore import Qt, QThread, Signal

from lifus.core.device_health import get_smart_data, run_speed_test, secure_erase, SMARTData, SpeedTestResult


class HealthWorker(QThread):
    """Worker thread for health operations."""
    finished = Signal(object)
    error = Signal(str)
    
    def __init__(self, operation: str, device_path: str, method: str = "quick"):
        super().__init__()
        self.operation = operation
        self.device_path = device_path
        self.method = method
    
    def run(self):
        try:
            if self.operation == "smart":
                result = get_smart_data(self.device_path)
                self.finished.emit(result)
            elif self.operation == "speed":
                result = run_speed_test(self.device_path)
                self.finished.emit(result)
            elif self.operation == "erase":
                success = secure_erase(self.device_path, self.method)
                self.finished.emit(success)
        except Exception as e:
            self.error.emit(str(e))


class DeviceHealthDialog(QDialog):
    """Dialog for device health operations."""
    
    def __init__(self, device_path: str, parent=None):
        super().__init__(parent)
        self.device_path = device_path
        self.setWindowTitle(f"Device Health - {device_path}")
        self.setMinimumSize(500, 400)
        
        self.worker = None
        self._closing = False
        
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # SMART Data group
        smart_group = QGroupBox("SMART Data")
        smart_layout = QVBoxLayout()
        
        self.smart_text = QTextEdit()
        self.smart_text.setReadOnly(True)
        smart_layout.addWidget(self.smart_text)
        
        smart_btn = QPushButton("Check SMART")
        smart_btn.clicked.connect(self.check_smart)
        smart_layout.addWidget(smart_btn)
        
        smart_group.setLayout(smart_layout)
        layout.addWidget(smart_group)
        
        # Speed Test group
        speed_group = QGroupBox("Speed Test")
        speed_layout = QVBoxLayout()
        
        self.speed_text = QTextEdit()
        self.speed_text.setReadOnly(True)
        self.speed_text.setMaximumHeight(100)
        speed_layout.addWidget(self.speed_text)
        
        speed_btn = QPushButton("Run Speed Test")
        speed_btn.clicked.connect(self.run_speed_test)
        speed_layout.addWidget(speed_btn)
        
        speed_group.setLayout(speed_layout)
        layout.addWidget(speed_group)
        
        # Secure Erase group
        erase_group = QGroupBox("Secure Erase")
        erase_layout = QVBoxLayout()
        
        erase_layout.addWidget(QLabel("Warning: This will permanently erase all data!"))
        erase_layout.addWidget(QLabel("Note: Single pass is recommended for USB flash drives."))
        
        self.erase_combo = QComboBox()
        self.erase_combo.addItems(["Quick (1 pass, recommended)", "TRIM/Discard (SSD only)"])
        erase_layout.addWidget(self.erase_combo)
        
        erase_btn = QPushButton("Erase Device")
        erase_btn.setStyleSheet("background-color: red; color: white;")
        erase_btn.clicked.connect(self.secure_erase)
        erase_layout.addWidget(erase_btn)
        
        erase_group.setLayout(erase_layout)
        layout.addWidget(erase_group)
        
        # Bad Block Check group
        badblock_group = QGroupBox("Bad Block Check")
        badblock_layout = QVBoxLayout()
        
        badblock_layout.addWidget(QLabel("Check device for bad sectors before writing."))
        
        badblock_btn = QPushButton("Run Bad Block Check")
        badblock_btn.clicked.connect(self.run_badblock_check)
        badblock_layout.addWidget(badblock_btn)
        
        badblock_group.setLayout(badblock_layout)
        layout.addWidget(badblock_group)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)

    def check_smart(self):
        """Check SMART data."""
        self.smart_text.setText("Checking SMART data...")
        
        self.worker = HealthWorker("smart", self.device_path)
        self.worker.finished.connect(self.on_smart_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def on_smart_finished(self, result):
        """Handle SMART data result."""
        if self._closing:
            return
        if result is None:
            self.smart_text.setText("SMART data not available for this device.\nUSB drives typically don't support SMART.")
        else:
            text = f"""SMART Health Report for {self.device_path}

Model: {result.model}
Serial: {result.serial}

Overall Health: {result.overall_health}
Temperature: {result.temperature or 'N/A'} °C
Power On Hours: {result.power_on_hours or 'N/A'}
Power Cycle Count: {result.power_cycle_count or 'N/A'}
Reallocated Sectors: {result.reallocated_sectors or 'N/A'}
Raw Read Error Rate: {result.raw_read_error_rate or 'N/A'}
"""
            self.smart_text.setText(text)

    def run_speed_test(self):
        """Run speed test."""
        self.speed_text.setText("Running speed test (100 MB)...")
        
        self.worker = HealthWorker("speed", self.device_path)
        self.worker.finished.connect(self.on_speed_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def on_speed_finished(self, result):
        """Handle speed test result."""
        if self._closing:
            return
        if result is None:
            self.speed_text.setText("Speed test failed.")
        else:
            text = f"""Speed Test Results (100 MB)

Write Speed: {result.write_speed_mb} MB/s
Read Speed: {result.read_speed_mb} MB/s

Write Time: {result.write_time_sec} s
Read Time: {result.read_time_sec} s
"""
            self.speed_text.setText(text)

    def secure_erase(self):
        """Secure erase device."""
        method = "quick" if self.erase_combo.currentIndex() == 0 else "trim"
        
        reply = QMessageBox.warning(
            self,
            "Confirm Erase",
            f"ALL DATA ON {self.device_path} WILL BE PERMANENTLY DESTROYED!\n\n"
            f"Method: {method}\n\n"
            "Are you absolutely sure?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        self.worker = HealthWorker("erase", self.device_path, method)
        self.worker.finished.connect(self.on_erase_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def on_erase_finished(self, result):
        """Handle erase result."""
        if result:
            QMessageBox.information(self, "Success", "Device erased successfully.")
        else:
            QMessageBox.critical(self, "Error", "Erase failed.")

    def on_error(self, error_msg):
        """Handle error."""
        QMessageBox.critical(self, "Error", error_msg)

    def run_badblock_check(self):
        """Run bad block check."""
        from lifus.ui.badblock_dialog import BadBlockDialog
        dialog = BadBlockDialog(self.device_path, self)
        dialog.exec()

    def closeEvent(self, event):
        """Handle close."""
        if self.worker and self.worker.isRunning():
            self._closing = True
            QMessageBox.warning(self, "Warning", "Operation in progress. Please wait.")
            event.ignore()
        else:
            # Quit worker thread properly
            if self.worker:
                self.worker.quit()
                self.worker.wait(3000)  # Wait up to 3 seconds
            event.accept()
