# BigSmaller Image Optimization Tool

A cross-platform command-line tool for compressing PNG and JPEG images using high-quality external optimization tools. Supports Windows, Linux, and macOS.

## Project Structure

```
bigsmaller/
├── bigsmaller.py       # Main CLI script
├── tools/              # Platform-specific optimization executables
│   ├── windows/        # Windows executables (.exe)
│   ├── linux/          # Linux binaries
│   └── macos/          # macOS binaries
├── build/              # Build system for platform distributions
├── requirements.txt    # Python dependencies (minimal/none)
└── README.md          # This file
```

## Development Setup

For developers working on BigSmaller:

### Quick Setup
```bash
# Clone the repository  
git clone <repository-url>
cd bigsmaller

# Set up development tools (downloads required executables)
python setup_dev.py

# Download test images
python download_test_images.py

# Test the installation
python bigsmaller.py test_images
```

### Manual Setup
If the automated setup fails, manually download tools to:
- `tools/windows/` - Windows executables (.exe files)
- See individual README files in each tools subdirectory for download links

## External Tools Setup

You need to download platform-specific executables and place them in the appropriate `tools/` subdirectory:

### For Windows (`tools/windows/`)
- **pngquant.exe**: Download from https://pngquant.org/
- **oxipng.exe**: Download from https://github.com/shssoichiro/oxipng/releases
- **cjpeg.exe** and **jpegtran.exe**: Download mozjpeg from https://github.com/mozilla/mozjpeg/releases

### For Linux (`tools/linux/`)
- **pngquant**: `sudo apt install pngquant` or from https://pngquant.org/
- **oxipng**: `cargo install oxipng` or from https://github.com/shssoichiro/oxipng/releases
- **cjpeg** and **jpegtran**: Build mozjpeg from https://github.com/mozilla/mozjpeg

### For macOS (`tools/macos/`)
- **pngquant**: `brew install pngquant` or from https://pngquant.org/
- **oxipng**: `brew install oxipng` or from https://github.com/shssoichiro/oxipng/releases
- **cjpeg** and **jpegtran**: `brew install mozjpeg` or build from source

See the README files in each platform directory for detailed setup instructions.

## Usage

```bash
python bigsmaller.py <input_path> [output_path] [options]
```

### Examples

```bash
# Compress all images in a directory
python bigsmaller.py photos/

# Specify output directory
python bigsmaller.py input/ output/

# Custom quality settings
python bigsmaller.py photos/ --jpg-quality 85 --png-quality 70-85

# Overwrite existing output
python bigsmaller.py input/ output/ --overwrite
```

### Options

- `--jpg-quality N`: JPEG quality (1-100, default: 85)
- `--png-quality MIN-MAX`: PNG quality range (default: 70-95)
- `--recursive / --no-recursive`: Process subdirectories (default: recursive)
- `--overwrite`: Overwrite output directory if it exists
- `--copyalways`: Copy original file if compression fails or increases size
- `--verbose`: Show detailed processing information
- `--log [FILE]`: Write output to log file

## Features

- **Cross-platform support**: Works on Windows, Linux, and macOS
- Recursively processes directories
- Two-stage PNG optimization (pngquant + oxipng)
- Two-stage JPEG optimization (jpegtran + cjpeg)
- Preserves directory structure
- Copies non-image files unchanged
- Detailed compression statistics
- PyInstaller compatible for creating standalone executables

## Platform Support

BigSmaller automatically detects your operating system and uses the appropriate tools from the platform-specific directories. The Python code is fully cross-platform compatible.

## Development Status

This is a work-in-progress project being built incrementally.