#!/usr/bin/env python3
"""
ICC Profile Switcher - Run Script

This script provides a convenient way to run the ICC Profile Switcher
application without installing it as a package.
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import and run the application
from icc_switcher.main import main

if __name__ == "__main__":
    main()
