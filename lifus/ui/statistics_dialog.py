"""
Statistics dialog for Lifus.
Shows usage statistics and history.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QTableWidget, QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt

from lifus.core.statistics import StatsManager, Statistics


class StatisticsDialog(QDialog):
    """Dialog to show application statistics."""

    def __init__(self, stats_manager: StatsManager, parent=None):
        super().__init__(parent)
        self.stats_manager = stats_manager
        self.setWindowTitle("Lifus Statistics")
        self.setMinimumSize(700, 500)
        
        self.init_ui()
        self.load_statistics()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Statistics summary
        summary_group = QGroupBox("Summary")
        summary_layout = QVBoxLayout()
        
        self.total_label = QLabel("Total Writes: 0")
        self.success_label = QLabel("Successful: 0")
        self.failed_label = QLabel("Failed: 0")
        self.avg_time_label = QLabel("Average Time: 0s")
        self.top_iso_label = QLabel("Most Used ISO: N/A")
        self.top_device_label = QLabel("Most Used Device: N/A")
        
        summary_layout.addWidget(self.total_label)
        summary_layout.addWidget(self.success_label)
        summary_layout.addWidget(self.failed_label)
        summary_layout.addWidget(self.avg_time_label)
        summary_layout.addWidget(self.top_iso_label)
        summary_layout.addWidget(self.top_device_label)
        
        summary_group.setLayout(summary_layout)
        layout.addWidget(summary_group)
        
        # History table
        history_group = QGroupBox("Write History")
        history_layout = QVBoxLayout()
        
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Date", "ISO", "Device", "Scheme", "Filesystem", "Duration", "Status"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        history_layout.addWidget(self.table)
        
        history_group.setLayout(history_layout)
        layout.addWidget(history_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)

    def load_statistics(self):
        """Load and display statistics."""
        stats = self.stats_manager.get_statistics()
        
        # Update summary
        self.total_label.setText(f"Total Writes: {stats.total_writes}")
        self.success_label.setText(f"Successful: {stats.successful_writes}")
        self.failed_label.setText(f"Failed: {stats.failed_writes}")
        self.avg_time_label.setText(f"Average Time: {stats.average_duration}s")
        self.top_iso_label.setText(f"Most Used ISO: {stats.most_used_iso}")
        self.top_device_label.setText(f"Most Used Device: {stats.most_used_device}")
        
        # Populate table
        self.table.setRowCount(len(stats.records))
        
        for i, record in enumerate(stats.records):
            # Date
            date_item = QTableWidgetItem(record.timestamp)
            self.table.setItem(i, 0, date_item)
            
            # ISO
            iso_item = QTableWidgetItem(record.iso_name)
            self.table.setItem(i, 1, iso_item)
            
            # Device
            device_item = QTableWidgetItem(record.device_model)
            self.table.setItem(i, 2, device_item)
            
            # Partition scheme
            scheme_item = QTableWidgetItem(record.partition_scheme)
            self.table.setItem(i, 3, scheme_item)
            
            # Filesystem
            fs_item = QTableWidgetItem(record.file_system)
            self.table.setItem(i, 4, fs_item)
            
            # Duration
            duration_item = QTableWidgetItem(f"{record.duration_seconds:.1f}s")
            self.table.setItem(i, 5, duration_item)
            
            # Status
            status_item = QTableWidgetItem("✓" if record.success else "✗")
            self.table.setItem(i, 6, status_item)
            
            # Color code status
            if record.success:
                status_item.setForeground(Qt.GlobalColor.green)
            else:
                status_item.setForeground(Qt.GlobalColor.red)
