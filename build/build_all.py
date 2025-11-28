#!/usr/bin/env python3
"""
Build script orchestrator for BigSmaller.

This script coordinates the building of platform-specific distributions
by calling individual platform build scripts.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from build_windows import build_windows_distribution
from build_linux import build_linux_distribution
from build_macos import build_macos_distribution


def main():
    parser = argparse.ArgumentParser(
        description="Build platform-specific BigSmaller distributions"
    )
    parser.add_argument(
        "--platforms", 
        nargs="+", 
        choices=["windows", "linux", "macos", "all"],
        default=["all"],
        help="Platforms to build for (default: all)"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("dist"),
        help="Output directory for built distributions (default: dist)"
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean output directory before building"
    )
    parser.add_argument(
        "--no-standalone",
        action="store_true",
        help="Skip building standalone .exe for Windows"
    )
    
    args = parser.parse_args()
    
    if "all" in args.platforms:
        platforms = ["windows", "linux", "macos"]
    else:
        platforms = args.platforms
    
    if args.clean and args.output_dir.exists():
        print(f"Cleaning output directory: {args.output_dir}")
        import shutil
        shutil.rmtree(args.output_dir)
    
    args.output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"Building BigSmaller distributions for: {', '.join(platforms)}")
    print(f"Output directory: {args.output_dir.absolute()}")
    print()
    
    build_functions = {
        "windows": build_windows_distribution,
        "linux": build_linux_distribution, 
        "macos": build_macos_distribution
    }
    
    success_count = 0
    total_count = len(platforms)
    
    for platform in platforms:
        print(f"Building {platform} distribution...")
        try:
            build_func = build_functions[platform]
            if platform == "windows":
                output_path = build_func(args.output_dir, standalone=not args.no_standalone)
            else:
                output_path = build_func(args.output_dir)
            print(f"SUCCESS: {platform} distribution built: {output_path}")
            success_count += 1
        except Exception as e:
            print(f"ERROR: Failed to build {platform} distribution: {e}")
            import traceback
            traceback.print_exc()
        print()
    
    print(f"Build complete! {success_count}/{total_count} distributions built successfully.")
    
    if success_count > 0:
        print(f"\nBuilt distributions are in: {args.output_dir.absolute()}")


if __name__ == "__main__":
    main()