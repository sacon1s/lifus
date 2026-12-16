"""
Package manager integration for Lifus.
Installs required system dependencies.
"""

import subprocess
import logging
from enum import Enum
from typing import Optional, List

logger = logging.getLogger(__name__)


class PackageManagers(Enum):
    """Supported package managers."""
    PACMAN = "pacman"
    APT = "apt"
    DNF = "dnf"
    YUM = "yum"
    ZYPPER = "zypper"
    PARU = "paru"
    YAY = "yay"


class DependencyInstaller:
    """Installs system dependencies."""
    
    # Required dependencies
    REQUIRED_PACKAGES = {
        'pacman': ['util-linux', 'coreutils', 'parted', 'udisks2', 'rsync'],
        'apt': ['util-linux', 'coreutils', 'parted', 'udisks2', 'rsync'],
        'dnf': ['util-linux', 'coreutils', 'parted', 'udisks2', 'rsync'],
    }
    
    # Optional dependencies
    OPTIONAL_PACKAGES = {
        'pacman': {
            'smartmontools': 'SMART device health data',
            'wimlib': 'Windows ISO (WIM) support',
            'grub': 'GRUB bootloader installation',
            'syslinux': 'Syslinux bootloader installation',
            'cdrtools': 'ISO creation and analysis',
            'exfatprogs': 'exFAT filesystem support',
        },
        'apt': {
            'smartmontools': 'SMART device health data',
            'wimtools': 'Windows ISO (WIM) support',
            'grub-pc': 'GRUB bootloader installation',
            'syslinux': 'Syslinux bootloader installation',
            'cdrkit': 'ISO creation and analysis',
            'exfatprogs': 'exFAT filesystem support',
        },
    }
    
    def __init__(self):
        self.package_manager = self._detect_package_manager()
    
    def _detect_package_manager(self) -> Optional[PackageManagers]:
        """Detect installed package manager."""
        managers = [
            PackageManagers.PARU,
            PackageManagers.YAY,
            PackageManagers.PACMAN,
            PackageManagers.APT,
            PackageManagers.DNF,
            PackageManagers.YUM,
            PackageManagers.ZYPPER,
        ]
        
        for manager in managers:
            result = subprocess.run(
                ["which", manager.value],
                capture_output=True
            )
            if result.returncode == 0:
                return manager
        
        return None
    
    def install_required(self, use_sudo: bool = True) -> bool:
        """Install required dependencies."""
        if not self.package_manager:
            logger.error("No supported package manager found")
            return False
        
        packages = self.REQUIRED_PACKAGES.get(self.package_manager.value, [])
        
        if not packages:
            logger.warning(f"No required packages defined for {self.package_manager.value}")
            return True
        
        return self._install_packages(packages, use_sudo)
    
    def install_optional(self, package_name: str, use_sudo: bool = True) -> bool:
        """Install optional dependency."""
        return self._install_packages([package_name], use_sudo)
    
    def check_dependencies(self) -> dict:
        """Check which dependencies are installed."""
        status = {
            'required': {},
            'optional': {}
        }
        
        # Check required
        packages = self.REQUIRED_PACKAGES.get(self.package_manager.value if self.package_manager else '', [])
        for package in packages:
            status['required'][package] = self._is_installed(package)
        
        # Check optional
        optional = self.OPTIONAL_PACKAGES.get(self.package_manager.value if self.package_manager else '', {})
        for package, description in optional.items():
            status['optional'][package] = {
                'installed': self._is_installed(package),
                'description': description
            }
        
        return status
    
    def _is_installed(self, package: str) -> bool:
        """Check if package is installed."""
        if self.package_manager in [PackageManagers.PACMAN, PackageManagers.PARU, PackageManagers.YAY]:
            result = subprocess.run(
                ["pacman", "-Q", package],
                capture_output=True
            )
            return result.returncode == 0
        
        elif self.package_manager == PackageManagers.APT:
            result = subprocess.run(
                ["dpkg", "-l", package],
                capture_output=True
            )
            return result.returncode == 0
        
        return False
    
    def _install_packages(self, packages: List[str], use_sudo: bool = True) -> bool:
        """Install packages using package manager."""
        if not self.package_manager:
            return False
        
        # Build command
        if self.package_manager in [PackageManagers.PACMAN, PackageManagers.PARU, PackageManagers.YAY]:
            cmd = [self.package_manager.value, "-S", "--noconfirm"] + packages
        elif self.package_manager == PackageManagers.APT:
            cmd = ["apt", "install", "-y"] + packages
        elif self.package_manager == PackageManagers.DNF:
            cmd = ["dnf", "install", "-y"] + packages
        else:
            logger.error(f"Unsupported package manager: {self.package_manager}")
            return False
        
        # Add sudo if needed
        if use_sudo:
            cmd = ["sudo"] + cmd
        
        try:
            logger.info(f"Installing packages: {', '.join(packages)}")
            result = subprocess.run(cmd, timeout=300)
            
            if result.returncode == 0:
                logger.info("Packages installed successfully")
                return True
            else:
                logger.error("Failed to install packages")
                return False
                
        except Exception as e:
            logger.error(f"Installation failed: {e}")
            return False
    
    def get_install_command(self, packages: List[str]) -> str:
        """Get install command as string."""
        if not self.package_manager:
            return ""
        
        if self.package_manager in [PackageManagers.PACMAN, PackageManagers.PARU, PackageManagers.YAY]:
            return f"sudo pacman -S {' '.join(packages)}"
        elif self.package_manager == PackageManagers.APT:
            return f"sudo apt install {' '.join(packages)}"
        elif self.package_manager == PackageManagers.DNF:
            return f"sudo dnf install {' '.join(packages)}"
        
        return ""
