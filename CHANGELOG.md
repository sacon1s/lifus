# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-16

### Added

#### Core Features
- **Write Verification** - SHA256 hash verification after write
- **Retry Mechanism** - Up to 3 automatic retries on failure
- **Crash Recovery** - Save progress and resume interrupted writes
- **Bad Block Checking** - Test USB for bad sectors before writing
- **No Sudo Required** - Uses pkexec/polkit for privilege escalation

#### User Interface
- **5 Color Themes** - Dark, Light, Blue, Green, Red
- **Sound Notifications** - Audio feedback for events
- **System Tray** - Minimize to tray with notifications
- **Setup Wizard** - Step-by-step guide for new users
- **Device Health Dialog** - SMART, speed test, secure erase, bad blocks

#### Advanced Features
- **Multi-Boot USB** - Multiple ISOs on single drive (Ventoy-style)
- **CLI Interface** - Command-line automation
- **Dependencies Manager** - Auto-detect and install system packages
- **Profile Manager** - Save/load configuration profiles
- **Auto-Update Checker** - Check for new versions

#### Reliability
- **Device Safety** - Only USB removable devices, size limits
- **Enhanced Confirmation** - Type device name to confirm write
- **PrivilegeManager** - pkexec-based privilege escalation
- **Detailed Logging** - Comprehensive error reporting

#### Internationalization
- **5 Languages** - English, Russian, German, French, Spanish

### Fixed
- PySide6 QAction import compatibility
- Device health dialog thread safety
- Download worker cancellation
- Secure erase: removed multi-pass (bad for flash memory)

### Security
- **Safety Checks** - RM=1 flag, USB transport, size limits (128MB-2TB)
- **No Root GUI** - Application runs as regular user
- **Polkit Integration** - Proper privilege escalation via pkexec

## [0.1.0] - 2026-12-15

### Added
- Initial release
- ISO writing with progress tracking
- Auto-detection of ISO type (BIOS/UEFI/Hybrid)
- Drag & Drop ISO support
- Dark/Light themes
- Device health monitoring
- ISO preview and download
- Windows ISO support
- EFI bootloader installation
- Usage statistics
- GitHub Actions CI
