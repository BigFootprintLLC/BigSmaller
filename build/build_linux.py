#!/usr/bin/env python3
"""
Linux distribution build script for BigSmaller.

This script installs required tools and creates both a Python distribution
and a standalone executable using PyInstaller.

Tool versions:
- pngquant: System package manager
- oxipng: Latest release from GitHub (auto-detected)
- mozjpeg (cjpeg, jpegtran): Built from source

Designed for GitHub Actions CI but can be run locally on Linux systems.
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


def detect_package_manager() -> Optional[str]:
    """Detect the system package manager."""
    managers = ["apt", "dnf", "yum", "pacman"]
    for manager in managers:
        result = subprocess.run(["which", manager], capture_output=True)
        if result.returncode == 0:
            return manager
    return None


def install_system_tools() -> Dict[str, bool]:
    """Install required tools using the system package manager."""
    print("Installing system tools...")
    
    pkg_manager = detect_package_manager()
    if not pkg_manager:
        print("  WARNING: No supported package manager found (apt, dnf, yum, pacman)")
        print("  Tools must be installed manually")
        return {}
    
    print(f"  Detected package manager: {pkg_manager}")
    results = {}
    
    try:
        if pkg_manager == "apt":
            # Update package list
            run_command(["sudo", "apt", "update"])
            
            # Install pngquant
            print("  Installing pngquant...")
            result = subprocess.run(["sudo", "apt", "install", "-y", "pngquant"], capture_output=True)
            results["pngquant"] = result.returncode == 0
            
            # Install build tools for mozjpeg
            print("  Installing build tools for mozjpeg...")
            run_command(["sudo", "apt", "install", "-y", "cmake", "nasm"], check=False)
            
        elif pkg_manager in ["dnf", "yum"]:
            print("  Installing pngquant...")
            result = subprocess.run(["sudo", pkg_manager, "install", "-y", "pngquant"], capture_output=True)
            results["pngquant"] = result.returncode == 0
            
            print("  Installing build tools...")
            run_command(["sudo", pkg_manager, "install", "-y", "cmake", "nasm", "gcc"], check=False)
            
        elif pkg_manager == "pacman":
            print("  Installing pngquant...")
            result = subprocess.run(["sudo", "pacman", "-S", "--noconfirm", "pngquant"], capture_output=True)
            results["pngquant"] = result.returncode == 0
            
    except Exception as e:
        print(f"  WARNING: Error installing packages: {e}")
    
    return results


def get_latest_github_release_asset(repo: str, asset_pattern: str) -> Optional[str]:
    """Get the download URL for the latest release asset matching a pattern."""
    try:
        import requests
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "requests", "-q"], check=True)
        import requests
    
    api_url = f"https://api.github.com/repos/{repo}/releases/latest"
    response = requests.get(api_url)
    response.raise_for_status()
    release = response.json()
    
    for asset in release.get("assets", []):
        if asset_pattern in asset["name"]:
            return asset["browser_download_url"]
    return None


def install_oxipng() -> bool:
    """Install oxipng from GitHub releases."""
    print("Installing oxipng...")
    
    # First check if already installed
    result = subprocess.run(["which", "oxipng"], capture_output=True)
    if result.returncode == 0:
        print("  oxipng already installed")
        return True
    
    try:
        import requests
    except ImportError:
        print("  Installing requests for download...")
        subprocess.run([sys.executable, "-m", "pip", "install", "requests", "-q"], check=True)
        import requests
    
    # Get latest release URL
    url = get_latest_github_release_asset("shssoichiro/oxipng", "x86_64-unknown-linux-musl.tar.gz")
    if not url:
        print("  ERROR: Could not find oxipng release asset")
        return False
    
    try:
        print(f"  Downloading oxipng from: {url}")
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        tar_path = Path("/tmp/oxipng.tar.gz")
        with open(tar_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        # Extract
        print("  Extracting...")
        extract_dir = Path("/tmp/oxipng_extract")
        extract_dir.mkdir(exist_ok=True)
        
        with tarfile.open(tar_path, "r:gz") as tar:
            tar.extractall(extract_dir)
        
        # Find and install the binary
        oxipng_binary = list(extract_dir.rglob("oxipng"))[0]
        dest = Path("/usr/local/bin/oxipng")
        
        subprocess.run(["sudo", "cp", str(oxipng_binary), str(dest)], check=True)
        subprocess.run(["sudo", "chmod", "+x", str(dest)], check=True)
        
        # Cleanup
        tar_path.unlink()
        shutil.rmtree(extract_dir)
        
        print("  oxipng installed successfully")
        return True
        
    except Exception as e:
        print(f"  WARNING: Failed to install oxipng: {e}")
        return False


def install_mozjpeg() -> bool:
    """Build and install mozjpeg from source."""
    print("Installing mozjpeg...")
    
    # Check if already installed
    result = subprocess.run(["which", "cjpeg"], capture_output=True)
    if result.returncode == 0:
        # Verify it's mozjpeg
        version_check = subprocess.run(["cjpeg", "-version"], capture_output=True, text=True)
        if "mozjpeg" in version_check.stderr.lower() or "mozilla" in version_check.stderr.lower():
            print("  mozjpeg already installed")
            return True
    
    try:
        build_dir = Path("/tmp/mozjpeg_build")
        if build_dir.exists():
            shutil.rmtree(build_dir)
        build_dir.mkdir()
        
        print("  Cloning mozjpeg repository...")
        subprocess.run(
            ["git", "clone", "--depth", "1", "https://github.com/mozilla/mozjpeg.git", str(build_dir / "mozjpeg")],
            check=True, capture_output=True
        )
        
        print("  Building mozjpeg...")
        cmake_build = build_dir / "mozjpeg" / "build"
        cmake_build.mkdir()
        
        subprocess.run(
            ["cmake", "-G", "Unix Makefiles", "-DCMAKE_INSTALL_PREFIX=/usr/local", ".."],
            cwd=str(cmake_build), check=True, capture_output=True
        )
        
        subprocess.run(
            ["make", f"-j{subprocess.run(['nproc'], capture_output=True, text=True).stdout.strip()}"],
            cwd=str(cmake_build), check=True, capture_output=True
        )
        
        print("  Installing mozjpeg...")
        subprocess.run(
            ["sudo", "make", "install"],
            cwd=str(cmake_build), check=True, capture_output=True
        )
        
        # Cleanup
        shutil.rmtree(build_dir)
        
        print("  mozjpeg installed successfully")
        return True
        
    except Exception as e:
        print(f"  WARNING: Failed to install mozjpeg: {e}")
        return False


def setup_tools_directory() -> Dict[str, bool]:
    """Copy installed tools to the tools/linux directory."""
    print("Setting up tools directory...")
    
    project_root = get_project_root()
    tools_dir = project_root / "tools" / "linux"
    tools_dir.mkdir(parents=True, exist_ok=True)
    
    tools = {
        "pngquant": ["/usr/bin/pngquant", "/usr/local/bin/pngquant"],
        "oxipng": ["/usr/local/bin/oxipng", "/usr/bin/oxipng"],
        "cjpeg": ["/usr/local/bin/cjpeg", "/usr/bin/cjpeg"],
        "jpegtran": ["/usr/local/bin/jpegtran", "/usr/bin/jpegtran"],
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
    """Build a standalone Linux executable using PyInstaller."""
    project_root = get_project_root()
    tools_dir = project_root / "tools" / "linux"
    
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
        "--add-data", f"{tools_dir}:tools/linux",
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
        
        # Create standalone archive
        standalone_archive = output_dir / "bigsmaller-linux-standalone.tar.gz"
        print(f"  Creating standalone archive: {standalone_archive.name}")
        
        readme_content = """# BigSmaller Standalone Executable (Linux)

Single-file Linux executable - no Python installation required.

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
"""
        
        # Create archive with executable and readme
        with tarfile.open(standalone_archive, "w:gz") as tar:
            tar.add(exe_path, arcname="bigsmaller")
            
            # Add readme as a file in the archive
            import io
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


def create_linux_distribution(output_dir: Path) -> Path:
    """Create a Linux Python distribution package (without standalone exe)."""
    project_root = get_project_root()
    
    dist_name = "bigsmaller-linux"
    dist_dir = output_dir / dist_name
    
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    dist_dir.mkdir(parents=True)
    
    print("Creating Linux Python distribution...")
    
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
    readme_content = """# BigSmaller for Linux (Python Distribution)

Linux distribution of BigSmaller image compression tool.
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
    print(f"Linux distribution created: {archive_path.name} ({archive_size:,} bytes)")
    
    return archive_path


def build_linux_distribution(output_dir: Path, standalone: bool = True) -> Path:
    """Main entry point for building Linux distribution.
    
    Args:
        output_dir: Directory to place build outputs
        standalone: Whether to also build standalone executable (default: True)
    """
    # Check we're on Linux
    if platform.system() != "Linux":
        print(f"WARNING: This script is designed for Linux, current platform is {platform.system()}")
        print("Some features may not work correctly.")
    
    # Install tools
    print()
    print("=" * 60)
    print("STEP 1: Installing required tools")
    print("=" * 60)
    
    install_system_tools()
    install_oxipng()
    install_mozjpeg()
    
    # Setup tools directory
    print()
    print("=" * 60)
    print("STEP 2: Setting up tools directory")
    print("=" * 60)
    
    tool_results = setup_tools_directory()
    
    # Create Python distribution
    print()
    print("=" * 60)
    print("STEP 3: Creating Python distribution")
    print("=" * 60)
    
    dist_path = create_linux_distribution(output_dir)
    
    # Build standalone executable
    standalone_path = None
    if standalone:
        print()
        print("=" * 60)
        print("STEP 4: Building standalone executable")
        print("=" * 60)
        
        standalone_path = build_standalone_exe(output_dir)
    
    # Summary
    print()
    print("=" * 60)
    print("BUILD COMPLETE")
    print("=" * 60)
    print(f"  Python distribution: {dist_path.name}")
    if standalone_path:
        print(f"  Standalone executable: {standalone_path.name}")
    else:
        print("  Standalone executable: FAILED or skipped")
    
    print()
    print(f"Output directory: {output_dir.absolute()}")
    
    return dist_path


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build BigSmaller Linux distribution")
    parser.add_argument("--no-standalone", action="store_true", help="Skip building standalone executable")
    parser.add_argument("--output-dir", type=Path, default=Path("dist"), help="Output directory")
    args = parser.parse_args()
    
    args.output_dir.mkdir(exist_ok=True)
    build_linux_distribution(args.output_dir, standalone=not args.no_standalone)