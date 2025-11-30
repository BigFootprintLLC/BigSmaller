#!/usr/bin/env python3
"""
Windows distribution build script for BigSmaller.

This script downloads the required Windows executables and creates
a ready-to-run distribution package, including a standalone .exe.

Tool versions:
- pngquant: Latest from pngquant.org
- oxipng: Latest release from GitHub (auto-detected)
- mozjpeg (cjpeg, jpegtran): v4.1.5
"""

import requests
import zipfile
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, Optional
import os


def get_project_root() -> Path:
    """Get the root directory of the BigSmaller project."""
    return Path(__file__).parent.parent


def get_latest_github_release_asset(repo: str, asset_pattern: str) -> Optional[str]:
    """Get the download URL for the latest release asset matching a pattern."""
    api_url = f"https://api.github.com/repos/{repo}/releases/latest"
    response = requests.get(api_url)
    response.raise_for_status()
    release = response.json()
    
    for asset in release.get("assets", []):
        if asset_pattern in asset["name"]:
            return asset["browser_download_url"]
    return None


def download_file(url: str, output_path: Path) -> bool:
    """Download a file from URL to the specified path."""
    try:
        print(f"  Downloading {output_path.name}...")
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        file_size = output_path.stat().st_size
        print(f"     Downloaded {output_path.name} ({file_size:,} bytes)")
        return True
    except Exception as e:
        print(f"     Failed to download {output_path.name}: {e}")
        return False


def extract_from_zip(zip_path: Path, filename: str, output_path: Path) -> bool:
    """Extract a specific file from a zip archive."""
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_file:
            for zip_info in zip_file.filelist:
                if zip_info.filename.endswith(filename):
                    print(f"  Extracting {filename} from {zip_path.name}...")
                    with zip_file.open(zip_info) as source:
                        with open(output_path, 'wb') as target:
                            shutil.copyfileobj(source, target)
                    print(f"     Extracted {filename}")
                    return True
        print(f"     File {filename} not found in {zip_path.name}")
        return False
    except Exception as e:
        print(f"     Failed to extract {filename}: {e}")
        return False


def download_windows_tools(tools_dir: Path) -> Dict[str, bool]:
    """Download all required Windows tools."""
    tools_dir.mkdir(parents=True, exist_ok=True)
    
    tool_configs = {
        "pngquant.exe": {
            "url": "https://pngquant.org/pngquant-windows.zip",
            "extract_from_zip": True
        },
        "oxipng.exe": {
            "url": "https://github.com/shssoichiro/oxipng/releases/latest",
            "extract_from_zip": True,
            "github_release": True,
            "asset_pattern": "x86_64-pc-windows-msvc.zip"
        },
        "cjpeg.exe": {
            # Note: These URLs may need updating - mozjpeg releases change
            "url": "https://github.com/mozilla/mozjpeg/releases/download/v4.1.5/mozjpeg-4.1.5-win64.zip",
            "extract_from_zip": True,
            "zip_subpath": "bin/cjpeg.exe"
        },
        "jpegtran.exe": {
            "url": "https://github.com/mozilla/mozjpeg/releases/download/v4.1.5/mozjpeg-4.1.5-win64.zip", 
            "extract_from_zip": True,
            "zip_subpath": "bin/jpegtran.exe"
        }
    }
    
    results = {}
    temp_dir = Path(tempfile.mkdtemp())
    
    try:
        for tool_name, config in tool_configs.items():
            output_path = tools_dir / tool_name
            
            if output_path.exists():
                print(f"  {tool_name} already exists, skipping...")
                results[tool_name] = True
                continue
            
            # Handle GitHub releases with latest version lookup
            download_url = config["url"]
            if config.get("github_release"):
                # Extract repo from URL like "https://github.com/owner/repo/releases/latest"
                parts = config["url"].replace("https://github.com/", "").split("/")
                repo = f"{parts[0]}/{parts[1]}"
                asset_url = get_latest_github_release_asset(repo, config["asset_pattern"])
                if asset_url:
                    download_url = asset_url
                    print(f"  Found latest release: {Path(asset_url).name}")
                else:
                    print(f"  WARNING: Could not find latest release for {tool_name}")
                    results[tool_name] = False
                    continue
            
            if config["extract_from_zip"]:
                zip_filename = Path(download_url).name
                zip_path = temp_dir / zip_filename
                
                if download_file(download_url, zip_path):
                    extract_filename = config.get("zip_subpath", tool_name)
                    if extract_filename.endswith(tool_name):
                        extract_name = tool_name
                    else:
                        extract_name = Path(extract_filename).name
                        
                    success = extract_from_zip(zip_path, extract_name, output_path)
                    results[tool_name] = success
                else:
                    results[tool_name] = False
            else:
                results[tool_name] = download_file(download_url, output_path)
    
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    return results


def create_windows_distribution(output_dir: Path) -> Path:
    """Create a Windows distribution package."""
    project_root = get_project_root()
    
    print("Preparing Windows tools...")
    tools_dir = project_root / "tools" / "windows"
    
    download_results = download_windows_tools(tools_dir)
    
    failed_tools = [tool for tool, success in download_results.items() if not success]
    if failed_tools:
        print(f"WARNING: Some tools failed to download: {', '.join(failed_tools)}")
        print("   You may need to download them manually.")
    
    dist_name = "bigsmaller-windows"
    dist_dir = output_dir / dist_name
    
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    dist_dir.mkdir(parents=True)
    
    print("Creating Windows distribution...")
    
    shutil.copytree(project_root / "bigsmaller", dist_dir / "bigsmaller")
    
    tools_source = project_root / "tools"
    tools_dest = dist_dir / "tools"
    if tools_source.exists():
        shutil.copytree(tools_source, tools_dest)
    else:
        print("WARNING: tools directory not found at project root")
    
    shutil.copy2(project_root / "bigsmaller.py", dist_dir / "bigsmaller.py")
    
    shutil.copy2(project_root / "requirements.txt", dist_dir / "requirements.txt")
    
    readme_content = f"""# BigSmaller for Windows

Ready-to-run Windows distribution of BigSmaller image compression tool.

## What's Included

- Complete BigSmaller Python package
- All required Windows executables:
  - pngquant.exe (PNG lossy compression)
  - oxipng.exe (PNG lossless optimization)  
  - cjpeg.exe (JPEG encoding)
  - jpegtran.exe (JPEG lossless optimization)

## Requirements

- Python 3.7+ (already installed on most Windows systems)

## Usage

Open Command Prompt or PowerShell in this directory and run:

```cmd
# Basic usage
python bigsmaller.py input_folder

# With output directory
python bigsmaller.py input_folder output_folder

# Custom quality settings
python bigsmaller.py photos --jpg-quality 85 --png-quality 60-85

# Show detailed progress
python bigsmaller.py photos --verbose
```

## Tool Status

Downloaded tools status:
{chr(10).join(f"  {'[OK]' if download_results.get(tool, False) else '[FAIL]'} {tool}" for tool in ['pngquant.exe', 'oxipng.exe', 'cjpeg.exe', 'jpegtran.exe'])}

## Support

For help and documentation, visit: https://github.com/yourusername/bigsmaller
"""
    
    with open(dist_dir / "README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    
    # Create batch file for convenience
    batch_content = """@echo off
echo BigSmaller Windows Distribution
echo.
if "%1"=="" (
    echo Usage: bigsmaller.bat input_folder [output_folder] [options]
    echo.
    echo Examples:
    echo   bigsmaller.bat photos
    echo   bigsmaller.bat input output
    echo   bigsmaller.bat photos --verbose --jpg-quality 85
    echo.
    pause
    exit /b 1
)

python bigsmaller.py %*
"""
    
    with open(dist_dir / "bigsmaller.bat", "w", encoding="utf-8") as f:
        f.write(batch_content)
    
    zip_path = output_dir / f"{dist_name}.zip"
    print(f"Creating zip archive: {zip_path.name}")
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in dist_dir.rglob('*'):
            if file_path.is_file():
                arc_name = file_path.relative_to(dist_dir.parent)
                zipf.write(file_path, arc_name)
    
    shutil.rmtree(dist_dir)
    
    zip_size = zip_path.stat().st_size
    print(f"Windows distribution created: {zip_path.name} ({zip_size:,} bytes)")
    
    return zip_path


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
    """Build a standalone Windows executable using PyInstaller."""
    project_root = get_project_root()
    tools_dir = project_root / "tools" / "windows"
    
    output_dir = output_dir.resolve()
    
    print("Building standalone executable...")
    
    if not tools_dir.exists() or not any(tools_dir.glob("*.exe")):
        print("  Downloading required tools first...")
        download_windows_tools(tools_dir)
    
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
        # Add the tools directory
        "--add-data", f"{tools_dir};tools/windows",
        # Add the bigsmaller package
        "--add-data", f"{project_root / 'bigsmaller'};bigsmaller",
        # Clean build
        "--clean",
        "--noconfirm",
        str(main_script)
    ]
    
    print(f"  Running PyInstaller...")
    try:
        result = subprocess.run(
            pyinstaller_args,
            cwd=str(project_root),
            capture_output=True,
            text=True
        )
        
        exe_path = output_dir / "standalone" / "bigsmaller.exe"
        if not exe_path.exists():
            print(f"  PyInstaller failed:")
            output_text = result.stdout + result.stderr
            print(output_text[-2000:] if len(output_text) > 2000 else output_text)
            return None
            
    except Exception as e:
        print(f"  Failed to run PyInstaller: {e}")
        return None
    
    shutil.rmtree(build_temp, ignore_errors=True)
    
    exe_path = output_dir / "standalone" / "bigsmaller.exe"
    
    if exe_path.exists():
        exe_size = exe_path.stat().st_size
        print(f"  Standalone executable created: {exe_path.name} ({exe_size:,} bytes / {exe_size / 1024 / 1024:.1f} MB)")
        
        standalone_zip = output_dir / "bigsmaller-windows-standalone.zip"
        print(f"  Creating standalone zip: {standalone_zip.name}")
        
        readme_content = """# BigSmaller Standalone Executable

Single-file Windows executable - no Python installation required.

## Usage

Open Command Prompt or PowerShell and run:

```cmd
bigsmaller.exe input_folder [output_folder] [options]

# Examples:
bigsmaller.exe photos
bigsmaller.exe photos photos_compressed
bigsmaller.exe photos --verbose --jpg-quality 85
bigsmaller.exe photos --recursive --log compression.log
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
        
        with zipfile.ZipFile(standalone_zip, 'w', zipfile.ZIP_DEFLATED) as zipf:
            zipf.write(exe_path, "bigsmaller.exe")
            zipf.writestr("README.md", readme_content)
        
        shutil.rmtree(output_dir / "standalone", ignore_errors=True)
        
        zip_size = standalone_zip.stat().st_size
        print(f"  Standalone zip created: {standalone_zip.name} ({zip_size:,} bytes / {zip_size / 1024 / 1024:.1f} MB)")
        
        return standalone_zip
    else:
        print("  ERROR: Executable not found after build")
        return None


def build_windows_distribution(output_dir: Path, standalone: bool = True) -> Path:
    """Main entry point for building Windows distribution.
    
    Args:
        output_dir: Directory to place build outputs
        standalone: Whether to also build standalone .exe (default: True)
    """
    zip_path = create_windows_distribution(output_dir)
    
    if standalone:
        print()
        exe_path = build_standalone_exe(output_dir)
        if exe_path:
            print()
            print("Windows build complete!")
            print(f"  Python distribution: {zip_path.name}")
            print(f"  Standalone executable: {exe_path.name}")
        else:
            print()
            print("Windows build partially complete (standalone exe failed)")
            print(f"  Python distribution: {zip_path.name}")
    
    return zip_path


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build BigSmaller Windows distribution")
    parser.add_argument("--no-standalone", action="store_true", help="Skip building standalone .exe")
    args = parser.parse_args()
    
    output_dir = Path("dist")
    output_dir.mkdir(exist_ok=True)
    build_windows_distribution(output_dir, standalone=not args.no_standalone)