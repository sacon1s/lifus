# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-16

### Added
- **System Tray Integration** - Minimize to system tray with double-click to restore
- **Setup Wizard** - Step-by-step guide for new users (Ctrl+N)
- **Auto-Update Checker** - Check for new versions (Help → Check for Updates)
- **Keyboard Shortcuts** - Full keyboard navigation support
  - Ctrl+O: Open ISO
  - Ctrl+D: Download ISO
  - Ctrl+W: Write to USB
  - Ctrl+N: Setup Wizard
  - Ctrl+T: Toggle theme
  - Ctrl+Q: Quit
  - F5: Refresh devices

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
