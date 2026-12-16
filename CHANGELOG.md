# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.1] - 2026-12-16

### Fixed
- **Unified MultiBoot dialog style** - now matches main window styling
- **Removed custom colors** from MultiBoot UI (no more blue/green buttons)
- **Consistent QGroupBox layout** across all dialogs

### Security
- **Device safety validation** - blocks system disks and OS-containing devices
- **Enhanced write protection** - warns about mounted devices
- **Guaranteed process cancellation** - SIGTERM → SIGKILL on cancel

## [0.3.0] - 2026-12-16

### Major Release - Rufus-Level Reliability

#### Reliability Features
- **SHA256 Verification** - Full hash verification after write
- **Retry Mechanism** - Up to 3 automatic retries on failure
- **Crash Recovery** - Save progress and resume interrupted writes
- **Bad Block Checking** - Test USB for bad sectors before writing
- **Write Protection Detection** - Detect read-only USB drives

#### Security Improvements
- **No Sudo Required** - Uses pkexec/polkit for privilege escalation
- **PrivilegeManager** - Centralized privilege management
- **Device Safety** - Only USB removable devices (RM=1 flag)
- **Size Limits** - 128MB to 2TB range
- **Transport Check** - USB transport only
- **Enhanced Confirmation** - Type device name to confirm

#### User Interface
- **5 Color Themes** - Dark, Light, Blue, Green, Red
- **Sound Notifications** - Audio feedback for events
- **System Tray** - Minimize to tray with notifications
- **Setup Wizard** - Step-by-step guide
- **Bad Block Dialog** - Test device health

#### Advanced Features
- **Multi-Boot USB** - Multiple ISOs on single drive
- **CLI Interface** - Command-line automation
- **Dependencies Manager** - Auto-detect and install packages
- **Profile Manager** - Save/load configurations
- **Auto-Update Checker** - Check for new versions

#### Internationalization
- **5 Languages** - English, Russian, German, French, Spanish

### Fixed
- Secure erase: removed multi-pass (bad for flash memory)
- PySide6 compatibility issues
- Thread safety in dialogs

## [0.2.0] - 2026-12-16

### Added
- System tray integration
- Setup wizard
- Auto-update checker
- Animations
- Theme dialog
- Multi-boot USB creator
- CLI interface
- Dependencies manager
- Unit tests (16 tests)
- Documentation

## [0.1.0] - 2026-12-15

### Added
- Initial release
- ISO writing with progress
- Device health monitoring
- Dark/Light themes
- Statistics tracking
