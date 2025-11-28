#!/usr/bin/env python3
"""
macOS distribution build script for BigSmaller.

This script creates a macOS distribution with automated Homebrew setup
for the required tools.
"""

import shutil
import zipfile
from pathlib import Path


def get_project_root() -> Path:
    """Get the root directory of the BigSmaller project."""
    return Path(__file__).parent.parent


def create_macos_distribution(output_dir: Path) -> Path:
    """Create a macOS distribution package."""
    project_root = get_project_root()
    
    dist_name = "bigsmaller-macos"
    dist_dir = output_dir / dist_name
    
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    dist_dir.mkdir(parents=True)
    
    print("Creating macOS distribution...")
    
    shutil.copytree(project_root / "bigsmaller", dist_dir / "bigsmaller")
    
    tools_source = project_root / "tools"
    tools_dest = dist_dir / "tools"
    if tools_source.exists():
        shutil.copytree(tools_source, tools_dest)
    
    shutil.copy2(project_root / "bigsmaller.py", dist_dir / "bigsmaller.py")
    
    shutil.copy2(project_root / "requirements.txt", dist_dir / "requirements.txt")
    
    setup_script_content = """#!/bin/bash
# BigSmaller macOS Setup Script
# This script helps you install the required image optimization tools

set -e  # Exit on any error

echo "BigSmaller macOS Setup"
echo "========================="
echo
echo "This script will install the required image optimization tools using Homebrew."
echo

# Check for Homebrew
if ! command -v brew >/dev/null 2>&1; then
    echo "ERROR: Homebrew not found!"
    echo "   Please install Homebrew first: https://brew.sh"
    echo "   Run this command:"
    echo "   /bin/bash -c \\\"\\\\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\\\"\""
    echo
    exit 1
fi

echo "Homebrew found! Updating..."
brew update

echo
echo "Installing image optimization tools..."
echo

# Install tools
echo "Installing pngquant..."
brew install pngquant

echo "Installing oxipng..."  
brew install oxipng

echo "Installing mozjpeg..."
brew install mozjpeg

echo
echo "Tool installation complete!"
echo
echo "Checking tool availability..."

# Check for tools and copy to local tools directory
TOOLS_DIR="tools/macos"
mkdir -p "$TOOLS_DIR"

check_and_copy_tool() {
    local tool=$1
    local tool_path=$(which $tool 2>/dev/null || echo "")
    
    if [ -n "$tool_path" ]; then
        echo "[OK] $tool found at: $tool_path"
        cp "$tool_path" "$TOOLS_DIR/$tool" 2>/dev/null || {
            echo "   Creating symlink instead..."
            ln -sf "$tool_path" "$TOOLS_DIR/$tool"
        }
    else
        echo "[FAIL] $tool not found in PATH"
        echo "   Checking Homebrew cellar..."
        
        # Check common Homebrew locations
        for prefix in /opt/homebrew /usr/local; do
            local brew_tool_path="$prefix/bin/$tool"
            if [ -f "$brew_tool_path" ]; then
                echo "[OK] Found $tool at: $brew_tool_path"
                cp "$brew_tool_path" "$TOOLS_DIR/$tool" 2>/dev/null || {
                    echo "   Creating symlink instead..."
                    ln -sf "$brew_tool_path" "$TOOLS_DIR/$tool"
                }
                return 0
            fi
        done
        
        echo "[FAIL] $tool still not found. You may need to add Homebrew to PATH:"
        echo "   export PATH=\"/opt/homebrew/bin:/usr/local/bin:\\$PATH\""
        return 1
    fi
}

echo
check_and_copy_tool "pngquant"
check_and_copy_tool "oxipng"
check_and_copy_tool "cjpeg"
check_and_copy_tool "jpegtran"

echo
echo "Setup complete!"
echo
echo "If tools weren't found, you may need to add Homebrew to your PATH:"
echo "   For Apple Silicon Macs: export PATH=\"/opt/homebrew/bin:\\$PATH\""
echo "   For Intel Macs: export PATH=\"/usr/local/bin:\\$PATH\""
echo
echo "To test BigSmaller, run:"
echo "   python3 bigsmaller.py --help"
echo
"""
    
    with open(dist_dir / "setup.sh", "w", encoding="utf-8") as f:
        f.write(setup_script_content)
    
    import stat
    setup_script_path = dist_dir / "setup.sh"
    setup_script_path.chmod(setup_script_path.stat().st_mode | stat.S_IEXEC)
    
    launcher_content = """#!/usr/bin/env python3
# BigSmaller macOS Launcher
# This makes it easier to run BigSmaller on macOS

import os
import sys
from pathlib import Path

# Add the BigSmaller directory to Python path
script_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(script_dir))

# Change to script directory so relative paths work
os.chdir(script_dir)

# Import and run BigSmaller
from bigsmaller.cli import main

if __name__ == "__main__":
    main()
"""
    
    with open(dist_dir / "bigsmaller-launcher", "w", encoding="utf-8") as f:
        f.write(launcher_content)
    
    launcher_path = dist_dir / "bigsmaller-launcher"
    launcher_path.chmod(launcher_path.stat().st_mode | stat.S_IEXEC)
    
    readme_content = """# BigSmaller for macOS

macOS distribution of BigSmaller image compression tool.

## Quick Setup

Run the automated setup script:

```bash
chmod +x setup.sh
./setup.sh
```

This will:
1. Check for Homebrew installation
2. Install required tools (pngquant, oxipng, mozjpeg)
3. Copy/symlink tools to the tools/macos directory

## Manual Setup

If you prefer to install tools manually:

### Using Homebrew (Recommended):
```bash
brew install pngquant oxipng mozjpeg
```

### Using MacPorts:
```bash
sudo port install pngquant mozjpeg
# oxipng may need to be built from source
```

Then copy the binaries to `tools/macos/`:
```bash
cp $(which pngquant) tools/macos/
cp $(which oxipng) tools/macos/  
cp $(which cjpeg) tools/macos/
cp $(which jpegtran) tools/macos/
```

## Usage

### Using the launcher script:
```bash
# Make launcher executable (first time only)
chmod +x bigsmaller-launcher

# Use it
./bigsmaller-launcher input_folder
./bigsmaller-launcher input_folder output_folder
./bigsmaller-launcher photos --jpg-quality 85 --png-quality 60-85
./bigsmaller-launcher photos --verbose
```

### Using Python directly:
```bash
python3 bigsmaller.py input_folder
python3 bigsmaller.py input_folder output_folder
python3 bigsmaller.py photos --jpg-quality 85 --png-quality 60-85
python3 bigsmaller.py photos --verbose
```

## System Integration

### Add to PATH for global access:

1. Copy or symlink the launcher:
```bash
sudo ln -sf "$(pwd)/bigsmaller-launcher" /usr/local/bin/bigsmaller
```

2. Or add to your shell profile (~/.zshrc or ~/.bash_profile):
```bash
alias bigsmaller="/path/to/bigsmaller-macos/bigsmaller-launcher"
```

### App Bundle (Optional)

You can create an app bundle to run BigSmaller from Finder:

1. Open Automator
2. Create a new "Application"
3. Add "Run Shell Script" action
4. Set script to: `/path/to/bigsmaller-macos/bigsmaller-launcher`
5. Save as "BigSmaller.app"

## Troubleshooting

### Tools not found after installation:
Add Homebrew to your PATH in ~/.zshrc (or ~/.bash_profile):

```bash
# For Apple Silicon Macs
export PATH="/opt/homebrew/bin:$PATH"

# For Intel Macs  
export PATH="/usr/local/bin:$PATH"
```

### Permission issues:
Make sure the setup script and launcher are executable:
```bash
chmod +x setup.sh bigsmaller-launcher
```

## Support

For help and documentation, visit: https://github.com/yourusername/bigsmaller
"""
    
    with open(dist_dir / "README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    
    import tarfile
    
    archive_path = output_dir / f"{dist_name}.tar.gz"
    print(f"Creating tar.gz archive: {archive_path.name}")
    
    with tarfile.open(archive_path, "w:gz") as tar:
        tar.add(dist_dir, arcname=dist_name)
    
    shutil.rmtree(dist_dir)
    
    archive_size = archive_path.stat().st_size
    print(f"macOS distribution created: {archive_path.name} ({archive_size:,} bytes)")
    
    return archive_path


def build_macos_distribution(output_dir: Path) -> Path:
    """Main entry point for building macOS distribution."""
    return create_macos_distribution(output_dir)


if __name__ == "__main__":
    output_dir = Path("dist")
    output_dir.mkdir(exist_ok=True)
    build_macos_distribution(output_dir)