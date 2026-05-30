#!/usr/bin/env python3
"""
Test script to verify ICC Profile Switcher can be imported.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    print("Testing imports...")
    
    from icc_switcher import __version__
    print(f"[OK] icc_switcher package imported (v{__version__})")
    
    from icc_switcher.icc_manager import ICCManager, ICCProfile
    print("[OK] ICCManager imported")
    
    from icc_switcher.ui.theme import ThemeManager, ThemeMode
    print("[OK] ThemeManager imported")
    
    from icc_switcher.ui.profile_list import ProfileListFrame
    print("[OK] ProfileListFrame imported")
    
    from icc_switcher.ui.settings_dialog import SettingsDialog
    print("[OK] SettingsDialog imported")
    
    print("\n[OK] All imports successful!")
    print("\nTo run the application, execute: python run.py")
    
except ImportError as e:
    print(f"\n[ERROR] Import error: {e}")
    print("\nPlease install dependencies: pip install -r requirements.txt")
    sys.exit(1)
except Exception as e:
    print(f"\n[ERROR] Unexpected error: {e}")
    sys.exit(1)
