#!/usr/bin/env python3
"""
ICC Profile Switcher - Build Script

Builds a standalone executable using PyInstaller.
"""

import sys
import subprocess
from pathlib import Path


def build_executable():
    """Build the executable using PyInstaller."""
    print("Building ICC Profile Switcher...")
    
    # Get the project root
    project_root = Path(__file__).parent
    
    # PyInstaller command
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--name=ICC Profile Switcher",
        "--onefile",
        "--windowed",
        "--icon=NONE",  # You can add an .ico file here
        "--add-data=icc_switcher;icc_switcher",
        "--clean",
        "--noconfirm",
        str(project_root / "run.py"),
    ]
    
    print(f"Running: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True, cwd=project_root)
        print("\n✅ Build completed successfully!")
        print(f"Executable location: {project_root / 'dist' / 'ICC Profile Switcher.exe'}")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Build failed with exit code {e.returncode}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Build error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    build_executable()
