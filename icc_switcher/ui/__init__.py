"""
UI Components for ICC Profile Switcher

This package contains the CustomTkinter-based UI components
for the ICC Profile Switcher application.
"""

from icc_switcher.ui.theme import ThemeManager
from icc_switcher.ui.profile_list import ProfileListFrame
from icc_switcher.ui.settings_dialog import SettingsDialog

__all__ = ["ThemeManager", "ProfileListFrame", "SettingsDialog"]
