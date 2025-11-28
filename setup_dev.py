#!/usr/bin/env python3
"""
Developer setup script for BigSmaller.

This script downloads the required tools for local development and testing.
Run this once after cloning the repository.
"""

import platform
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "build"))

def setup_dev_environment():
    """Set up development environment with required tools."""
    print("BigSmaller Developer Setup")
    print("=" * 30)
    print()
    print("This will download external optimization tools for local development.")
    print("These tools are needed to run and test BigSmaller on this machine.")
    print()
    
    response = input("Continue? [y/N]: ").lower().strip()
    if response not in ('y', 'yes'):
        print("Setup cancelled.")
        return False
    
    print()
    
    current_platform = platform.system().lower()
    if current_platform == "darwin":
        current_platform = "macos"
    
    print(f"Detected platform: {current_platform}")
    print(f"Setting up {current_platform} development tools...")
    print()
    
    project_root = Path(__file__).parent
    tools_dir = project_root / "tools" / current_platform
    
    try:
        if current_platform == "windows":
            from build_windows import download_windows_tools
            download_results = download_windows_tools(tools_dir)
        elif current_platform in ("linux", "macos"):
            print(f"On {current_platform}, tools are typically installed via package manager.")
            print()
            if current_platform == "linux":
                print("Install tools using your package manager:")
                print("  Ubuntu/Debian: sudo apt install pngquant")
                print("  Fedora: sudo dnf install pngquant mozjpeg")
                print("  Arch: sudo pacman -S pngquant mozjpeg")
                print()
                print("  oxipng: cargo install oxipng  (requires Rust)")
                print("  mozjpeg: Build from https://github.com/mozilla/mozjpeg")
            else:
                print("Install tools using Homebrew:")
                print("  brew install pngquant oxipng mozjpeg")
            print()
            print(f"Then copy/symlink the binaries to: {tools_dir}")
            print()
            print("Example:")
            print(f"  cp $(which pngquant) {tools_dir}/")
            print(f"  cp $(which oxipng) {tools_dir}/")
            print(f"  cp $(which cjpeg) {tools_dir}/")
            print(f"  cp $(which jpegtran) {tools_dir}/")
            return True
        else:
            print(f"Unsupported platform: {current_platform}")
            return False
        
        # Check results
        failed_tools = [tool for tool, success in download_results.items() if not success]
        successful_tools = [tool for tool, success in download_results.items() if success]
        
        print()
        print("Setup Results:")
        for tool in successful_tools:
            print(f"  [OK] {tool}")
        
        for tool in failed_tools:
            print(f"  [FAIL] {tool}")
        
        if failed_tools:
            print()
            print("Some tools failed to download. You can:")
            print("1. Download them manually from the URLs in build/build_windows.py")
            print("2. Run this script again later")
            print("3. Use the build system which handles downloads automatically")
            return False
        else:
            print()
            print("Development setup complete!")
            print("You can now run: python bigsmaller.py --help")
            return True
            
    except Exception as e:
        print(f"Error during setup: {e}")
        print()
        print("You can set up tools manually:")
        print("1. Create tools/windows/ directory")
        print("2. Download executables as described in tools/windows/README.md")
        return False

if __name__ == "__main__":
    success = setup_dev_environment()
    sys.exit(0 if success else 1)