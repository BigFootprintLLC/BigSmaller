#!/usr/bin/env python3
"""
macOS distribution build script for BigSmaller.

This script installs required tools via Homebrew and creates both a Python
distribution and a standalone executable using PyInstaller.

Designed for GitHub Actions CI but can be run locally on macOS systems.
"""

import shutil
import subprocess
import sys
import tarfile
import platform
from pathlib import Path
from typing import Dict, Optional


def get_project_root() -> Path:
    """Get the root directory of the BigSmaller project."""
    return Path(__file__).parent.parent


def run_command(cmd: list, check: bool = True, capture_output: bool = False) -> subprocess.CompletedProcess:
    """Run a shell command and optionally check for errors."""
    print(f"  Running: {' '.join(cmd)}")
    return subprocess.run(cmd, check=check, capture_output=capture_output, text=True)


def check_homebrew() -> bool:
    """Check if Homebrew is installed."""
    result = subprocess.run(["which", "brew"], capture_output=True)
    return result.returncode == 0


def get_homebrew_prefix() -> str:
    """Get the Homebrew prefix (different for Apple Silicon vs Intel)."""
    result = subprocess.run(["brew", "--prefix"], capture_output=True, text=True)
    if result.returncode == 0:
        return result.stdout.strip()
    # Fallback based on architecture
    if platform.machine() == "arm64":
        return "/opt/homebrew"
    return "/usr/local"


def install_homebrew_tools() -> Dict[str, bool]:
    """Install required tools using Homebrew."""
    print("Installing tools via Homebrew...")
    
    if not check_homebrew():
        print("  ERROR: Homebrew not found!")
        print("  Please install Homebrew first: https://brew.sh")
        return {}
    
    results = {}
    tools = ["pngquant", "oxipng", "mozjpeg"]
    
    for tool in tools:
        print(f"  Installing {tool}...")
        result = subprocess.run(
            ["brew", "install", tool],
            capture_output=True,
            text=True
        )
        results[tool] = result.returncode == 0
        if result.returncode == 0:
            print(f"    [OK] {tool} installed")
        else:
            # Check if already installed
            check = subprocess.run(["brew", "list", tool], capture_output=True)
            if check.returncode == 0:
                print(f"    [OK] {tool} already installed")
                results[tool] = True
            else:
                print(f"    [FAIL] {tool} installation failed")
                print(f"    {result.stderr}")
    
    return results


def setup_tools_directory() -> Dict[str, bool]:
    """Copy installed tools to the tools/macos directory."""
    print("Setting up tools directory...")
    
    project_root = get_project_root()
    tools_dir = project_root / "tools" / "macos"
    tools_dir.mkdir(parents=True, exist_ok=True)
    
    brew_prefix = get_homebrew_prefix()
    mozjpeg_prefix_result = subprocess.run(
        ["brew", "--prefix", "mozjpeg"],
        capture_output=True,
        text=True
    )
    mozjpeg_prefix = mozjpeg_prefix_result.stdout.strip() if mozjpeg_prefix_result.returncode == 0 else f"{brew_prefix}/opt/mozjpeg"
    
    tools = {
        "pngquant": [f"{brew_prefix}/bin/pngquant", "/usr/local/bin/pngquant", "/opt/homebrew/bin/pngquant"],
        "oxipng": [f"{brew_prefix}/bin/oxipng", "/usr/local/bin/oxipng", "/opt/homebrew/bin/oxipng"],
        "cjpeg": [f"{mozjpeg_prefix}/bin/cjpeg", f"{brew_prefix}/opt/mozjpeg/bin/cjpeg"],
        "jpegtran": [f"{mozjpeg_prefix}/bin/jpegtran", f"{brew_prefix}/opt/mozjpeg/bin/jpegtran"],
    }
    
    results = {}
    for tool_name, search_paths in tools.items():
        found = False
        for path in search_paths:
            if Path(path).exists():
                dest = tools_dir / tool_name
                shutil.copy2(path, dest)
                dest.chmod(0o755)
                print(f"  [OK] {tool_name}: {path} -> {dest}")
                found = True
                break
        
        if not found:
            # Try which
            result = subprocess.run(["which", tool_name], capture_output=True, text=True)
            if result.returncode == 0:
                src = result.stdout.strip()
                dest = tools_dir / tool_name
                shutil.copy2(src, dest)
                dest.chmod(0o755)
                print(f"  [OK] {tool_name}: {src} -> {dest}")
                found = True
        
        if not found:
            print(f"  [FAIL] {tool_name}: not found")
        
        results[tool_name] = found
    
    return results


def ensure_pyinstaller() -> bool:
    """Ensure PyInstaller is installed."""
    try:
        import PyInstaller
        return True
    except ImportError:
        print("  PyInstaller not found, installing...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller", "-q"])
            return True
        except subprocess.CalledProcessError as e:
            print(f"  Failed to install PyInstaller: {e}")
            return False


def build_standalone_exe(output_dir: Path) -> Optional[Path]:
    """Build a standalone macOS executable using PyInstaller."""
    project_root = get_project_root()
    tools_dir = project_root / "tools" / "macos"
    
    output_dir = output_dir.resolve()
    
    print("Building standalone executable...")
    
    # Verify tools exist
    required_tools = ["pngquant", "oxipng", "cjpeg", "jpegtran"]
    missing = [t for t in required_tools if not (tools_dir / t).exists()]
    if missing:
        print(f"  WARNING: Missing tools: {missing}")
        print("  Standalone build may not work correctly")
    
    if not ensure_pyinstaller():
        print("  ERROR: Could not install PyInstaller")
        return None
    
    build_temp = output_dir / "pyinstaller_build"
    build_temp.mkdir(parents=True, exist_ok=True)
    
    main_script = project_root / "bigsmaller.py"
    
    pyinstaller_args = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--name", "bigsmaller",
        "--distpath", str(output_dir / "standalone"),
        "--workpath", str(build_temp / "build"),
        "--specpath", str(build_temp),
        "--add-data", f"{tools_dir}:tools/macos",
        "--add-data", f"{project_root / 'bigsmaller'}:bigsmaller",
        "--clean",
        "--noconfirm",
        str(main_script)
    ]
    
    print("  Running PyInstaller...")
    try:
        result = subprocess.run(
            pyinstaller_args,
            cwd=str(project_root),
            capture_output=True,
            text=True
        )
        
        exe_path = output_dir / "standalone" / "bigsmaller"
        if not exe_path.exists():
            print("  PyInstaller failed:")
            output_text = result.stdout + result.stderr
            print(output_text[-2000:] if len(output_text) > 2000 else output_text)
            return None
            
    except Exception as e:
        print(f"  Failed to run PyInstaller: {e}")
        return None
    
    # Cleanup build temp
    shutil.rmtree(build_temp, ignore_errors=True)
    
    exe_path = output_dir / "standalone" / "bigsmaller"
    
    if exe_path.exists():
        exe_path.chmod(0o755)
        exe_size = exe_path.stat().st_size
        print(f"  Standalone executable created: {exe_path.name} ({exe_size:,} bytes / {exe_size / 1024 / 1024:.1f} MB)")
        
        # Determine architecture for filename
        arch = "arm64" if platform.machine() == "arm64" else "x64"
        standalone_archive = output_dir / f"bigsmaller-macos-{arch}-standalone.tar.gz"
        print(f"  Creating standalone archive: {standalone_archive.name}")
        
        readme_content = f"""# BigSmaller Standalone Executable (macOS {arch})

Single-file macOS executable - no Python installation required.

## Usage

```bash
chmod +x bigsmaller
./bigsmaller input_folder [output_folder] [options]

# Examples:
./bigsmaller photos
./bigsmaller photos photos_compressed
./bigsmaller photos --verbose --jpg-quality 85
./bigsmaller photos --recursive --log compression.log
```

## Options

- `--jpg-quality N` - JPEG quality (1-100, default: 75)
- `--png-quality N-M` - PNG quality range (default: 50-90)
- `--recursive / --no-recursive` - Process subdirectories (default: recursive)
- `--overwrite` - Overwrite existing output directory
- `--verbose` - Show detailed progress
- `--log [FILE]` - Log output to file (default: bigsmaller.log)

## Note

The compression tools (pngquant, oxipng, cjpeg, jpegtran) are bundled inside the executable.

## Gatekeeper

If macOS blocks the executable, you may need to allow it in System Preferences > Security & Privacy,
or run: `xattr -d com.apple.quarantine bigsmaller`
"""
        
        # Create archive with executable and readme
        import io
        with tarfile.open(standalone_archive, "w:gz") as tar:
            tar.add(exe_path, arcname="bigsmaller")
            
            # Add readme
            readme_bytes = readme_content.encode('utf-8')
            readme_info = tarfile.TarInfo(name="README.md")
            readme_info.size = len(readme_bytes)
            tar.addfile(readme_info, io.BytesIO(readme_bytes))
        
        # Cleanup standalone directory
        shutil.rmtree(output_dir / "standalone", ignore_errors=True)
        
        archive_size = standalone_archive.stat().st_size
        print(f"  Standalone archive created: {standalone_archive.name} ({archive_size:,} bytes / {archive_size / 1024 / 1024:.1f} MB)")
        
        return standalone_archive
    else:
        print("  ERROR: Executable not found after build")
        return None


def create_macos_distribution(output_dir: Path) -> Path:
    """Create a macOS Python distribution package (without standalone exe)."""
    project_root = get_project_root()
    
    dist_name = "bigsmaller-macos"
    dist_dir = output_dir / dist_name
    
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    dist_dir.mkdir(parents=True)
    
    print("Creating macOS Python distribution...")
    
    # Copy bigsmaller package
    shutil.copytree(project_root / "bigsmaller", dist_dir / "bigsmaller")
    
    # Copy tools
    tools_source = project_root / "tools"
    tools_dest = dist_dir / "tools"
    if tools_source.exists():
        shutil.copytree(tools_source, tools_dest)
    
    # Copy main script
    shutil.copy2(project_root / "bigsmaller.py", dist_dir / "bigsmaller.py")
    
    # Copy requirements
    shutil.copy2(project_root / "requirements.txt", dist_dir / "requirements.txt")
    
    # Create README
    readme_content = """# BigSmaller for macOS (Python Distribution)

macOS distribution of BigSmaller image compression tool.
Requires Python 3.7+ to run.

## Usage

```bash
python3 bigsmaller.py input_folder [output_folder] [options]
```

## Note

For a standalone executable that doesn't require Python,
download the standalone release instead.
"""
    
    with open(dist_dir / "README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    
    # Create archive
    archive_path = output_dir / f"{dist_name}.tar.gz"
    print(f"Creating tar.gz archive: {archive_path.name}")
    
    with tarfile.open(archive_path, "w:gz") as tar:
        tar.add(dist_dir, arcname=dist_name)
    
    shutil.rmtree(dist_dir)
    
    archive_size = archive_path.stat().st_size
    print(f"macOS distribution created: {archive_path.name} ({archive_size:,} bytes)")
    
    return archive_path


def build_macos_distribution(output_dir: Path, standalone: bool = True, skip_python_dist: bool = False) -> Optional[Path]:
    """Main entry point for building macOS distribution.
    
    Args:
        output_dir: Directory to place build outputs
        standalone: Whether to also build standalone executable (default: True)
        skip_python_dist: Whether to skip building Python distribution (default: False)
    
    Returns:
        Path to the Python distribution archive, or standalone archive if skip_python_dist=True
    """
    # Check we're on macOS
    if platform.system() != "Darwin":
        print(f"WARNING: This script is designed for macOS, current platform is {platform.system()}")
        print("Some features may not work correctly.")
    
    # Install tools
    print()
    print("=" * 60)
    print("STEP 1: Installing required tools via Homebrew")
    print("=" * 60)
    
    install_homebrew_tools()
    
    # Setup tools directory
    print()
    print("=" * 60)
    print("STEP 2: Setting up tools directory")
    print("=" * 60)
    
    tool_results = setup_tools_directory()
    
    # Create Python distribution (unless skipped)
    dist_path = None
    if not skip_python_dist:
        print()
        print("=" * 60)
        print("STEP 3: Creating Python distribution")
        print("=" * 60)
        
        dist_path = create_macos_distribution(output_dir)
    else:
        print()
        print("=" * 60)
        print("STEP 3: Skipping Python distribution (--skip-python-dist)")
        print("=" * 60)
    
    # Build standalone executable
    standalone_path = None
    if standalone:
        print()
        print("=" * 60)
        print(f"STEP {'4' if not skip_python_dist else '3b'}: Building standalone executable")
        print("=" * 60)
        
        standalone_path = build_standalone_exe(output_dir)
    
    # Summary
    print()
    print("=" * 60)
    print("BUILD COMPLETE")
    print("=" * 60)
    if dist_path:
        print(f"  Python distribution: {dist_path.name}")
    if standalone_path:
        print(f"  Standalone executable: {standalone_path.name}")
    else:
        print("  Standalone executable: FAILED or skipped")
    
    print()
    print(f"Output directory: {output_dir.absolute()}")
    
    return dist_path if dist_path else standalone_path


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build BigSmaller macOS distribution")
    parser.add_argument("--no-standalone", action="store_true", help="Skip building standalone executable")
    parser.add_argument("--skip-python-dist", action="store_true", help="Skip building Python distribution (useful for ARM64 builds)")
    parser.add_argument("--output-dir", type=Path, default=Path("dist"), help="Output directory")
    args = parser.parse_args()
    
    args.output_dir.mkdir(exist_ok=True)
    build_macos_distribution(args.output_dir, standalone=not args.no_standalone, skip_python_dist=args.skip_python_dist)