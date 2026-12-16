# Lifus

Linux Bootable USB Creator

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![Qt](https://img.shields.io/badge/Qt-6.5+-green)
![License](https://img.shields.io/badge/License-GPLv3-orange)

## Screenshots

![Lifus Interface](assets/screenshots/01-main-dark.png)

## Features

**Core**
- Fast ISO writing with real-time progress tracking
- Automatic ISO type detection (BIOS/UEFI/Hybrid)
- Drag & Drop ISO support
- Dark/Light themes with persistence

**Advanced**
- Device health monitoring (SMART, Speed Test, Secure Erase)
- ISO preview and download
- Windows ISO (WIM) support
- Multi-boot USB (multiple ISOs on one drive)
- CLI interface for automation
- 5 color themes
- 5 languages (EN, RU, DE, FR, ES)

## Quick Start

```bash
git clone https://github.com/sacon1s/lifus.git
cd lifus
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
sudo python run.py
```

## Requirements

- Python 3.8+
- util-linux, parted, udisks2, rsync

## Documentation

See docs/USAGE.md for detailed instructions.

## License

GPL-3.0 - see LICENSE file.
