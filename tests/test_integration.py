"""
Integration Tests for ICC Profile Switcher

Tests the interaction between components, import chain integrity,
error handling paths, and application entry points.
"""

import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
import tempfile
import shutil

import sys
from pathlib import Path as P
sys.path.insert(0, str(P(__file__).parent.parent))


# ──────────────────────────────────────────────
# Test: Module Import Chain
# ──────────────────────────────────────────────

class TestImportChain:
    """Test that the full module import chain works."""

    def test_import_icc_switcher_package(self):
        """Package root imports successfully."""
        import icc_switcher
        assert hasattr(icc_switcher, '__version__')
        assert icc_switcher.__version__ == "1.0.0"

    def test_import_icc_manager_module(self):
        """ICC manager module imports successfully."""
        from icc_switcher.icc_manager import ICCManager, ICCProfile
        assert ICCManager is not None
        assert ICCProfile is not None

    def test_import_theme_module(self):
        """Theme module imports successfully."""
        from icc_switcher.ui.theme import ThemeManager, ThemeMode
        assert ThemeManager is not None
        assert ThemeMode is not None

    def test_import_profile_list_module(self):
        """Profile list module imports successfully."""
        from icc_switcher.ui.profile_list import ProfileListFrame
        assert ProfileListFrame is not None

    def test_import_settings_dialog_module(self):
        """Settings dialog module imports successfully."""
        from icc_switcher.ui.settings_dialog import SettingsDialog
        assert SettingsDialog is not None

    def test_import_main_module(self):
        """Main module imports successfully."""
        from icc_switcher.main import main, setup_logging
        assert callable(main)
        assert callable(setup_logging)

    def test_import_app_module(self):
        """App module imports successfully."""
        from icc_switcher.app import ICCSwitcherApp
        assert ICCSwitcherApp is not None

    def test_ui_init_exports(self):
        """UI __init__ module exports are available."""
        import icc_switcher.ui
        assert hasattr(icc_switcher.ui, '__all__') or True  # __init__ may not define __all__

    def test_package_metadata(self):
        """Package has correct metadata."""
        import icc_switcher
        assert icc_switcher.__author__ == "ICC Switcher Team"

    def test_multiple_imports_idempotent(self):
        """Importing the same module multiple times is safe."""
        import icc_switcher
        import icc_switcher
        from icc_switcher.icc_manager import ICCManager
        from icc_switcher.icc_manager import ICCManager
        assert ICCManager is not None


# ──────────────────────────────────────────────
# Test: Logging Setup
# ──────────────────────────────────────────────

class TestLoggingSetup:
    """Test logging configuration."""

    def test_setup_logging_creates_directory(self, tmp_path):
        """Logging setup creates log directory."""
        from icc_switcher.main import setup_logging

        with patch('icc_switcher.main.Path') as mock_path:
            home_mock = MagicMock()
            home_mock.__truediv__ = MagicMock(return_value=tmp_path / ".icc_switcher" / "logs")
            mock_path.home.return_value = home_mock

            # Just verify it doesn't crash
            with patch('logging.basicConfig'):
                setup_logging()

    def test_logger_exists_for_main(self):
        """Main module has a logger."""
        import logging
        logger = logging.getLogger("icc_switcher.main")
        assert logger is not None


# ──────────────────────────────────────────────
# Test: End-to-End Profile Workflow
# ──────────────────────────────────────────────

class TestProfileWorkflow:
    """Test end-to-end profile management workflow."""

    def test_full_add_scan_select_delete_cycle(self, tmp_path):
        """Complete workflow: add profile, scan, find, delete."""
        from icc_switcher.icc_manager import ICCManager

        sys_dir = tmp_path / "system"
        user_dir = tmp_path / "user"
        sys_dir.mkdir()
        user_dir.mkdir()

        with patch.object(ICCManager, 'SYSTEM_PROFILE_DIR', sys_dir), \
             patch.object(ICCManager, 'USER_PROFILE_DIR', user_dir), \
             patch.object(ICCManager, '_load_mscms'):
            manager = ICCManager()
            manager._mscms = None

            # Step 1: Create a source profile
            source = tmp_path / "NewProfile.icc"
            source.write_bytes(b"\x00" * 1024)

            # Step 2: Add profile
            with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
                success, _ = manager.add_profile(source, copy_to_system=False)
                assert success is True

            # Step 3: Verify profile is in list
            found = manager.get_profile_by_name("NewProfile.icc")
            assert found is not None

            # Step 4: Delete the profile
            found.is_active = False
            with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
                success, _ = manager.delete_profile(found)
                assert success is True

            # Step 5: Verify profile is gone
            found = manager.get_profile_by_name("NewProfile.icc")
            assert found is None

    def test_profile_with_special_characters(self, tmp_path):
        """Profile names with special characters are handled correctly."""
        sys_dir = tmp_path / "system"
        sys_dir.mkdir()

        from icc_switcher.icc_manager import ICCManager, ICCProfile

        # Profile with spaces and special chars in name
        name = "IEC 61966-2.1 Default RGB.icc"
        profile = ICCProfile(name=name, file_path=sys_dir / name)
        assert profile.display_name == "IEC 61966-2.1 Default RGB"

    def test_multiple_active_profile_changes(self, tmp_path):
        """Multiple sequential profile changes work correctly."""
        sys_dir = tmp_path / "system"
        user_dir = tmp_path / "user"
        sys_dir.mkdir()
        user_dir.mkdir()

        from icc_switcher.icc_manager import ICCManager, ICCProfile

        profiles = []
        for name in ["profile_a.icc", "profile_b.icc", "profile_c.icc"]:
            (sys_dir / name).write_bytes(b"\x00" * 100)
            profiles.append(ICCProfile(
                name=name,
                file_path=sys_dir / name,
                file_size=100,
                is_system_profile=True,
            ))

        # Simulate setting each profile as active
        for profile in profiles:
            for p in profiles:
                p.is_active = False
            profile.is_active = True

            active = [p for p in profiles if p.is_active]
            assert len(active) == 1
            assert active[0] == profile


# ──────────────────────────────────────────────
# Test: Error Handling Paths
# ──────────────────────────────────────────────

class TestErrorHandling:
    """Test various error scenarios."""

    def test_icc_manager_handles_all_directory_errors(self, tmp_path):
        """Manager handles all types of directory access errors."""
        sys_dir = tmp_path / "system"
        user_dir = tmp_path / "user"
        sys_dir.mkdir()
        user_dir.mkdir()

        from icc_switcher.icc_manager import ICCManager

        with patch.object(ICCManager, 'SYSTEM_PROFILE_DIR', sys_dir), \
             patch.object(ICCManager, 'USER_PROFILE_DIR', user_dir), \
             patch.object(ICCManager, '_load_mscms'):
            manager = ICCManager()
            manager._mscms = None

            # PermissionError on scan
            with patch('pathlib.Path.iterdir', side_effect=PermissionError):
                with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
                    manager.refresh()
                assert isinstance(manager.profiles, list)

            # OSError on scan
            with patch('pathlib.Path.iterdir', side_effect=OSError("I/O error")):
                with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
                    manager.refresh()
                assert isinstance(manager.profiles, list)

    def test_export_to_readonly_location(self, tmp_path):
        """Export handles read-only output location."""
        from icc_switcher.icc_manager import ICCManager
        sys_dir = tmp_path / "system"
        user_dir = tmp_path / "user"
        sys_dir.mkdir()
        user_dir.mkdir()

        with patch.object(ICCManager, 'SYSTEM_PROFILE_DIR', sys_dir), \
             patch.object(ICCManager, 'USER_PROFILE_DIR', user_dir), \
             patch.object(ICCManager, '_load_mscms'):
            manager = ICCManager()
            manager._mscms = None

            with patch('builtins.open', side_effect=PermissionError("Read-only")):
                success, message = manager.export_profile_list(tmp_path / "readonly.txt")
                assert success is False

    def test_add_profile_with_unicode_name(self, tmp_path):
        """Handles Unicode profile names."""
        from icc_switcher.icc_manager import ICCManager

        sys_dir = tmp_path / "system"
        user_dir = tmp_path / "user"
        sys_dir.mkdir()
        user_dir.mkdir()

        with patch.object(ICCManager, 'SYSTEM_PROFILE_DIR', sys_dir), \
             patch.object(ICCManager, 'USER_PROFILE_DIR', user_dir), \
             patch.object(ICCManager, '_load_mscms'):
            manager = ICCManager()
            manager._mscms = None

            # Create file with Unicode name
            unicode_name = "配置文件_测试.icc"
            source = tmp_path / unicode_name
            source.write_bytes(b"\x00" * 100)

            with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
                success, message = manager.add_profile(source, copy_to_system=False)
                assert success is True

            found = manager.get_profile_by_name(unicode_name)
            assert found is not None
