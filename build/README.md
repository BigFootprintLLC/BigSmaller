# BigSmaller Build Scripts

This directory contains build scripts for creating platform-specific distributions of BigSmaller.

## Overview

The build system creates ready-to-run packages for each platform:

- **Windows**: Downloads all required .exe files and creates a .zip package
- **Linux**: Creates setup scripts for package manager installation and creates a .tar.gz package  
- **macOS**: Creates Homebrew-based setup and creates a .tar.gz package

## Quick Start

### Build All Platforms

```bash
cd build
pip install -r requirements-build.txt  # Only needed for Windows builds
python build_all.py
```

### Build Specific Platform

```bash
python build_windows.py

python build_linux.py

python build_macos.py
```

### Advanced Usage

```bash
# Build specific platforms with custom output directory
python build_all.py --platforms windows linux --output-dir ../releases

# Clean output directory before building
python build_all.py --clean

# See all options
python build_all.py --help
```

## Build Outputs

Built distributions are saved to the `dist/` directory by default:

```
dist/
├── bigsmaller-windows.zip      # Ready-to-run Windows package
├── bigsmaller-linux.tar.gz     # Linux package with setup script
└── bigsmaller-macos.tar.gz     # macOS package with Homebrew setup
```

## Platform Details

### Windows Distribution (`build_windows.py`)

**What it does:**
- Downloads Windows executables automatically:
  - pngquant.exe from pngquant.org
  - oxipng.exe from GitHub releases
  - cjpeg.exe and jpegtran.exe from mozjpeg releases
- Creates a complete package with batch file launcher
- Generates ready-to-run .zip file

**Requirements:**
- Internet connection for downloading tools
- `requests` library (install with `pip install requests`)

**Output:**
- `bigsmaller-windows.zip` - Complete Windows package

### Linux Distribution (`build_linux.py`)

**What it does:**
- Creates package with intelligent setup script
- Detects package manager (apt/dnf/yum/pacman)
- Generates installation commands for each distro
- Includes manual setup instructions

**Requirements:**
- None (pure Python)

**Output:**
- `bigsmaller-linux.tar.gz` - Linux package with setup automation

### macOS Distribution (`build_macos.py`)

**What it does:**
- Creates package with Homebrew setup script
- Includes both command-line and GUI launcher options
- Handles Apple Silicon vs Intel Mac differences
- Provides PATH configuration help

**Requirements:**
- None (pure Python)

**Output:**
- `bigsmaller-macos.tar.gz` - macOS package with Homebrew automation

## Distribution Contents

Each platform distribution includes:

1. **Complete BigSmaller Python package**
2. **Platform-specific tool setup**
3. **Comprehensive README with platform instructions**
4. **Launcher scripts/batch files**
5. **Setup automation where possible**

## Development

### Adding New Platforms

To add support for a new platform:

1. Create `build_newplatform.py` following the existing pattern
2. Implement `build_newplatform_distribution(output_dir: Path) -> Path` function
3. Add the new platform to `build_all.py` imports and platform list
4. Update this README

### Updating Tool URLs

Tool download configurations are in the platform-specific build scripts:

- **oxipng**: Automatically fetches the latest release from GitHub (no manual updates needed)
- **pngquant**: URL in `build_windows.py` `tool_configs` dictionary
- **mozjpeg**: URLs in `build_windows.py` and `build_linux.py` (pinned to specific version)

When updating mozjpeg, update both the URL and version number in the download configuration.

### Testing Builds

Test each build on its target platform:

```bash
# Extract and test the distribution
unzip bigsmaller-windows.zip
cd bigsmaller-windows
python bigsmaller.py --help
```

## Troubleshooting

### Windows Tool Downloads Fail
- Check internet connection
- Verify tool URLs are still valid (GitHub releases may move)
- Some corporate firewalls block downloads - may need manual tool placement

### Linux Setup Script Issues
- Package manager detection may fail on exotic distros
- Add manual installation instructions for unsupported distros
- Some tools may not be available in all package repositories

### macOS Homebrew Problems
- User may not have Homebrew installed
- PATH may not include Homebrew directories
- Apple Silicon vs Intel differences in default Homebrew locations

## CI/CD Integration

This project includes a complete GitHub Actions workflow for automated builds.

### GitHub Actions Workflow

The workflow file is located at `.github/workflows/build.yml` and provides:

- **Automated builds** on push to `main`, pull requests, and version tags
- **Multi-platform support**: Windows x64, Linux x64, macOS x64 (Intel), macOS ARM64 (Apple Silicon)
- **Standalone executables**: Uses PyInstaller to create single-file executables with all tools bundled
- **Automatic releases**: Creates GitHub releases with standalone binaries when a version tag is pushed

> **Note:** Only standalone executables are released. The Python distribution packages are built
> locally but not uploaded to releases. Users who want intermediate build artifacts can clone
> the repository and run the build scripts directly.

### Triggering Builds

**Automatic triggers:**
- Push to `main` branch
- Pull requests to `main` branch
- Version tags (e.g., `v1.0.0`)

**Manual trigger:**
- Go to Actions tab → "Build Standalone Executables" → "Run workflow"

### Creating a Release

To create a new release with all platform binaries:

```bash
# Tag a new version
git tag v1.0.0
git push origin v1.0.0
```

This will:
1. Build standalone executables for all platforms
2. Create a GitHub release with the tag name
3. Attach all platform binaries to the release

### Build Outputs (Releases)

The CI produces standalone executables for each platform:

| Platform | Release Artifact | Description |
|----------|------------------|-------------|
| Windows x64 | `bigsmaller-windows-standalone.zip` | Single .exe with all tools bundled |
| Linux x64 | `bigsmaller-linux-standalone.tar.gz` | Single binary with all tools bundled |
| macOS x64 | `bigsmaller-macos-x64-standalone.tar.gz` | Single binary for Intel Macs |
| macOS ARM64 | `bigsmaller-macos-arm64-standalone.tar.gz` | Single binary for Apple Silicon |

These are self-contained console applications—no Python installation required.

### Local Build Scripts

For local development and testing, you can still use the build scripts:

```bash
cd build
pip install -r requirements-build.txt
python build_all.py --output-dir ../release-assets
```