"""
Unit Tests for ICCManager

Tests the core ICC profile management logic with mocked
Windows APIs and filesystem operations.
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from datetime import datetime

import sys
from pathlib import Path as P
sys.path.insert(0, str(P(__file__).parent.parent))

from icc_switcher.icc_manager import ICCManager, ICCProfile, DISPLAY_DEVICE


# ──────────────────────────────────────────────
# Fixtures — use `yield` so `with` stays active
# ──────────────────────────────────────────────

@pytest.fixture
def mock_icc_manager(tmp_path):
    """Create an ICCManager with mocked Windows APIs and paths.

    Uses `yield` so the `with` block (and its patches) remain active
    for the entire test that consumes this fixture.
    """
    sys_dir = tmp_path / "system"
    user_dir = tmp_path / "user"
    sys_dir.mkdir()
    user_dir.mkdir()

    with patch.object(ICCManager, 'SYSTEM_PROFILE_DIR', sys_dir), \
         patch.object(ICCManager, 'USER_PROFILE_DIR', user_dir), \
         patch.object(ICCManager, '_load_mscms'):
        manager = ICCManager()
        manager._mscms = None
        yield manager, sys_dir, user_dir


@pytest.fixture
def manager_with_profiles(mock_icc_manager):
    """Create an ICCManager pre-populated with test profiles.

    Inherits the active patches from mock_icc_manager.
    """
    manager, sys_dir, user_dir = mock_icc_manager

    # Add system profiles
    for name in ["sRGB.icc", "AdobeRGB.icm"]:
        (sys_dir / name).write_bytes(b"\x00" * 1024)

    # Add user profiles
    (user_dir / "Display_P3.icc").write_bytes(b"\x00" * 2048)

    with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
        manager.refresh()

    return manager, sys_dir, user_dir


# ──────────────────────────────────────────────
# Test: Manager Initialization
# ──────────────────────────────────────────────

class TestICCManagerInit:
    """Test ICCManager initialization."""

    def test_manager_creates_successfully(self, mock_icc_manager):
        manager, _, _ = mock_icc_manager
        assert manager is not None
        assert isinstance(manager.profiles, list)

    def test_initial_profile_list_empty(self, mock_icc_manager):
        manager, _, _ = mock_icc_manager
        assert len(manager.profiles) == 0

    def test_active_profile_initially_none(self, mock_icc_manager):
        manager, _, _ = mock_icc_manager
        assert manager.active_profile is None

    def test_mscms_load_failure_handled(self, tmp_path):
        """Manager handles mscms.dll load failure gracefully."""
        sys_dir = tmp_path / "system"
        user_dir = tmp_path / "user"
        sys_dir.mkdir()
        user_dir.mkdir()

        with patch.object(ICCManager, 'SYSTEM_PROFILE_DIR', sys_dir), \
             patch.object(ICCManager, 'USER_PROFILE_DIR', user_dir), \
             patch('icc_switcher.icc_manager.ctypes.WinDLL', side_effect=Exception("DLL not found")):
            manager = ICCManager()
            assert manager._mscms is None


# ──────────────────────────────────────────────
# Test: Profile Scanning
# ──────────────────────────────────────────────

class TestProfileScanning:
    """Test profile directory scanning."""

    def test_scan_finds_icc_files(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        names = [p.name for p in manager.profiles]
        assert "sRGB.icc" in names

    def test_scan_finds_icm_files(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        names = [p.name for p in manager.profiles]
        assert "AdobeRGB.icm" in names

    def test_scan_finds_all_profiles(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        assert len(manager.profiles) == 3

    def test_scan_ignores_non_icc_files(self, mock_icc_manager):
        manager, sys_dir, _ = mock_icc_manager
        (sys_dir / "readme.txt").write_text("not a profile")
        (sys_dir / "image.png").write_bytes(b"\x89PNG")

        with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            manager.refresh()
        assert len(manager.profiles) == 0

    def test_scan_handles_nonexistent_directory(self, mock_icc_manager):
        manager, _, user_dir = mock_icc_manager
        # Override the class attribute to a non-existent path
        # (the fixture's patch is still active for the class, but we can
        #  set the instance attribute directly)
        manager.SYSTEM_PROFILE_DIR = Path("/nonexistent/path")
        manager.USER_PROFILE_DIR = Path("/nonexistent/path2")

        with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            manager.refresh()
        assert len(manager.profiles) == 0

    def test_scan_ignores_subdirectories(self, mock_icc_manager):
        manager, sys_dir, _ = mock_icc_manager
        (sys_dir / "subdir.icc").mkdir()  # directory with ICC extension

        with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            manager.refresh()
        assert len(manager.profiles) == 0

    def test_scan_sets_file_size(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        for profile in manager.profiles:
            assert profile.file_size > 0

    def test_scan_sets_last_modified(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        for profile in manager.profiles:
            assert isinstance(profile.last_modified, datetime)

    def test_scan_marks_system_profiles(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        system_profiles = [p for p in manager.profiles if p.is_system_profile]
        assert len(system_profiles) == 2

    def test_scan_marks_user_profiles(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        user_profiles = [p for p in manager.profiles if not p.is_system_profile]
        assert len(user_profiles) == 1

    def test_refresh_clears_old_profiles(self, manager_with_profiles):
        manager, sys_dir, _ = manager_with_profiles
        initial_count = len(manager.profiles)

        (sys_dir / "sRGB.icc").unlink()
        with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            manager.refresh()

        assert len(manager.profiles) == initial_count - 1

    def test_scan_handles_permission_error(self, mock_icc_manager):
        manager, sys_dir, _ = mock_icc_manager
        (sys_dir / "protected.icc").write_bytes(b"\x00" * 100)

        with patch('pathlib.Path.iterdir', side_effect=PermissionError("Access denied")), \
             patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            manager.refresh()
        assert isinstance(manager.profiles, list)


# ──────────────────────────────────────────────
# Test: Active Profile Detection
# ──────────────────────────────────────────────

class TestActiveProfileDetection:
    """Test active profile detection logic."""

    def test_active_profile_detected_from_registry(self, mock_icc_manager):
        manager, sys_dir, _ = mock_icc_manager
        (sys_dir / "active.icc").write_bytes(b"\x00" * 100)
        (sys_dir / "inactive.icc").write_bytes(b"\x00" * 100)

        with patch.object(manager, '_get_current_profile_from_registry', return_value="active.icc"):
            manager.refresh()

        assert manager.active_profile is not None
        assert manager.active_profile.name == "active.icc"
        assert manager.active_profile.is_active is True

    def test_registry_case_insensitive_match(self, mock_icc_manager):
        manager, sys_dir, _ = mock_icc_manager
        (sys_dir / "sRGB.icc").write_bytes(b"\x00" * 100)

        with patch.object(manager, '_get_current_profile_from_registry', return_value="srgb.icc"):
            manager.refresh()

        assert manager.active_profile is not None
        assert manager.active_profile.name == "sRGB.icc"

    def test_fallback_to_first_system_profile(self, mock_icc_manager):
        manager, sys_dir, _ = mock_icc_manager
        (sys_dir / "fallback.icc").write_bytes(b"\x00" * 100)

        with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            manager.refresh()

        assert manager.active_profile is not None
        assert manager.active_profile.is_system_profile is True

    def test_no_active_when_no_profiles(self, mock_icc_manager):
        manager, _, _ = mock_icc_manager

        with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            manager.refresh()

        assert manager.active_profile is None

    def test_only_one_profile_marked_active(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        active_count = sum(1 for p in manager.profiles if p.is_active)
        assert active_count <= 1

    def test_registry_error_handled_gracefully(self, mock_icc_manager):
        manager, sys_dir, _ = mock_icc_manager
        (sys_dir / "test.icc").write_bytes(b"\x00" * 100)

        with patch.object(manager, '_get_current_profile_from_registry', side_effect=Exception("Registry error")):
            # _detect_active_profile catches exceptions internally
            manager.refresh()
        assert isinstance(manager.profiles, list)


# ──────────────────────────────────────────────
# Test: Profile Lookup
# ──────────────────────────────────────────────

class TestProfileLookup:
    """Test profile lookup by name."""

    def test_find_existing_profile(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("sRGB.icc")
        assert profile is not None
        assert profile.name == "sRGB.icc"

    def test_find_case_insensitive(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("srgb.icc")
        assert profile is not None
        assert profile.name == "sRGB.icc"

    def test_find_nonexistent_profile(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("nonexistent.icc")
        assert profile is None

    def test_find_user_profile(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("Display_P3.icc")
        assert profile is not None
        assert not profile.is_system_profile


# ──────────────────────────────────────────────
# Test: Set Active Profile
# ──────────────────────────────────────────────

class TestSetActiveProfile:
    """Test setting active ICC profile."""

    def test_set_active_profile_success(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("Display_P3.icc")

        with patch.object(manager, '_set_icc_profile_via_api', return_value=True):
            success, message = manager.set_active_profile(profile)

        assert success is True
        assert "Display P3" in message
        assert profile.is_active is True
        assert manager.active_profile == profile

    def test_set_active_profile_api_fallback_to_registry(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("Display_P3.icc")

        with patch.object(manager, '_set_icc_profile_via_api', return_value=False), \
             patch.object(manager, '_set_icc_profile_via_registry', return_value=True):
            success, message = manager.set_active_profile(profile)

        assert success is True
        assert profile.is_active is True

    def test_set_active_profile_all_methods_fail(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("Display_P3.icc")

        with patch.object(manager, '_set_icc_profile_via_api', return_value=False), \
             patch.object(manager, '_set_icc_profile_via_registry', return_value=False):
            success, message = manager.set_active_profile(profile)

        assert success is False
        assert "权限" in message or "无法" in message

    def test_set_active_profile_file_not_found(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = ICCProfile(name="ghost.icc", file_path=Path("/nonexistent/ghost.icc"))

        success, message = manager.set_active_profile(profile)
        assert success is False
        assert "不存在" in message or "not found" in message

    def test_set_active_profile_clears_old_active(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        old_active = manager.active_profile
        new_profile = manager.get_profile_by_name("Display_P3.icc")

        with patch.object(manager, '_set_icc_profile_via_api', return_value=True):
            manager.set_active_profile(new_profile)

        if old_active:
            assert old_active.is_active is False
        assert new_profile.is_active is True

    def test_set_active_profile_copies_user_profile_to_system(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        user_profile = manager.get_profile_by_name("Display_P3.icc")

        with patch('shutil.copy2') as mock_copy, \
             patch.object(manager, '_set_icc_profile_via_api', return_value=True):
            manager.set_active_profile(user_profile)

        mock_copy.assert_called_once()

    def test_set_active_profile_handles_exception(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("sRGB.icc")

        with patch.object(manager, '_set_icc_profile_via_api', side_effect=Exception("API error")), \
             patch.object(manager, '_set_icc_profile_via_registry', side_effect=Exception("Registry error")):
            success, message = manager.set_active_profile(profile)

        assert success is False
        assert "失败" in message


# ──────────────────────────────────────────────
# Test: Add Profile
# ──────────────────────────────────────────────

class TestAddProfile:
    """Test adding new ICC profiles."""

    def test_add_valid_profile(self, mock_icc_manager, tmp_path):
        manager, _, _ = mock_icc_manager
        source = tmp_path / "new_profile.icc"
        source.write_bytes(b"\x00" * 512)

        with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            success, message = manager.add_profile(source)

        assert success is True
        assert "已添加" in message

    def test_add_profile_already_exists(self, manager_with_profiles, tmp_path):
        manager, _, _ = manager_with_profiles
        # sRGB.icc is already in sys_dir; add it again via a different tmp_path source
        source = tmp_path / "sRGB.icc"
        source.write_bytes(b"\x00" * 512)

        success, message = manager.add_profile(source)
        assert success is False
        assert "已存在" in message

    def test_add_profile_source_not_found(self, mock_icc_manager):
        manager, _, _ = mock_icc_manager
        source = Path("/nonexistent/profile.icc")

        success, message = manager.add_profile(source)
        assert success is False
        assert "不存在" in message

    def test_add_profile_invalid_extension(self, mock_icc_manager, tmp_path):
        manager, _, _ = mock_icc_manager
        source = tmp_path / "profile.txt"
        source.write_text("not a profile")

        success, message = manager.add_profile(source)
        assert success is False
        assert "不支持" in message

    def test_add_profile_permission_error(self, mock_icc_manager, tmp_path):
        manager, _, _ = mock_icc_manager
        source = tmp_path / "profile.icc"
        source.write_bytes(b"\x00" * 100)

        with patch('shutil.copy2', side_effect=PermissionError("Access denied")):
            success, message = manager.add_profile(source)

        assert success is False
        assert "权限" in message

    def test_add_profile_refreshes_list(self, mock_icc_manager, tmp_path):
        manager, _, _ = mock_icc_manager
        source = tmp_path / "new.icc"
        source.write_bytes(b"\x00" * 100)

        with patch.object(manager, 'refresh') as mock_refresh:
            manager.add_profile(source)
            mock_refresh.assert_called()

    @pytest.mark.parametrize("ext", [".icc", ".icm", ".cdmp", ".camp", ".gmmp"])
    def test_add_profile_all_valid_extensions(self, mock_icc_manager, tmp_path, ext):
        manager, _, _ = mock_icc_manager
        source = tmp_path / f"profile{ext}"
        source.write_bytes(b"\x00" * 100)

        with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            success, message = manager.add_profile(source, copy_to_system=False)
        assert success is True


# ──────────────────────────────────────────────
# Test: Delete Profile
# ──────────────────────────────────────────────

class TestDeleteProfile:
    """Test deleting ICC profiles."""

    def test_delete_existing_profile(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("Display_P3.icc")
        assert profile is not None

        with patch.object(manager, '_get_current_profile_from_registry', return_value=None):
            success, message = manager.delete_profile(profile)

        assert success is True
        assert "已删除" in message

    def test_delete_active_profile_blocked(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        active = manager.active_profile
        if active:
            success, message = manager.delete_profile(active)
            assert success is False
            assert "正在使用" in message

    def test_delete_nonexistent_file(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = ICCProfile(
            name="ghost.icc",
            file_path=Path("/nonexistent/ghost.icc"),
            is_active=False,
        )

        success, message = manager.delete_profile(profile)
        assert success is False
        assert "不存在" in message

    def test_delete_refreshes_list(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("Display_P3.icc")
        assert profile is not None

        with patch.object(manager, 'refresh') as mock_refresh:
            manager.delete_profile(profile)
            mock_refresh.assert_called()

    def test_delete_permission_error(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        profile = manager.get_profile_by_name("Display_P3.icc")
        assert profile is not None

        with patch('pathlib.Path.unlink', side_effect=PermissionError("Access denied")):
            success, message = manager.delete_profile(profile)

        assert success is False
        assert "权限" in message


# ──────────────────────────────────────────────
# Test: Export Profile List
# ──────────────────────────────────────────────

class TestExportProfileList:
    """Test exporting profile list to file."""

    def test_export_creates_file(self, manager_with_profiles, tmp_path):
        manager, _, _ = manager_with_profiles
        output = tmp_path / "export.txt"

        success, message = manager.export_profile_list(output)
        assert success is True
        assert output.exists()

    def test_export_contains_header(self, manager_with_profiles, tmp_path):
        manager, _, _ = manager_with_profiles
        output = tmp_path / "export.txt"
        manager.export_profile_list(output)

        content = output.read_text(encoding="utf-8")
        assert "ICC 配置文件列表" in content

    def test_export_contains_profiles(self, manager_with_profiles, tmp_path):
        manager, _, _ = manager_with_profiles
        output = tmp_path / "export.txt"
        manager.export_profile_list(output)

        content = output.read_text(encoding="utf-8")
        for profile in manager.profiles:
            assert profile.display_name in content

    def test_export_contains_active_profile(self, manager_with_profiles, tmp_path):
        manager, _, _ = manager_with_profiles
        output = tmp_path / "export.txt"
        manager.export_profile_list(output)

        content = output.read_text(encoding="utf-8")
        active = manager.active_profile
        if active:
            assert "活动" in content

    def test_export_with_no_profiles(self, mock_icc_manager, tmp_path):
        manager, _, _ = mock_icc_manager
        output = tmp_path / "export.txt"

        success, message = manager.export_profile_list(output)
        assert success is True
        assert output.exists()

    def test_export_handles_write_error(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        success, message = manager.export_profile_list(Path("/nonexistent/dir/export.txt"))
        assert success is False
        assert "失败" in message


# ──────────────────────────────────────────────
# Test: Windows API Integration
# ──────────────────────────────────────────────

class TestWindowsAPIIntegration:
    """Test Windows API interaction patterns."""

    def test_api_profile_set_returns_false_when_no_dll(self, manager_with_profiles):
        manager, _, _ = manager_with_profiles
        manager._mscms = None
        result = manager._set_icc_profile_via_api("test.icc")
        assert result is False

    def test_display_device_structure(self):
        device = DISPLAY_DEVICE()
        assert hasattr(device, 'cb')
        assert hasattr(device, 'DeviceName')
        assert hasattr(device, 'DeviceString')
        assert hasattr(device, 'StateFlags')

    def test_registry_method_handles_import_error(self, manager_with_profiles):
        """Registry method handles missing winreg module."""
        manager, _, _ = manager_with_profiles

        # _set_icc_profile_via_registry imports winreg inside the function.
        # We mock the import by patching builtins.__import__ to raise for winreg.
        import importlib
        import icc_switcher.icc_manager as mod

        original_import = __builtins__.__import__ if hasattr(__builtins__, '__import__') else __import__

        def mock_import(name, *args, **kwargs):
            if name == 'winreg':
                raise ImportError("No module named 'winreg'")
            return original_import(name, *args, **kwargs)

        with patch('builtins.__import__', side_effect=mock_import):
            result = manager._set_icc_profile_via_registry("test.icc")
            assert result is False


# ──────────────────────────────────────────────
# Test: ICC Extensions Constant
# ──────────────────────────────────────────────

class TestICCExtensions:
    """Test ICC extension constants."""

    def test_contains_icc(self):
        assert ".icc" in ICCManager.ICC_EXTENSIONS

    def test_contains_icm(self):
        assert ".icm" in ICCManager.ICC_EXTENSIONS

    def test_contains_cdmp(self):
        assert ".cdmp" in ICCManager.ICC_EXTENSIONS

    def test_contains_camp(self):
        assert ".camp" in ICCManager.ICC_EXTENSIONS

    def test_contains_gmmp(self):
        assert ".gmmp" in ICCManager.ICC_EXTENSIONS

    def test_all_extensions_lowered(self):
        for ext in ICCManager.ICC_EXTENSIONS:
            assert ext == ext.lower()
