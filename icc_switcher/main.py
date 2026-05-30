"""
ICC Profile Switcher - Main Entry Point

This module serves as the entry point for the ICC Profile Switcher application.
It initializes the application and launches the main window.
"""

import sys
import os
import logging
from pathlib import Path

# Add the parent directory to the path for relative imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from icc_switcher.app import ICCSwitcherApp


def setup_logging() -> None:
    """Configure application logging."""
    log_dir = Path.home() / ".icc_switcher" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / "icc_switcher.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def main() -> None:
    """Main entry point for the application."""
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting ICC Profile Switcher v%s", "1.0.0")
    
    try:
        app = ICCSwitcherApp()
        app.mainloop()
    except Exception as e:
        logger.exception("Application error: %s", str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
