# Lifus

Linux Bootable USB Creator

**Status: Experimental (v0.x)**

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![Qt](https://img.shields.io/badge/Qt-6.5+-green)
![License](https://img.shields.io/badge/License-GPLv3-orange)

## What is Lifus?

Lifus writes ISO images to USB drives to create bootable media. That's it.

## Tested ISOs

| ISO | Writes | Boots UEFI | Boots BIOS | Notes |
|-----|--------|------------|------------|-------|
| Ubuntu 24.04 | Yes | Yes | Yes | Hybrid ISO |
| Arch Linux 2026.12 | Yes | Yes | Yes | Hybrid ISO |
| Fedora 40 | Yes | Yes | Yes | Hybrid ISO |
| Windows 11 | Partial | Untested | Untested | Experimental |
| Debian 12 | Yes | Yes | Yes | Hybrid ISO |

**Experimental** means: tested on a few ISOs, may not work with all images.

## What Doesn't Work

- **Windows ISO > 4GB** - FAT32 limitation, needs split WIM support
- **SMART on USB flash drives** - most USB drives don't report SMART data
- **Secure erase 3/7 passes** - removed, bad for flash memory wear
- **Hybrid ISOs with non-standard layout** - may fail to boot
- **ISO larger than USB drive** - will fail mid-write

## Quick Start

```bash
git clone https://github.com/sacon1s/lifus.git
cd lifus
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run.py
```

**Note:** Writing to USB requires root privileges. The app will prompt for sudo when needed. Future versions will use polkit/udisks2 to avoid running the entire GUI as root.

## Requirements

- Python 3.8+
- util-linux (lsblk, dd)
- parted (partition management)
- udisks2 (device mounting)
- rsync (file copying)

## Safety

Lifus only shows devices marked as **removable** by the system. It filters by:
- `RM=1` flag from lsblk (removable bit)
- Transport type: only USB
- Size limits: 128MB - 2TB

Before writing, you must type the device name to confirm. This prevents accidental writes to the wrong disk.

## Features

**Core (works):**
- Write ISO to USB with progress tracking
- Auto-detect partition scheme (MBR/GPT)
- Drag & Drop ISO
- Dark/Light themes

**Experimental:**
- Multi-boot USB (multiple ISOs)
- Windows ISO support
- ISO preview
- Device health (SMART for HDD/SSD only)

**Nice to have:**
- CLI interface
- ISO downloader
- 5 color themes
- 5 languages

## Documentation

See [docs/USAGE.md](docs/USAGE.md) for detailed instructions.

## Reporting Bugs

If something breaks:
1. Check `lifus.log` in the project directory
2. Open an issue at https://github.com/sacon1s/lifus/issues
3. Attach the log file

## License

GPL-3.0
