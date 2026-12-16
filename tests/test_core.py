"""
Tests for Lifus core modules.
"""

import os
import sys
import pytest
import tempfile
import shutil

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestDeviceManager:
    """Test device manager functionality."""
    
    def test_list_removable_devices(self):
        """Test listing removable devices."""
        from lifus.core.device_manager import list_removable_devices
        
        devices = list_removable_devices()
        
        # Should return a list (may be empty in test environment)
        assert isinstance(devices, list)
        
        # If devices found, check structure
        if devices:
            device = devices[0]
            assert hasattr(device, 'path')
            assert hasattr(device, 'name')
            assert hasattr(device, 'model')
            assert hasattr(device, 'size')
            assert hasattr(device, 'removable')
    
    def test_human_readable_size(self):
        """Test human-readable size conversion."""
        from lifus.core.device_manager import _human_readable_size
        
        assert _human_readable_size(500) == "500 B"
        assert _human_readable_size(1024) == "1.0 KB"
        assert _human_readable_size(1024 * 1024) == "1.0 MB"
        assert _human_readable_size(1024 * 1024 * 1024) == "1.00 GB"


class TestISOAnalyzer:
    """Test ISO analyzer functionality."""
    
    def test_analyze_nonexistent_iso(self):
        """Test analyzing non-existent ISO."""
        from lifus.core.iso_analyzer import analyze_iso
        
        with pytest.raises(FileNotFoundError):
            analyze_iso("/nonexistent/path.iso")
    
    def test_analyze_iso_structure(self):
        """Test ISO analysis returns correct structure."""
        from lifus.core.iso_analyzer import ISOInfo, BootMode
        
        # Create mock ISO info
        info = ISOInfo(
            path="/test.iso",
            size=1024 * 1024 * 100,
            size_human="100.0 MB",
            boot_mode=BootMode.HYBRID,
            has_efi=True,
            has_bios=True,
            is_hybrid=True,
            volume_label="TEST",
            file_system="ISO9660",
            recommended_partition="GPT",
            recommended_filesystem="FAT32"
        )
        
        assert info.path == "/test.iso"
        assert info.size == 1024 * 1024 * 100
        assert info.boot_mode == BootMode.HYBRID
        assert info.has_efi is True
        assert info.has_bios is True
        assert info.is_hybrid is True
        assert info.recommended_partition == "GPT"


class TestThemeManager:
    """Test theme manager functionality."""
    
    def test_available_themes(self):
        """Test available themes list."""
        from lifus.core.theme import ThemeManager
        
        assert ThemeManager.DARK_THEME in ThemeManager.AVAILABLE_THEMES
        assert ThemeManager.LIGHT_THEME in ThemeManager.AVAILABLE_THEMES
        assert ThemeManager.BLUE_THEME in ThemeManager.AVAILABLE_THEMES
        assert ThemeManager.GREEN_THEME in ThemeManager.AVAILABLE_THEMES
        assert ThemeManager.RED_THEME in ThemeManager.AVAILABLE_THEMES
    
    def test_theme_count(self):
        """Test number of available themes."""
        from lifus.core.theme import ThemeManager
        
        assert len(ThemeManager.AVAILABLE_THEMES) == 5


class TestConfigManager:
    """Test configuration manager."""
    
    def test_config_creation(self):
        """Test config file creation."""
        from lifus.core.config import ConfigManager
        
        # Use temporary directory for testing
        with tempfile.TemporaryDirectory() as tmpdir:
            config_file = os.path.join(tmpdir, "test_config.json")
            config = ConfigManager(config_file)
            
            # Check default values
            assert config.get_theme() == 'dark'
            assert config.get_language() == 'en'
    
    def test_config_save_load(self):
        """Test saving and loading config."""
        from lifus.core.config import ConfigManager
        
        with tempfile.TemporaryDirectory() as tmpdir:
            config_file = os.path.join(tmpdir, "test_config.json")
            
            # Save config
            config = ConfigManager(config_file)
            config.set_theme('light')
            config.set_language('ru')
            
            # Load config
            config2 = ConfigManager(config_file)
            assert config2.get_theme() == 'light'
            assert config2.get_language() == 'ru'


class TestProfileManager:
    """Test profile manager."""
    
    def test_profile_save_load(self):
        """Test saving and loading profiles."""
        from lifus.core.profiles import ProfileManager, Profile
        from datetime import datetime
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ProfileManager(tmpdir)
            
            # Create profile
            profile = Profile(
                name="Test Profile",
                created_at=datetime.now().isoformat(),
                partition_scheme="GPT",
                filesystem="FAT32",
                cluster_size=4096,
                theme="dark",
                language="en",
                auto_refresh=True,
                notifications_enabled=True,
                sounds_enabled=True
            )
            
            # Save profile
            filepath = manager.save_profile(profile)
            assert os.path.exists(filepath)
            
            # Load profile
            loaded = manager.load_profile(filepath)
            assert loaded is not None
            assert loaded.name == "Test Profile"
            assert loaded.partition_scheme == "GPT"
    
    def test_list_profiles(self):
        """Test listing profiles."""
        from lifus.core.profiles import ProfileManager, Profile
        from datetime import datetime
        
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ProfileManager(tmpdir)
            
            # Create multiple profiles
            for i in range(3):
                profile = Profile(
                    name=f"Profile {i}",
                    created_at=datetime.now().isoformat(),
                    partition_scheme="MBR",
                    filesystem="FAT32",
                    cluster_size=4096,
                    theme="dark",
                    language="en",
                    auto_refresh=True,
                    notifications_enabled=True,
                    sounds_enabled=True
                )
                manager.save_profile(profile)
            
            # List profiles
            profiles = manager.list_profiles()
            assert len(profiles) == 3


class TestMultiBootCreator:
    """Test multi-boot creator."""
    
    def test_add_iso(self):
        """Test adding ISO to multi-boot."""
        from lifus.core.multiboot import MultiBootCreator
        
        creator = MultiBootCreator()
        
        # Create temporary ISO file
        with tempfile.NamedTemporaryFile(suffix='.iso', delete=False) as f:
            f.write(b'\x00' * 1024)  # Write 1KB
            temp_iso = f.name
        
        try:
            # Add ISO
            result = creator.add_iso(temp_iso)
            assert result is True
            assert len(creator.iso_entries) == 1
            assert creator.iso_entries[0].name == os.path.basename(temp_iso)
            
            # Check total size
            assert creator.get_total_size() == 1024
        finally:
            os.unlink(temp_iso)
    
    def test_remove_iso(self):
        """Test removing ISO from multi-boot."""
        from lifus.core.multiboot import MultiBootCreator
        
        creator = MultiBootCreator()
        
        # Create temporary ISO
        with tempfile.NamedTemporaryFile(suffix='.iso', delete=False) as f:
            f.write(b'\x00' * 1024)
            temp_iso = f.name
        
        try:
            creator.add_iso(temp_iso)
            assert len(creator.iso_entries) == 1
            
            # Remove ISO
            result = creator.remove_iso(0)
            assert result is True
            assert len(creator.iso_entries) == 0
        finally:
            os.unlink(temp_iso)


class TestSoundManager:
    """Test sound manager."""
    
    def test_sound_events(self):
        """Test sound event types."""
        from lifus.core.sounds import SoundEvent
        
        assert SoundEvent.WRITE_COMPLETE.value == "write_complete"
        assert SoundEvent.WRITE_FAILED.value == "write_failed"
        assert SoundEvent.BUTTON_CLICK.value == "button_click"
    
    def test_sound_manager_init(self):
        """Test sound manager initialization."""
        from lifus.core.sounds import SoundManager
        
        manager = SoundManager(enabled=True)
        assert manager.enabled is True
        assert manager._volume == 1.0
        
        manager.set_enabled(False)
        assert manager.enabled is False
        
        manager.set_volume(0.5)
        assert manager._volume == 0.5


class TestDependencyInstaller:
    """Test dependency installer."""
    
    def test_detect_package_manager(self):
        """Test package manager detection."""
        from lifus.core.dependencies import DependencyInstaller
        
        installer = DependencyInstaller()
        
        # Should detect a package manager or return None
        # In test environment, may not have any
        assert installer.package_manager is None or installer.package_manager.value in [
            'pacman', 'apt', 'dnf', 'yum', 'zypper', 'paru', 'yay'
        ]


class TestCLI:
    """Test CLI functionality."""
    
    def test_cli_parser(self):
        """Test CLI argument parser."""
        from lifus.cli import create_parser
        
        parser = create_parser()
        
        # Test list command
        args = parser.parse_args(['list'])
        assert args.command == 'list'
        
        # Test analyze command
        args = parser.parse_args(['analyze', 'test.iso'])
        assert args.command == 'analyze'
        assert args.iso == 'test.iso'
        
        # Test write command
        args = parser.parse_args(['write', 'test.iso', '/dev/sdb'])
        assert args.command == 'write'
        assert args.iso == 'test.iso'
        assert args.device == '/dev/sdb'
        assert args.filesystem == 'FAT32'
        
        # Test write with filesystem
        args = parser.parse_args(['write', 'test.iso', '/dev/sdb', '-f', 'NTFS'])
        assert args.filesystem == 'NTFS'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
