#!/usr/bin/env python3
"""
BigSmaller - Image compression tool for Windows

Main entry point for the BigSmaller CLI application.
This script imports and runs the main function from the bigsmaller package.
"""

import sys
from pathlib import Path

package_dir = Path(__file__).parent
if package_dir not in sys.path:
    sys.path.insert(0, str(package_dir))

from bigsmaller.cli import main

if __name__ == "__main__":
    main()
