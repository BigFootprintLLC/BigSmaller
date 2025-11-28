"""
BigSmaller - A cross-platform image compression tool.

This package provides functionality to recursively compress PNG and JPEG images
using external optimization tools like pngquant, oxipng, cjpeg, and jpegtran.
Supports Windows, Linux, and macOS.
"""

__version__ = "1.0.0"
__author__ = "Ian Scholdberg"
__description__ = "Image compression tool using external optimizers"

# Import main functionality for easier access
from .cli import main
from .compressor import compress_png, compress_jpeg
from .tools import tool_path, check_required_tools

__all__ = [
    "main",
    "compress_png",
    "compress_jpeg",
    "tool_path",
    "check_required_tools",
    "__version__"
]