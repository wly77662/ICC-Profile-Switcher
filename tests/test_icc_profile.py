"""
Unit Tests for ICCProfile Dataclass

Tests the data model representing an ICC color profile,
including property calculations and edge cases.
"""

import pytest
from pathlib import Path
from datetime import datetime

import sys
from pathlib import Path as P
sys.path.insert(0, str(P(__file__).parent.parent))

from icc_switcher.icc_manager import ICCProfile


class TestICCProfileCreation:
    """Test ICCProfile dataclass creation and defaults."""

    def test_create_minimal_profile(self):
        """Profile can be created with only required fields."""
        profile = ICCProfile(
            name="test.icc",
            file_path=Path("C:/profiles/test.icc"),
        )
        assert profile.name == "test.icc"
        assert profile.file_path == Path("C:/profiles/test.icc")
        assert profile.file_size == 0
        assert profile.is_system_profile is False
        assert profile.is_active is False
        assert isinstance(profile.last_modified, datetime)

    def test_create_full_profile(self):
        """Profile can be created with all fields specified."""
        mod_time = datetime(2024, 1, 15, 10, 30, 0)
        profile = ICCProfile(
            name="sRGB Color Space.icc",
            file_path=Path("C:/Windows/System32/spool/drivers/color/sRGB Color Space.icc"),
            file_size=65536,
            last_modified=mod_time,
            is_system_profile=True,
            is_active=True,
        )
        assert profile.name == "sRGB Color Space.icc"
        assert profile.file_size == 65536
        assert profile.last_modified == mod_time
        assert profile.is_system_profile is True
        assert profile.is_active is True


class TestICCProfileDisplayName:
    """Test display_name property."""

    def test_icc_extension_removed(self):
        """ICC extension is stripped from display name."""
        profile = ICCProfile(name="test.icc", file_path=Path("x.icc"))
        assert profile.display_name == "test"

    def test_icm_extension_removed(self):
        """ICM extension is stripped from display name."""
        profile = ICCProfile(name="test.icm", file_path=Path("x.icm"))
        assert profile.display_name == "test"

    def test_underscores_replaced_with_spaces(self):
        """Underscores are replaced with spaces in display name."""
        profile = ICCProfile(name="sRGB_IEC61966.icc", file_path=Path("x.icc"))
        assert profile.display_name == "sRGB IEC61966"

    def test_mixed_case_extension(self):
        """Extension removal works with mixed case."""
        profile = ICCProfile(name="test.ICC", file_path=Path("x.icc"))
        assert profile.display_name == "test.ICC"

    def test_no_extension(self):
        """Display name works for files without extension."""
        profile = ICCProfile(name="noextension", file_path=Path("x.icc"))
        assert profile.display_name == "noextension"

    def test_multiple_underscores(self):
        """Multiple underscores all replaced."""
        profile = ICCProfile(name="sRGB_IEC61966-2_1.icc", file_path=Path("x.icc"))
        assert profile.display_name == "sRGB IEC61966-2 1"

    def test_realistic_profile_name(self):
        """Realistic Windows ICC profile name."""
        profile = ICCProfile(
            name="sRGB Color Space Profile.icm",
            file_path=Path("x.icm"),
        )
        assert profile.display_name == "sRGB Color Space Profile"


class TestICCProfileFileExtension:
    """Test file_extension property."""

    def test_icc_extension(self):
        profile = ICCProfile(name="test.icc", file_path=Path("C:/test.icc"))
        assert profile.file_extension == ".icc"

    def test_icm_extension(self):
        profile = ICCProfile(name="test.icm", file_path=Path("C:/test.icm"))
        assert profile.file_extension == ".icm"

    def test_uppercase_extension_lowered(self):
        profile = ICCProfile(name="test.ICC", file_path=Path("C:/test.ICC"))
        assert profile.file_extension == ".icc"

    def test_cdmp_extension(self):
        profile = ICCProfile(name="test.cdmp", file_path=Path("C:/test.cdmp"))
        assert profile.file_extension == ".cdmp"


class TestICCProfileSizeDisplay:
    """Test size_display property."""

    def test_bytes_display(self):
        """Sizes under 1024 shown in bytes."""
        profile = ICCProfile(name="t.icc", file_path=Path("x"), file_size=512)
        assert profile.size_display == "512 B"

    def test_zero_bytes(self):
        """Zero file size."""
        profile = ICCProfile(name="t.icc", file_path=Path("x"), file_size=0)
        assert profile.size_display == "0 B"

    def test_exactly_1024_bytes(self):
        """Exactly 1024 bytes shown as KB."""
        profile = ICCProfile(name="t.icc", file_path=Path("x"), file_size=1024)
        assert profile.size_display == "1.0 KB"

    def test_kilobytes_display(self):
        """Sizes between 1KB and 1MB shown in KB."""
        profile = ICCProfile(name="t.icc", file_path=Path("x"), file_size=51200)
        assert profile.size_display == "50.0 KB"

    def test_megabytes_display(self):
        """Sizes >= 1MB shown in MB."""
        profile = ICCProfile(name="t.icc", file_path=Path("x"), file_size=2097152)
        assert profile.size_display == "2.0 MB"

    def test_mixed_size(self):
        """Non-round sizes display correctly."""
        profile = ICCProfile(name="t.icc", file_path=Path("x"), file_size=1536)
        assert profile.size_display == "1.5 KB"


class TestICCProfileDataclassBehavior:
    """Test dataclass equality and other behaviors."""

    def test_profile_equality_with_same_timestamp(self):
        """Two profiles with same fields are equal."""
        ts = datetime(2024, 1, 1, 0, 0, 0)
        p1 = ICCProfile(name="test.icc", file_path=Path("x"), file_size=100, last_modified=ts)
        p2 = ICCProfile(name="test.icc", file_path=Path("x"), file_size=100, last_modified=ts)
        assert p1 == p2

    def test_profile_inequality(self):
        """Profiles with different names are not equal."""
        ts = datetime(2024, 1, 1, 0, 0, 0)
        p1 = ICCProfile(name="a.icc", file_path=Path("x"), last_modified=ts)
        p2 = ICCProfile(name="b.icc", file_path=Path("x"), last_modified=ts)
        assert p1 != p2

    def test_default_last_modified_is_recent(self):
        """Default last_modified is set to approximately now."""
        from datetime import timedelta
        now = datetime.now()
        profile = ICCProfile(name="t.icc", file_path=Path("x"))
        assert abs((profile.last_modified - now).total_seconds()) < 5
