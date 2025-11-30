# BigSmaller

A fast, cross-platform command-line tool for batch compressing PNG and JPEG images using high-quality optimization tools (pngquant, oxipng, mozjpeg).

## Quick Start

Download the latest standalone executable for your platform from [Releases](https://github.com/BigFootprintLLC/BigSmaller/releases):

| Platform | Download |
|----------|----------|
| Windows | `bigsmaller-windows-standalone.zip` |
| Linux | `bigsmaller-linux-standalone.tar.gz` |
| macOS (Intel) | `bigsmaller-macos-x64-standalone.tar.gz` |
| macOS (Apple Silicon) | `bigsmaller-macos-arm64-standalone.tar.gz` |

No Python or other dependencies required—just download, extract, and run!

## Installation

### Windows

```powershell
# Extract the zip file, then optionally add to PATH for easy access:
# 1. Extract bigsmaller-windows-standalone.zip to a folder (e.g., C:\Tools\bigsmaller)
# 2. Add to PATH (run in PowerShell as Administrator):
[Environment]::SetEnvironmentVariable("Path", $env:Path + ";C:\Tools\bigsmaller", "User")

# Or just run directly from the extracted folder:
.\bigsmaller.exe photos\
```

### Linux

```bash
# Extract and install to /usr/local/bin (or ~/bin for user-only)
tar -xzf bigsmaller-linux-standalone.tar.gz
sudo mv bigsmaller /usr/local/bin/
sudo chmod +x /usr/local/bin/bigsmaller

# Or for user-only installation (no sudo):
mkdir -p ~/bin
mv bigsmaller ~/bin/
chmod +x ~/bin/bigsmaller
# Add to PATH if needed: echo 'export PATH="$HOME/bin:$PATH"' >> ~/.bashrc
```

### macOS

```bash
# Extract and install to /usr/local/bin
tar -xzf bigsmaller-macos-*.tar.gz
sudo mv bigsmaller /usr/local/bin/
sudo chmod +x /usr/local/bin/bigsmaller

# If blocked by Gatekeeper, remove quarantine attribute:
xattr -d com.apple.quarantine /usr/local/bin/bigsmaller
```

## Usage

```bash
bigsmaller <input_folder> [output_folder] [options]
```

### Examples

```bash
# Compress all images in a folder (outputs to input_folder_compressed/)
bigsmaller photos/

# Specify output directory
bigsmaller input/ output/

# Custom quality settings
bigsmaller photos/ --jpg-quality 85 --png-quality 70-90

# Show detailed progress
bigsmaller photos/ --verbose

# Process with logging
bigsmaller photos/ --log compression.log
```

### Options

| Option | Description | Default |
|--------|-------------|---------|
| `--jpg-quality N` | JPEG quality (1-100) | 85 |
| `--png-quality MIN-MAX` | PNG quality range | 70-95 |
| `--recursive` / `--no-recursive` | Process subdirectories | recursive |
| `--overwrite` | Overwrite output directory if exists | false |
| `--copyalways` | Copy original if compression fails or increases size | false |
| `--verbose` | Show detailed processing information | false |
| `--log [FILE]` | Write output to log file | bigsmaller.log |

## Features

- **Zero dependencies**: Standalone executables with all tools bundled
- **Cross-platform**: Windows, Linux, and macOS (Intel & Apple Silicon)
- **High-quality compression**: Uses best-in-class tools (pngquant, oxipng, mozjpeg)
- **Two-stage optimization**: PNG (pngquant → oxipng) and JPEG (jpegtran → cjpeg)
- **Preserves structure**: Maintains directory hierarchy in output
- **Smart defaults**: Only saves compressed version if it's actually smaller
- **Detailed stats**: Reports compression ratios and space savings

---

# Development

The following sections are for developers who want to contribute to BigSmaller or run it from source.

## Project Structure

```
bigsmaller/
├── bigsmaller.py           # Main entry point
├── bigsmaller/             # Core Python package
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py              # Command-line interface
│   ├── compressor.py       # Image compression logic
│   ├── walker.py           # Directory traversal
│   ├── stats.py            # Compression statistics
│   ├── tools.py            # External tool management
│   └── exceptions.py       # Custom exceptions
├── tools/                  # Platform-specific optimization binaries
│   ├── windows/            # Windows executables (.exe)
│   ├── linux/              # Linux binaries
│   └── macos/              # macOS binaries
├── build/                  # Build scripts for creating distributions
│   ├── build_all.py
│   ├── build_windows.py
│   ├── build_linux.py
│   └── build_macos.py
├── requirements.txt        # Python dependencies (minimal)
└── README.md
```

## Development Setup

### Quick Setup

```bash
# Clone the repository
git clone https://github.com/BigFootprintLLC/BigSmaller.git
cd BigSmaller

# Set up development tools (downloads required executables for your platform)
python setup_dev.py

# Download test images (optional)
python download_test_images.py

# Test the installation
python bigsmaller.py --help
python bigsmaller.py test_images/
```

### Manual Tool Setup

If automated setup fails, manually download the optimization tools:

#### Windows (`tools/windows/`)
- **pngquant.exe**: https://pngquant.org/
- **oxipng.exe**: https://github.com/shssoichiro/oxipng/releases
- **cjpeg.exe**, **jpegtran.exe**: https://github.com/mozilla/mozjpeg/releases

#### Linux (`tools/linux/`)
```bash
sudo apt install pngquant    # or dnf, pacman, etc.
# oxipng and mozjpeg: see build/build_linux.py for installation
```

#### macOS (`tools/macos/`)
```bash
brew install pngquant oxipng mozjpeg
```

## Running from Source

```bash
# Basic usage
python bigsmaller.py <input_folder> [output_folder] [options]

# Examples
python bigsmaller.py photos/
python bigsmaller.py input/ output/ --verbose --jpg-quality 90
```

## Building Standalone Executables

The build system uses PyInstaller to create standalone executables with all tools bundled.

```bash
cd build

# Install build dependencies
pip install -r requirements-build.txt
pip install pyinstaller

# Build for current platform
python build_windows.py    # On Windows
python build_linux.py      # On Linux
python build_macos.py      # On macOS

# Build outputs go to dist/
```

See [build/README.md](build/README.md) for detailed build documentation and CI/CD information.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and verify on your platform
5. Submit a pull request

## License

See [LICENSE](LICENSE) for details.