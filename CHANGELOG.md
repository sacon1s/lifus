# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-16

### Added

#### Phase 1: Critical Improvements
- **System Tray Integration** - Minimize to system tray with double-click to restore
- **Setup Wizard** - Step-by-step guide for new users (Ctrl+N)
- **Auto-Update Checker** - Check for new versions (Help -> Check for Updates)
- **Keyboard Shortcuts** - Full keyboard navigation support

#### Phase 2: UX and Visual
- **Animations** - Smooth transitions and UI effects
- **Sound Notifications** - Audio feedback for events (complete, failed, error)
- **5 Color Themes** - Dark, Light, Blue, Green, Red with live preview
- **Profile Manager** - Export/import user settings and configurations
- **Theme Dialog** - Centralized appearance settings

#### Phase 3: Advanced Features
- **Multi-Boot USB Creator** - Ventoy-style multiple ISOs on single USB
  - GRUB bootloader with auto-detection
  - Support for Linux and Windows ISOs
  - Progress tracking during creation
- **CLI Interface** - Command-line automation
  - `list` - Show USB devices
  - `analyze` - Analyze ISO files
  - `write` - Write ISO to device
- **Dependencies Manager** - System package integration
  - Auto-detect package manager (pacman, apt, dnf)
  - Check required/optional dependencies
  - Install missing packages via GUI

#### Phase 4: Quality and Localization
- **Unit Tests** - 16 comprehensive tests for core modules
  - Device manager, ISO analyzer, theme manager
  - Config manager, profile manager, multi-boot creator
  - Sound manager, dependency installer, CLI parser
- **Documentation** - Comprehensive usage guide
  - Installation instructions
  - Feature documentation
  - Troubleshooting guide
  - Development guide
- **Internationalization** - 5 languages
  - English (EN)
  - Russian (RU)
  - German (DE)
  - French (FR)
  - Spanish (ES)

#### Safety Improvements
- **Device Validation** - Only process removable USB devices
- **Size Limits** - Skip devices < 128MB or > 2TB
- **Transport Check** - Only accept USB transport type
- **Enhanced Confirmation** - Require device name typing to confirm write
- **Detailed Device Info** - Show vendor, model, size before write

### Fixed
- PySide6 QAction import compatibility
- Device health dialog thread safety
- Download worker cancellation

## [0.1.0] - 2026-12-15

### Added
- Initial release
- ISO writing with progress tracking
- Auto-detection of ISO type (BIOS/UEFI/Hybrid)
- Drag & Drop ISO support
- Dark/Light themes with persistence
- Device health monitoring (SMART, Speed Test, Secure Erase)
- ISO preview and download
- Windows ISO (WIM) support
- EFI bootloader installation (GRUB, Syslinux)
- Usage statistics tracking
- Multi-language support (EN, RU)
- System notifications
- Configuration persistence
- GitHub Actions CI
