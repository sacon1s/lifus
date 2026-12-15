# Lifus

**Linux Bootable USB Creator** — A native port of Rufus for Linux

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![Qt](https://img.shields.io/badge/Qt-6.5+-green)
![License](https://img.shields.io/badge/License-GPLv3-orange)
![Platform](https://img.shields.io/badge/Platform-Linux-lightgrey)

## 📸 Screenshots

### Dark Theme
![Lifus Dark Theme](assets/screenshots/01-main-dark.png)

*More screenshots coming soon...*

## ✨ Features

### Core Functionality
- 🚀 **Fast ISO Writing** — Write ISO/IMG images to USB drives with progress tracking
- 🎯 **Auto-Detection** — Automatically detects ISO type (BIOS/UEFI/Hybrid) and recommends optimal settings
- 📊 **Real-time Progress** — Speed, ETA, and progress bar during write operations
- ✅ **Integrity Verification** — Verifies write completion and file consistency
- 🔄 **Drag & Drop** — Simply drag ISO files into the window

### Advanced Features
- 💾 **Device Health Monitoring** — SMART data, speed tests, and secure erase options
- 👁️ **ISO Preview** — Browse ISO contents before writing
- 📥 **ISO Downloader** — Download popular Linux distributions directly (Ubuntu, Fedora, Debian, Arch, etc.)
- 🪟 **Windows ISO Support** — Full support for Windows installation media (WIM files)
- 🔧 **Bootloader Installation** — Install GRUB and Syslinux bootloaders
- 🗜️ **ISO Compression** — Compress ISO images (gzip, bzip2, xz)
- 📈 **Usage Statistics** — Track your write history and statistics

### User Experience
- 🎨 **Dark/Light Themes** — Beautiful themes with persistence
- 🌍 **Multi-language** — English and Russian support
- 🔔 **System Notifications** — Get notified when writes complete
- ⌨️ **Keyboard Shortcuts** — Full keyboard navigation support
- 💾 **Configuration Persistence** — Settings saved between sessions

## 🖼️ Interface

![Main Interface](assets/screenshots/01-main-dark.png)

The clean, intuitive interface makes creating bootable USB drives simple:
- **Device Selection** — Automatically detects USB drives
- **Boot Selection** — Choose your ISO image
- **Partition Scheme** — MBR or GPT (auto-detected)
- **Format Options** — FAT32, NTFS, exFAT, or ext4

## 🚀 Quick Start

### Installation

**From Source:**
```bash
# Clone the repository
git clone https://github.com/sacon1s/lifus.git
cd lifus

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run Lifus
python run.py
```

**Using Installer:**
```bash
chmod +x install.sh
./install.sh
```

### Usage

**Run with GUI:**
```bash
sudo ./lifus.sh
# or
sudo venv/bin/python run.py
```

**Why sudo?** Writing to USB devices requires root privileges.

### Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Open ISO file |
| `Ctrl+D` | Download ISO |
| `Ctrl+W` | Write to USB |
| `Ctrl+T` | Toggle theme |
| `Ctrl+Q` | Quit |
| `F5` | Refresh devices |

## 📋 Requirements

### System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt install python3-pip python3-venv util-linux coreutils parted udisks2 rsync
```

**Arch Linux:**
```bash
sudo pacman -S python-pip python-virtualenv util-linux coreutils parted udisks2 rsync
```

**Fedora:**
```bash
sudo dnf install python3-pip python3-virtualenv util-linux coreutils parted udisks2 rsync
```

### Optional Dependencies

- `smartmontools` — For SMART device health data
- `wimlib` — For Windows ISO (WIM) support
- `grub` — For GRUB bootloader installation
- `syslinux` — For Syslinux bootloader installation
- `cdrtools` — For ISO creation and analysis
- `notify-send` — For system notifications (usually pre-installed)

## 🎯 Supported Distributions

Lifus works with any bootable ISO, including:

- 🐧 **Linux:** Ubuntu, Fedora, Debian, Arch Linux, Linux Mint, Kali Linux, etc.
- 🪟 **Windows:** Windows 10/11 installation media
- 🔧 **Utilities:** GParted, Clonezilla, Memtest86+, etc.

## 📊 Device Health

Monitor your USB drive health:

- **SMART Data** — Check drive health (for HDD/SSD)
- **Speed Test** — Measure read/write speeds
- **Secure Erase** — Permanently erase data (1, 3, or 7 passes)

## 🛠️ Development

### Project Structure

```
lifus/
├── lifus/
│   ├── core/              # Core logic modules
│   │   ├── device_manager.py    # USB device detection
│   │   ├── advanced_writer.py   # ISO writing engine
│   │   ├── iso_analyzer.py      # ISO analysis
│   │   ├── device_health.py     # Health monitoring
│   │   ├── windows_iso.py       # Windows ISO support
│   │   ├── bootloader.py        # Bootloader installation
│   │   ├── iso_compression.py   # ISO compression
│   │   ├── iso_downloader.py    # ISO downloading
│   │   ├── statistics.py        # Usage statistics
│   │   ├── theme.py             # Theme management
│   │   ├── i18n.py              # Internationalization
│   │   └── config.py            # Configuration
│   ├── ui/                # User interface
│   │   ├── main_window.py         # Main application window
│   │   ├── device_health_dialog.py
│   │   ├── iso_preview_dialog.py
│   │   ├── statistics_dialog.py
│   │   └── download_dialog.py
│   └── main.py            # Application entry point
├── assets/                # Resources and screenshots
├── tests/                 # Unit tests
├── requirements.txt       # Python dependencies
├── pyproject.toml        # Project configuration
└── README.md             # This file
```

### Running Tests

```bash
# Install test dependencies
pip install pytest ruff

# Run tests
pytest

# Lint code
ruff check lifus/
```

### Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the GNU General Public License v3.0 - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Rufus](https://rufus.ie/) — The original Windows tool that inspired this project
- [Qt](https://www.qt.io/) — Cross-platform application framework
- [PySide6](https://doc.qt.io/qtforpython-6/) — Python bindings for Qt

## 📧 Contact

- **GitHub:** [@sacon1s](https://github.com/sacon1s)
- **Repository:** [https://github.com/sacon1s/lifus](https://github.com/sacon1s/lifus)

---

**Made with ❤️ for the Linux community**
