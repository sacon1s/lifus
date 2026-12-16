"""
Main window for Lifus application.
"""

import os
import logging
import subprocess
import time
from datetime import datetime
from typing import Optional
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QComboBox, QPushButton, QFileDialog, QProgressBar,
    QGroupBox, QMessageBox, QStatusBar, QSpinBox, QMenuBar, QMenu, QApplication,
    QInputDialog, QLineEdit
)
from PySide6.QtCore import Qt, QThread, Signal, QObject, QMimeData
from PySide6.QtGui import QAction, QDragEnterEvent, QDropEvent

from lifus.core.device_manager import list_removable_devices, USBDevice, is_device_mounted, unmount_device
from lifus.core.device_validator import DeviceValidator, DeviceRisk
from lifus.core.iso_analyzer import analyze_iso, ISOInfo, BootMode
from lifus.core.advanced_writer import AdvancedISOWriter, WriteProgress, WriteStatus, logger as writer_logger
from lifus.core.theme import ThemeManager
from lifus.core.config import ConfigManager
from lifus.core.device_health import get_smart_data, run_speed_test, secure_erase, SMARTData, SpeedTestResult
from lifus.core.statistics import StatsManager, WriteRecord
from lifus.core.windows_iso import is_windows_iso, prepare_windows_usb
from lifus.core.bootloader import install_grub, install_syslinux
from lifus.core.iso_compression import compress_iso, create_iso_from_directory
from lifus.core.tray import TrayIcon
from lifus.core.updater import UpdateChecker
from lifus.core.sounds import SoundManager, SoundEvent
from lifus.core.profiles import ProfileManager, Profile
from lifus.core.animations import AnimationManager
from lifus.core.multiboot import MultiBootCreator
from lifus.core.dependencies import DependencyInstaller
from lifus.core.bad_blocks import BadBlockChecker
from lifus.ui.iso_preview_dialog import ISOPreviewDialog
from lifus.ui.device_health_dialog import DeviceHealthDialog
from lifus.ui.statistics_dialog import StatisticsDialog
from lifus.ui.download_dialog import DownloadDialog
from lifus.ui.wizard import SetupWizard
from lifus.ui.update_dialog import UpdateDialog
from lifus.ui.theme_dialog import ThemeDialog
from lifus.ui.multiboot_dialog import MultiBootDialog
from lifus.ui.dependencies_dialog import DependenciesDialog
from lifus.ui.advanced_multiboot_dialog import AdvancedMultiBootDialog
from lifus.ui.badblock_dialog import BadBlockDialog


class WriterSignals(QObject):
    """Signals for cross-thread communication."""
    progress_updated = Signal(object)  # WriteProgress
    write_finished = Signal(bool, str)  # success, message


class WriteWorker(QThread):
    """Worker thread for ISO writing."""
    progress_updated = Signal(object)
    write_finished = Signal(bool, str)

    def __init__(self, writer: AdvancedISOWriter, iso_path: str, device_path: str, iso_info: ISOInfo):
        super().__init__()
        self.writer = writer
        self.iso_path = iso_path
        self.device_path = device_path
        self.iso_info = iso_info

    def run(self):
        self.writer.set_progress_callback(self.on_progress)
        success = self.writer.write_iso(self.iso_path, self.device_path, self.iso_info)
        if success:
            self.write_finished.emit(True, "Write completed successfully!")
        else:
            self.write_finished.emit(False, "Write failed. Check the log for details.")

    def on_progress(self, progress: WriteProgress):
        self.progress_updated.emit(progress)


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, config: ConfigManager = None):
        super().__init__()
        self.setWindowTitle("Lifus - Bootable USB Creator")
        self.setMinimumSize(600, 500)
        self.setAcceptDrops(True)  # Enable drag and drop

        self.config = config or ConfigManager()
        self.writer = AdvancedISOWriter()
        self.iso_info: Optional[ISOInfo] = None
        self.write_worker = None
        self.devices: list[USBDevice] = []
        self.log_file_path = writer_logger.handlers[0].baseFilename if writer_logger.handlers else "No log file"
        self.current_theme = self.config.get_theme()
        self.stats_manager = StatsManager()
        self.write_start_time = None
        self.tray_icon = None
        self.sound_manager = SoundManager(enabled=True)
        self.profile_manager = ProfileManager()
        
        writer_logger.info("Lifus application started")

        self.init_ui()
        self.init_menu()
        self.init_tray()
        self.refresh_devices()

    def init_ui(self):
        """Initialize the user interface."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)

        # Device selection group
        device_group = QGroupBox("Device")
        device_layout = QGridLayout()

        device_layout.addWidget(QLabel("Device:"), 0, 0)
        self.device_combo = QComboBox()
        self.device_combo.setMinimumWidth(300)
        device_layout.addWidget(self.device_combo, 0, 1)

        refresh_btn = QPushButton("↻")
        refresh_btn.setFixedWidth(30)
        refresh_btn.setToolTip("Refresh device list")
        refresh_btn.clicked.connect(self.refresh_devices)
        device_layout.addWidget(refresh_btn, 0, 2)

        health_btn = QPushButton("Health")
        health_btn.setToolTip("Check device health")
        health_btn.clicked.connect(self.show_device_health)
        device_layout.addWidget(health_btn, 0, 3)

        device_group.setLayout(device_layout)
        main_layout.addWidget(device_group)

        # Boot selection group
        boot_group = QGroupBox("Boot Selection")
        boot_layout = QGridLayout()

        boot_layout.addWidget(QLabel("Selection:"), 0, 0)
        self.iso_path_label = QLabel("Select an ISO image...")
        self.iso_path_label.setStyleSheet("color: gray;")
        boot_layout.addWidget(self.iso_path_label, 0, 1)

        select_btn = QPushButton("SELECT")
        select_btn.clicked.connect(self.select_iso)
        boot_layout.addWidget(select_btn, 0, 2)

        preview_btn = QPushButton("PREVIEW")
        preview_btn.clicked.connect(self.show_iso_preview)
        boot_layout.addWidget(preview_btn, 0, 3)

        boot_group.setLayout(boot_layout)
        main_layout.addWidget(boot_group)

        # Partition scheme group
        partition_group = QGroupBox("Partition Scheme")
        partition_layout = QGridLayout()

        partition_layout.addWidget(QLabel("Partition scheme:"), 0, 0)
        self.partition_combo = QComboBox()
        self.partition_combo.addItems(["MBR", "GPT"])
        partition_layout.addWidget(self.partition_combo, 0, 1)

        partition_layout.addWidget(QLabel("Target system:"), 1, 0)
        self.target_label = QLabel("BIOS or UEFI")
        partition_layout.addWidget(self.target_label, 1, 1)

        self.partition_combo.currentTextChanged.connect(self.update_target_label)

        partition_group.setLayout(partition_layout)
        main_layout.addWidget(partition_group)

        # Format options group
        format_group = QGroupBox("Format Options")
        format_layout = QGridLayout()

        format_layout.addWidget(QLabel("File system:"), 0, 0)
        self.fs_combo = QComboBox()
        self.fs_combo.addItems(["NTFS", "FAT32", "exFAT", "ext4"])
        format_layout.addWidget(self.fs_combo, 0, 1)

        format_layout.addWidget(QLabel("Cluster size:"), 1, 0)
        self.cluster_spin = QSpinBox()
        self.cluster_spin.setRange(512, 65536)
        self.cluster_spin.setValue(4096)
        self.cluster_spin.setSuffix(" bytes")
        format_layout.addWidget(self.cluster_spin, 1, 1)

        format_group.setLayout(format_layout)
        main_layout.addWidget(format_group)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        main_layout.addWidget(self.progress_bar)

        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.status_label)

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.start_btn = QPushButton("START")
        self.start_btn.setFixedWidth(120)
        self.start_btn.setMinimumHeight(40)
        self.start_btn.clicked.connect(self.start_write)
        button_layout.addWidget(self.start_btn)

        self.close_btn = QPushButton("CLOSE")
        self.close_btn.setFixedWidth(120)
        self.close_btn.setMinimumHeight(40)
        self.close_btn.clicked.connect(self.close)
        button_layout.addWidget(self.close_btn)

        button_layout.addStretch()
        main_layout.addLayout(button_layout)

        # Status bar
        self.statusBar().showMessage("Lifus v0.1 - Linux Bootable USB Creator")

    def init_menu(self):
        """Initialize menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        open_action = QAction("&Open ISO...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.select_iso)
        file_menu.addAction(open_action)
        
        download_action = QAction("&Download ISO...", self)
        download_action.setShortcut("Ctrl+D")
        download_action.triggered.connect(self.show_download_dialog)
        file_menu.addAction(download_action)
        
        file_menu.addSeparator()
        
        write_action = QAction("&Write to USB", self)
        write_action.setShortcut("Ctrl+W")
        write_action.triggered.connect(self.start_write)
        file_menu.addAction(write_action)
        
        multiboot_action = QAction("&Multi-Boot USB...", self)
        multiboot_action.triggered.connect(self.show_multiboot_dialog)
        file_menu.addAction(multiboot_action)
        
        file_menu.addSeparator()
        
        quit_action = QAction("&Quit", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)
        
        # View menu
        view_menu = menubar.addMenu("&View")
        
        refresh_action = QAction("&Refresh Devices", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_devices)
        view_menu.addAction(refresh_action)
        
        view_menu.addSeparator()
        
        appearance_action = QAction("&Appearance...", self)
        appearance_action.triggered.connect(self.show_theme_dialog)
        view_menu.addAction(appearance_action)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        wizard_action = QAction("&Setup Wizard", self)
        wizard_action.setShortcut("Ctrl+N")
        wizard_action.triggered.connect(self.show_wizard)
        help_menu.addAction(wizard_action)
        
        update_action = QAction("Check for &Updates...", self)
        update_action.triggered.connect(self.check_for_updates)
        help_menu.addAction(update_action)
        
        deps_action = QAction("System &Dependencies...", self)
        deps_action.triggered.connect(self.show_dependencies_dialog)
        help_menu.addAction(deps_action)
        
        stats_action = QAction("&Statistics", self)
        stats_action.setShortcut("Ctrl+S")
        stats_action.triggered.connect(self.show_statistics)
        help_menu.addAction(stats_action)
        
        about_action = QAction("&About Lifus", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def toggle_theme(self):
        """Toggle between dark and light theme."""
        # Find next theme in list
        current_index = ThemeManager.AVAILABLE_THEMES.index(self.current_theme)
        next_index = (current_index + 1) % len(ThemeManager.AVAILABLE_THEMES)
        new_theme = ThemeManager.AVAILABLE_THEMES[next_index]
        
        ThemeManager.apply_theme(QApplication.instance(), new_theme)
        self.current_theme = new_theme
        self.config.set_theme(new_theme)
        writer_logger.info(f"Theme changed to: {new_theme}")
    
    def show_theme_dialog(self):
        """Show theme selection dialog."""
        dialog = ThemeDialog(self.current_theme, self)
        dialog.theme_changed.connect(self.on_theme_changed)
        dialog.exec()
        
        if dialog.result():
            new_theme = dialog.get_theme()
            if new_theme != self.current_theme:
                ThemeManager.apply_theme(QApplication.instance(), new_theme)
                self.current_theme = new_theme
                self.config.set_theme(new_theme)
            
            self.sound_manager.set_enabled(dialog.get_sound_enabled())
            self.sound_manager.set_volume(dialog.get_volume())
    
    def on_theme_changed(self, theme_name: str):
        """Handle live theme preview."""
        if theme_name in ThemeManager.AVAILABLE_THEMES:
            ThemeManager.apply_theme(QApplication.instance(), theme_name)

    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "About Lifus",
            "Lifus v0.1\n\n"
            "Linux Bootable USB Creator\n"
            "A port of Rufus for Linux\n\n"
            "© 2026 Lifus Team\n"
            "License: GPL-3.0"
        )

    def update_target_label(self, scheme: str):
        """Update target system label based on partition scheme."""
        if scheme == "MBR":
            self.target_label.setText("BIOS or UEFI")
        elif scheme == "GPT":
            self.target_label.setText("UEFI (non CSM)")

    def refresh_devices(self):
        """Refresh the list of USB devices."""
        self.device_combo.clear()
        self.devices = list_removable_devices()

        if not self.devices:
            self.device_combo.addItem("No removable devices found")
            self.device_combo.setEnabled(False)
        else:
            self.device_combo.setEnabled(True)
            for device in self.devices:
                display = f"{device.path} [{device.vendor} {device.model}] - {device.size_human}"
                self.device_combo.addItem(display)

    def select_iso(self):
        """Open file dialog to select an ISO image."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select ISO Image",
            os.path.expanduser("~"),
            "ISO Images (*.iso *.img *.wim);;All Files (*)"
        )

        if file_path:
            self.iso_path = file_path
            self.iso_path_label.setText(os.path.basename(file_path))
            self.iso_path_label.setStyleSheet("color: black;")
            self.iso_path_label.setToolTip(file_path)

            # Analyze ISO
            try:
                writer_logger.info(f"Analyzing ISO: {file_path}")
                self.iso_info = analyze_iso(file_path)
                writer_logger.info(f"ISO Analysis: {self.iso_info.boot_mode.value}, "
                                  f"Recommended: {self.iso_info.recommended_partition} + {self.iso_info.recommended_filesystem}")

                # Auto-set partition scheme
                self.partition_combo.setCurrentText(self.iso_info.recommended_partition)
                
                # Auto-set filesystem
                self.fs_combo.setCurrentText(self.iso_info.recommended_filesystem)

                # Show info
                info_text = (f"Boot: {self.iso_info.boot_mode.value} | "
                            f"Volume: {self.iso_info.volume_label}")
                self.statusBar().showMessage(info_text, 5000)

            except Exception as e:
                writer_logger.warning(f"Failed to analyze ISO: {e}")
                self.iso_info = None

    def start_write(self):
        """Start the ISO write process."""
        writer_logger.info("User clicked START button")
        
        if not hasattr(self, 'iso_path') or not self.iso_path:
            QMessageBox.warning(self, "Warning", "Please select an ISO image first.")
            return

        if not self.devices:
            QMessageBox.warning(self, "Warning", "No USB device selected.")
            return

        device_index = self.device_combo.currentIndex()
        if device_index < 0 or device_index >= len(self.devices):
            QMessageBox.warning(self, "Warning", "Invalid device selection.")
            return

        device = self.devices[device_index]
        writer_logger.info(f"Selected device: {device.path} ({device.vendor} {device.model})")
        writer_logger.info(f"Selected ISO: {self.iso_path}")

        # NEW: Validate device safety before write
        validator = DeviceValidator()
        is_safe, warnings = validator.is_safe_to_write(device.path)
        
        if not is_safe:
            # Device is blocked
            warning_text = "⚠️ CANNOT WRITE TO THIS DEVICE!\n\n"
            warning_text += f"Device: {device.path}\n"
            warning_text += f"Reasons:\n"
            for warning in warnings:
                warning_text += f"  • {warning}\n"
            warning_text += "\nThis device may be your system disk or contain important data."
            
            QMessageBox.critical(self, "Device Blocked", warning_text)
            return
        
        if warnings:
            # Device has cautions
            warning_text = "⚠️ CAUTION - Please verify:\n\n"
            warning_text += f"Device: {device.path} ({device.model})\n"
            warning_text += f"Size: {device.size_human}\n\n"
            warning_text += "Warnings:\n"
            for warning in warnings:
                warning_text += f"  • {warning}\n"
            warning_text += "\nAre you sure you want to continue?"
            
            reply = QMessageBox.warning(
                self, "Device Warning", warning_text,
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            
            if reply != QMessageBox.Yes:
                return

        # Check if device is writable
        if not os.access(device.path, os.W_OK):
            # Device not writable - will need pkexec
            writer_logger.info(f"Device {device.path} requires elevated privileges")
            # Continue anyway - pkexec will handle it
        
        # Safety check: verify device is actually removable
        if not device.removable:
            QMessageBox.critical(
                self,
                "Safety Error",
                f"Device {device.path} is not marked as removable.\n"
                "Writing to non-removable devices is not allowed for safety."
            )
            return
        
        # Safety check: verify device size is reasonable for USB
        if device.size_gb < 0.12:  # Less than 128MB
            QMessageBox.critical(
                self,
                "Safety Error",
                f"Device {device.path} is too small ({device.size_human}).\n"
                "Minimum USB size is 128MB."
            )
            return
        
        if device.size_gb > 2000:  # More than 2TB
            QMessageBox.critical(
                self,
                "Safety Error",
                f"Device {device.path} is too large ({device.size_human}).\n"
                "Maximum USB size is 2TB. This may be an internal drive."
            )
            return

        # Check if device is mounted
        if is_device_mounted(device.path):
            reply = QMessageBox.question(
                self,
                "Device Mounted",
                f"The device {device.path} appears to be mounted.\n"
                "Unmount it before proceeding?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            if reply == QMessageBox.Yes:
                unmount_device(device.path)
            else:
                return

        # Enhanced confirmation dialog with detailed device info
        confirm_text = (
            f"WARNING: ALL DATA ON THE FOLLOWING DEVICE WILL BE DESTROYED!\n\n"
            f"Device: {device.path}\n"
            f"Model: {device.vendor} {device.model}\n"
            f"Size: {device.size_human}\n"
            f"Transport: USB (removable)\n\n"
            f"ISO: {os.path.basename(self.iso_path)}\n"
            f"Size: {os.path.getsize(self.iso_path) / (1024*1024):.0f} MB\n\n"
            f"Partition scheme: {self.partition_combo.currentText()}\n"
            f"File system: {self.fs_combo.currentText()}\n\n"
            f"This action CANNOT be undone!\n"
            f"Type the device name ({device.name}) to confirm:"
        )
        
        # Use input dialog for extra safety
        from PySide6.QtWidgets import QInputDialog
        device_name, ok = QInputDialog.getText(
            self,
            "Confirm Device",
            confirm_text,
            QLineEdit.Normal,
            ""
        )
        
        if not ok or device_name != device.name:
            if device_name != device.name:
                QMessageBox.warning(
                    self,
                    "Confirmation Failed",
                    f"Device name mismatch.\n"
                    f"Expected: {device.name}\n"
                    f"Got: {device_name}\n\n"
                    "Write cancelled for safety."
                )
            return

        # Check if ISO info is available
        if not hasattr(self, 'iso_info') or self.iso_info is None:
            # Try to analyze ISO
            try:
                self.iso_info = analyze_iso(self.iso_path)
            except Exception as e:
                writer_logger.warning(f"Could not analyze ISO: {e}")
                self.iso_info = None

        # Start writing
        self.start_btn.setEnabled(False)
        self.start_btn.setText("Writing...")
        self.status_label.setText("Starting write...")
        self.progress_bar.setValue(0)
        self.write_start_time = time.time()  # Record start time

        self.write_worker = WriteWorker(
            self.writer, 
            self.iso_path, 
            device.path, 
            self.iso_info if self.iso_info else ISOInfo(
                path=self.iso_path,
                size=os.path.getsize(self.iso_path),
                size_human="Unknown",
                boot_mode=BootMode.UNKNOWN,
                has_efi=False,
                has_bios=False,
                is_hybrid=False,
                volume_label="Unknown",
                file_system="Unknown",
                recommended_partition="MBR",
                recommended_filesystem="FAT32"
            )
        )
        self.write_worker.progress_updated.connect(self.on_progress)
        self.write_worker.write_finished.connect(self.on_write_finished)
        self.write_worker.start()

    def on_progress(self, progress: WriteProgress):
        """Handle progress updates from writer."""
        self.progress_bar.setValue(int(progress.percentage))

        speed_mb = progress.speed / (1024 * 1024)
        
        # Build status message
        status_parts = []
        
        if progress.retry_count > 0:
            status_parts.append(f"Retry {progress.retry_count}/{progress.max_retries}")
        
        if progress.message:
            status_parts.append(progress.message)
        
        if speed_mb > 0:
            status_parts.append(f"{speed_mb:.1f} MB/s")
        
        if progress.eta_seconds > 0:
            eta_min = int(progress.eta_seconds // 60)
            eta_sec = int(progress.eta_seconds % 60)
            status_parts.append(f"ETA: {eta_min}:{eta_sec:02d}")
        
        status_text = " - ".join(status_parts) if status_parts else "Ready"
        self.status_label.setText(status_text)

    def on_write_finished(self, success: bool, message: str):
        """Handle write completion."""
        self.start_btn.setEnabled(True)
        self.start_btn.setText("START")

        # Record statistics
        duration = time.time() - self.write_start_time if self.write_start_time else 0.0
        
        device_index = self.device_combo.currentIndex()
        device = self.devices[device_index] if device_index >= 0 and device_index < len(self.devices) else None
        
        record = WriteRecord(
            timestamp=datetime.now().isoformat(),
            iso_path=getattr(self, 'iso_path', 'Unknown'),
            iso_name=os.path.basename(getattr(self, 'iso_path', 'Unknown')),
            device_path=device.path if device else "Unknown",
            device_model=f"{device.vendor} {device.model}" if device else "Unknown",
            device_size_mb=device.size_mb if device else 0.0,
            partition_scheme=self.partition_combo.currentText(),
            file_system=self.fs_combo.currentText(),
            boot_mode=self.iso_info.boot_mode.value if self.iso_info else "Unknown",
            success=success,
            duration_seconds=round(duration, 2),
            error_message="" if success else message
        )
        self.stats_manager.add_record(record)

        if success:
            self.status_label.setText("✓ Write completed successfully")
            self.progress_bar.setValue(100)
            writer_logger.info("Write operation completed successfully")
            self.sound_manager.play_write_complete()
            QMessageBox.information(self, "Success", message)
            self.show_notification("Lifus", "Write completed successfully!")
        else:
            self.status_label.setText("✗ Write failed")
            writer_logger.error(f"Write operation failed: {message}")
            self.sound_manager.play_write_failed()
            QMessageBox.critical(
                self, 
                "Error", 
                f"{message}\n\nCheck log file for details:\n{self.log_file_path}"
            )
            self.show_notification("Lifus", "Write failed!", critical=True)

    def show_notification(self, title: str, message: str, critical: bool = False):
        """Show system notification."""
        try:
            icon = "dialog-error" if critical else "dialog-information"
            subprocess.run(
                ["notify-send", "-u", "normal", "-i", icon, title, message],
                capture_output=True,
                timeout=5
            )
        except Exception as e:
            writer_logger.warning(f"Failed to show notification: {e}")

    def closeEvent(self, event):
        """Handle window close."""
        if self.writer.is_running():
            reply = QMessageBox.question(
                self,
                "Confirm Exit",
                "A write operation is in progress.\n"
                "Are you sure you want to cancel and exit?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.writer.cancel()
                if self.tray_icon:
                    self.tray_icon.hide()
                event.accept()
            else:
                event.ignore()
        else:
            # Minimize to tray instead of closing
            if self.tray_icon and self.tray_icon.tray_icon:
                self.hide()
                self.tray_icon.show_message(
                    "Lifus",
                    "Lifus is running in the system tray.\nDouble-click to restore."
                )
                event.ignore()
            else:
                if self.tray_icon:
                    self.tray_icon.hide()
                event.accept()

    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter event."""
        if event.mimeData().hasUrls():
            # Check if any of the dropped files is an ISO
            for url in event.mimeData().urls():
                if url.toLocalFile().endswith('.iso'):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent):
        """Handle drop event."""
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.endswith('.iso'):
                writer_logger.info(f"ISO dropped: {file_path}")
                self.iso_path = file_path
                self.iso_path_label.setText(os.path.basename(file_path))
                self.iso_path_label.setStyleSheet("color: black;")
                self.iso_path_label.setToolTip(file_path)

                # Analyze ISO
                try:
                    self.iso_info = analyze_iso(file_path)
                    self.partition_combo.setCurrentText(self.iso_info.recommended_partition)
                    self.fs_combo.setCurrentText(self.iso_info.recommended_filesystem)

                    info_text = (f"ISO dropped: {self.iso_info.boot_mode.value} | "
                                f"Volume: {self.iso_info.volume_label}")
                    self.statusBar().showMessage(info_text, 5000)
                except Exception as e:
                    writer_logger.warning(f"Failed to analyze ISO: {e}")

                break

    def show_iso_preview(self):
        """Show ISO preview dialog."""
        if not hasattr(self, 'iso_path') or not self.iso_path:
            QMessageBox.warning(self, "Warning", "Please select an ISO image first.")
            return
        
        dialog = ISOPreviewDialog(self.iso_path, self)
        dialog.exec()

    def show_device_health(self):
        """Show device health dialog."""
        if not self.devices:
            QMessageBox.warning(self, "Warning", "No device selected.")
            return
        
        device_index = self.device_combo.currentIndex()
        if device_index < 0 or device_index >= len(self.devices):
            return
        
        device = self.devices[device_index]
        dialog = DeviceHealthDialog(device.path, self)
        dialog.exec()

    def show_statistics(self):
        """Show statistics dialog."""
        dialog = StatisticsDialog(self.stats_manager, self)
        dialog.exec()

    def show_download_dialog(self):
        """Show download dialog."""
        dialog = DownloadDialog(self)
        dialog.exec()

    def init_tray(self):
        """Initialize system tray icon."""
        self.tray_icon = TrayIcon(self)
        self.tray_icon.show_window.connect(self.show_from_tray)
        self.tray_icon.quit_app.connect(self.close)
    
    def show_from_tray(self):
        """Show window from tray."""
        self.show()
        self.raise_()
        self.activateWindow()
    
    def check_for_updates(self):
        """Check for application updates."""
        dialog = UpdateDialog(self)
        dialog.exec()
    
    def show_wizard(self):
        """Show setup wizard."""
        dialog = SetupWizard(self.devices, self)
        dialog.write_started.connect(self.on_wizard_finished)
        dialog.exec()
    
    def show_multiboot_dialog(self):
        """Show advanced multi-boot USB dialog."""
        dialog = AdvancedMultiBootDialog(self.devices, self)
        dialog.exec()
    
    def show_dependencies_dialog(self):
        """Show dependencies dialog."""
        dialog = DependenciesDialog(self)
        dialog.exec()
    
    def on_wizard_finished(self, settings: dict):
        """Handle wizard completion."""
        # Apply settings from wizard
        device_index = settings.get("device_index", 0)
        iso_path = settings.get("iso_path", "")
        partition_scheme = settings.get("partition_scheme", "MBR")
        filesystem = settings.get("filesystem", "FAT32")
        
        # Set device
        if 0 <= device_index < len(self.devices):
            self.device_combo.setCurrentIndex(device_index)
        
        # Set ISO
        if iso_path:
            self.iso_path = iso_path
            self.iso_path_label.setText(os.path.basename(iso_path))
            self.iso_path_label.setStyleSheet("color: black;")
        
        # Set partition scheme
        self.partition_combo.setCurrentText(partition_scheme)
        
        # Set filesystem
        self.fs_combo.setCurrentText(filesystem)
        
        # Show confirmation
        QMessageBox.information(
            self,
            "Wizard Complete",
            "Settings applied from wizard.\nClick START to begin writing."
        )
