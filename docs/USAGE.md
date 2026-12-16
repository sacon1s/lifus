# Lifus Documentation

## Installation

### From Source

```bash
# Clone the repository
git clone https://github.com/sacon1s/lifus.git
cd lifus

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run Lifus (GUI)
python run.py

# Run Lifus (CLI)
python -m lifus.cli list
```

### Using Installer

```bash
chmod +x install.sh
./install.sh
```

## Usage

### GUI Mode

```bash
./lifus.sh
# or
venv/bin/python run.py
```

**Note:** Lifus runs as a regular user. When writing to a USB device, pkexec/polkit will prompt for authentication. No need to run the GUI as root.

### CLI Mode

```bash
# List USB devices
python -m lifus.cli list

# Analyze ISO file
python -m lifus.cli analyze ubuntu.iso

# Write ISO to device (pkexec will prompt for authentication)
python -m lifus.cli write ubuntu.iso /dev/sdb

# Write with specific filesystem
python -m lifus.cli write ubuntu.iso /dev/sdb -f NTFS
```

## Features

### Core Features

1. **ISO Writing**
   - Progress tracking with speed and ETA
   - Integrity verification
   - Support for ISO, IMG formats

2. **Auto-Detection**
   - Automatic ISO type detection (BIOS/UEFI/Hybrid)
   - Recommended partition scheme and filesystem

3. **Multi-Boot USB**
   - Multiple ISOs on single USB drive
   - GRUB bootloader with auto-detection
   - Support for Linux and Windows ISOs

4. **Device Health**
   - SMART data monitoring (HDD/SSD)
   - Speed testing (read/write)
   - Secure erase (1, 3, 7 passes)

5. **ISO Preview**
   - Browse ISO contents before writing
   - View boot files and structure

6. **ISO Downloader**
   - Download popular Linux distributions
   - Built-in download manager

7. **Windows ISO Support**
   - WIM file extraction
   - Proper EFI partition creation
   - Boot.wim placement

8. **Bootloader Installation**
   - GRUB (BIOS and UEFI)
   - Syslinux (BIOS)

9. **ISO Compression**
   - gzip, bzip2, xz compression
   - Create ISO from directory

10. **Statistics**
    - Write history tracking
    - Usage statistics
    - Export/import data

### User Interface

#### Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Open ISO file |
| `Ctrl+D` | Download ISO |
| `Ctrl+W` | Write to USB |
| `Ctrl+N` | Setup Wizard |
| `Ctrl+T` | Toggle theme |
| `Ctrl+Q` | Quit |
| `F5` | Refresh devices |

#### Menus

**File Menu**
- Open ISO (Ctrl+O)
- Download ISO (Ctrl+D)
- Write to USB (Ctrl+W)
- Multi-Boot USB
- Quit (Ctrl+Q)

**View Menu**
- Refresh Devices (F5)
- Appearance (theme selection)

**Help Menu**
- Setup Wizard (Ctrl+N)
- Check for Updates
- System Dependencies
- Statistics (Ctrl+S)
- About Lifus

### Themes

Lifus supports 5 color themes:

1. **Dark** - Dark gray with white text
2. **Light** - Light gray with black text
3. **Blue** - Blue accent colors
4. **Green** - Green accent colors
5. **Red** - Red accent colors

Change theme via: **View → Appearance**

### Profiles

Save and load configuration profiles:

- Partition scheme
- Filesystem
- Cluster size
- Theme
- Language
- Notification settings

Profiles are stored in: `~/.config/lifus/profiles/`

## Configuration

### Config File

Location: `~/.config/lifus/config.json`

```json
{
  "theme": "dark",
  "language": "en",
  "last_iso_dir": "/home/user/Downloads",
  "default_filesystem": "FAT32",
  "default_partition_scheme": "MBR"
}
```

### Logs

Location: `lifus.log` (in project directory)

Log levels:
- INFO: Normal operations
- WARNING: Non-critical issues
- ERROR: Errors and failures

## System Requirements

### Minimum Requirements

- **OS:** Linux (any distribution)
- **Python:** 3.8 or higher
- **RAM:** 512 MB
- **Disk:** 100 MB for installation

### Required Dependencies

- `util-linux` (lsblk, dd)
- `coreutils` (cp, sync)
- `parted` (partition management)
- `udisks2` (device mounting)
- `rsync` (file copying)

### Optional Dependencies

- `smartmontools` - SMART device health
- `wimlib` - Windows ISO (WIM) support
- `grub` - GRUB bootloader
- `syslinux` - Syslinux bootloader
- `cdrtools` - ISO creation/analysis
- `exfatprogs` - exFAT filesystem
- `notify-send` - System notifications

### Installation by Distribution

**Ubuntu/Debian:**
```bash
sudo apt install python3-pip python3-venv util-linux coreutils parted udisks2 rsync
sudo apt install smartmontools wimtools grub-pc syslinux cdrkit exfatprogs
```

**Arch Linux:**
```bash
sudo pacman -S python-pip python-virtualenv util-linux coreutils parted udisks2 rsync
sudo pacman -S smartmontools wimlib grub syslinux cdrtools exfatprogs
```

**Fedora:**
```bash
sudo dnf install python3-pip python3-virtualenv util-linux coreutils parted udisks2 rsync
sudo dnf install smartmontools wimlib-tools grub2-pc syslinux cdrkit exfatprogs
```

## Development

### Project Structure

```
lifus/
├── lifus/
│   ├── core/              # Core logic modules
│   │   ├── advanced_writer.py   # ISO writing engine
│   │   ├── animations.py        # UI animations
│   │   ├── bootloader.py        # Bootloader installation
│   │   ├── config.py            # Configuration manager
│   │   ├── dependencies.py      # Package manager integration
│   │   ├── device_health.py     # Health monitoring
│   │   ├── device_manager.py    # USB device detection
│   │   ├── i18n.py              # Internationalization
│   │   ├── iso_analyzer.py      # ISO analysis
│   │   ├── iso_compression.py   # ISO compression
│   │   ├── iso_downloader.py    # ISO downloading
│   │   ├── iso_preview.py       # ISO preview
│   │   ├── multiboot.py         # Multi-boot USB
│   │   ├── profiles.py          # Profile management
│   │   ├── sounds.py            # Sound notifications
│   │   ├── statistics.py        # Usage statistics
│   │   ├── theme.py             # Theme management
│   │   ├── tray.py              # System tray
│   │   ├── updater.py           # Auto-update
│   │   ├── windows_iso.py       # Windows ISO support
│   │   └── writer.py            # Basic ISO writer
│   ├── ui/                # User interface
│   │   ├── dependencies_dialog.py
│   │   ├── device_health_dialog.py
│   │   ├── download_dialog.py
│   │   ├── iso_preview_dialog.py
│   │   ├── main_window.py         # Main application
│   │   ├── multiboot_dialog.py
│   │   ├── statistics_dialog.py
│   │   ├── theme_dialog.py
│   │   ├── update_dialog.py
│   │   └── wizard.py              # Setup wizard
│   ├── cli.py             # Command-line interface
│   ├── main.py            # Application entry point
│   └── __init__.py
├── tests/                 # Unit tests
├── assets/                # Resources
│   └── screenshots/
├── .github/workflows/     # CI/CD
├── CHANGELOG.md           # Version history
├── LICENSE                # GPL-3.0 license
├── PUBLISH.md             # Publishing guide
├── README.md              # Project overview
├── requirements.txt       # Python dependencies
└── pyproject.toml        # Project configuration
```

### Running Tests

```bash
# Install test dependencies
pip install pytest

# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_core.py::TestDeviceManager -v

# Run with coverage
pip install pytest-cov
pytest tests/ --cov=lifus --cov-report=html
```

### Code Style

Lifus follows PEP 8 style guide.

```bash
# Install linter
pip install ruff

# Check code
ruff check lifus/

# Auto-fix
ruff check lifus/ --fix
```

### Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/AmazingFeature`
3. Commit changes: `git commit -m 'Add AmazingFeature'`
4. Push to branch: `git push origin feature/AmazingFeature`
5. Open Pull Request

### Building Documentation

```bash
# Install Sphinx
pip install sphinx sphinx-rtd-theme

# Build docs
cd docs
make html

# Open in browser
xdg-open _build/html/index.html
```

## Troubleshooting

### Common Issues

**"Permission denied" when writing**
- Lifus uses pkexec/polkit for privilege escalation
- When you click START, a polkit dialog will appear asking for authentication
- Enter your user password to authorize the write operation

**"No removable devices found"**
- Solution: Check USB connection, run `lsblk` to verify device is detected

**"SMART not available"**
- Note: USB flash drives don't support SMART. Only HDD/SSD drives support SMART.

**"isoinfo not found"**
- Solution: Install cdrtools: `sudo pacman -S cdrtools` or `sudo apt install cdrkit`

**"wimlib-imagex not found"**
- Solution: Install wimlib: `sudo pacman -S wimlib` or `sudo apt install wimtools`

**Application crashes on close**
- Solution: Update to latest version, check logs in `lifus.log`

### Log Files

Check logs for debugging:

```bash
# View logs
cat lifus.log

# View last 50 lines
tail -50 lifus.log

# Follow logs in real-time
tail -f lifus.log
```

## License

This project is licensed under the GNU General Public License v3.0.

See [LICENSE](LICENSE) for details.

## Support

- **Issues:** https://github.com/sacon1s/lifus/issues
- **Discussions:** https://github.com/sacon1s/lifus/discussions
- **Email:** (add your contact)

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history.
