#!/usr/bin/env python3
"""
Linux distribution build script for BigSmaller.

This script creates a Linux distribution with instructions for downloading
the required tools, since Linux tools are typically installed via package managers.
"""

import shutil
import zipfile
from pathlib import Path


def get_project_root() -> Path:
    """Get the root directory of the BigSmaller project."""
    return Path(__file__).parent.parent


def create_linux_distribution(output_dir: Path) -> Path:
    """Create a Linux distribution package."""
    project_root = get_project_root()
    
    dist_name = "bigsmaller-linux"
    dist_dir = output_dir / dist_name
    
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    dist_dir.mkdir(parents=True)
    
    print("Creating Linux distribution...")
    
    shutil.copytree(project_root / "bigsmaller", dist_dir / "bigsmaller")
    
    tools_source = project_root / "tools"
    tools_dest = dist_dir / "tools"
    if tools_source.exists():
        shutil.copytree(tools_source, tools_dest)
    
    shutil.copy2(project_root / "bigsmaller.py", dist_dir / "bigsmaller.py")
    
    shutil.copy2(project_root / "requirements.txt", dist_dir / "requirements.txt")
    
    setup_script_content = """#!/bin/bash
# BigSmaller Linux Setup Script
# This script helps you install the required image optimization tools

set -e  # Exit on any error

echo "BigSmaller Linux Setup"
echo "========================="
echo
echo "This script will help you install the required image optimization tools."
echo

# Detect package manager
if command -v apt >/dev/null 2>&1; then
    PKG_MANAGER="apt"
    INSTALL_CMD="sudo apt update && sudo apt install -y"
elif command -v dnf >/dev/null 2>&1; then
    PKG_MANAGER="dnf" 
    INSTALL_CMD="sudo dnf install -y"
elif command -v yum >/dev/null 2>&1; then
    PKG_MANAGER="yum"
    INSTALL_CMD="sudo yum install -y"
elif command -v pacman >/dev/null 2>&1; then
    PKG_MANAGER="pacman"
    INSTALL_CMD="sudo pacman -S --noconfirm"
else
    echo "ERROR: No supported package manager found (apt, dnf, yum, pacman)"
    echo "   Please install tools manually. See README.md for details."
    exit 1
fi

echo "Detected package manager: $PKG_MANAGER"
echo

# Install tools
echo "Installing image optimization tools..."
echo

case $PKG_MANAGER in
    "apt")
        echo "Installing pngquant..."
        $INSTALL_CMD pngquant
        
        echo "Installing mozjpeg tools..."
        $INSTALL_CMD mozjpeg-tools || {
            echo "WARNING: mozjpeg-tools not available, trying build-essential for manual build..."
            $INSTALL_CMD build-essential cmake nasm
        }
        ;;
    "dnf"|"yum")
        echo "Installing pngquant..."
        $INSTALL_CMD pngquant
        
        echo "Installing mozjpeg..."
        $INSTALL_CMD mozjpeg || {
            echo "WARNING: mozjpeg not available, installing build tools..."
            $INSTALL_CMD gcc cmake nasm
        }
        ;;
    "pacman")
        echo "Installing pngquant..."
        $INSTALL_CMD pngquant
        
        echo "Installing mozjpeg..."
        $INSTALL_CMD mozjpeg
        ;;
esac

# Install oxipng via cargo if available
if command -v cargo >/dev/null 2>&1; then
    echo "Installing oxipng via cargo..."
    cargo install oxipng
else
    echo "WARNING: Rust/cargo not found. Installing rustc..."
    case $PKG_MANAGER in
        "apt")
            $INSTALL_CMD rustc cargo
            ;;
        "dnf"|"yum")
            $INSTALL_CMD rust cargo
            ;;
        "pacman")
            $INSTALL_CMD rust
            ;;
    esac
    
    if command -v cargo >/dev/null 2>&1; then
        echo "Installing oxipng via cargo..."
        cargo install oxipng
    else
        echo "ERROR: Could not install Rust. Please install oxipng manually:"
        echo "   https://github.com/shssoichiro/oxipng/releases"
    fi
fi

echo
echo "Tool installation complete!"
echo
echo "Checking tool availability..."

# Check for tools
TOOLS_DIR="tools/linux"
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
        echo "   You may need to install it manually or add it to PATH"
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
echo "To test BigSmaller, run:"
echo "   python3 bigsmaller.py --help"
echo
"""
    
    with open(dist_dir / "setup.sh", "w", encoding="utf-8") as f:
        f.write(setup_script_content)
    
    import stat
    setup_script_path = dist_dir / "setup.sh"
    setup_script_path.chmod(setup_script_path.stat().st_mode | stat.S_IEXEC)
    
    readme_content = """# BigSmaller for Linux

Linux distribution of BigSmaller image compression tool.

## Quick Setup

Run the automated setup script:

```bash
chmod +x setup.sh
./setup.sh
```

This will:
1. Detect your package manager (apt/dnf/yum/pacman)
2. Install required tools (pngquant, oxipng, mozjpeg)
3. Copy/symlink tools to the tools/linux directory

## Manual Setup

If the setup script doesn't work, install tools manually:

### Ubuntu/Debian:
```bash
sudo apt update
sudo apt install pngquant mozjpeg-tools
cargo install oxipng  # Requires Rust
```

### Fedora/CentOS/RHEL:
```bash
sudo dnf install pngquant mozjpeg
cargo install oxipng  # Requires Rust
```

### Arch Linux:
```bash
sudo pacman -S pngquant mozjpeg rust
cargo install oxipng
```

Then copy the binaries to `tools/linux/`:
```bash
cp $(which pngquant) tools/linux/
cp $(which oxipng) tools/linux/  
cp $(which cjpeg) tools/linux/
cp $(which jpegtran) tools/linux/
```

## Usage

```bash
# Basic usage
python3 bigsmaller.py input_folder

# With output directory
python3 bigsmaller.py input_folder output_folder

# Custom quality settings
python3 bigsmaller.py photos --jpg-quality 85 --png-quality 60-85

# Show detailed progress
python3 bigsmaller.py photos --verbose
```

## Creating a Launcher

To use BigSmaller from anywhere, create a launcher script:

```bash
#!/bin/bash
cd /path/to/bigsmaller-linux
python3 bigsmaller.py "$@"
```

Save as `/usr/local/bin/bigsmaller` and make executable:
```bash
sudo chmod +x /usr/local/bin/bigsmaller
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
    print(f"Linux distribution created: {archive_path.name} ({archive_size:,} bytes)")
    
    return archive_path


def build_linux_distribution(output_dir: Path) -> Path:
    """Main entry point for building Linux distribution."""
    return create_linux_distribution(output_dir)


if __name__ == "__main__":
    output_dir = Path("dist")
    output_dir.mkdir(exist_ok=True)
    build_linux_distribution(output_dir)