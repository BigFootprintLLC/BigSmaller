# Windows Tools for BigSmaller - DEVELOPMENT

This directory contains Windows executables needed for development and testing.

## Automated Setup (Recommended)

From the project root, run:
```bash
python setup_dev.py
```

This will automatically download all required tools.

## Manual Setup

If automated setup fails, download these files manually:

### Required Files:
- **pngquant.exe** - Download from https://pngquant.org/
- **oxipng.exe** - Download from https://github.com/shssoichiro/oxipng/releases  
- **cjpeg.exe** - Download from https://github.com/mozilla/mozjpeg/releases
- **jpegtran.exe** - Download from https://github.com/mozilla/mozjpeg/releases

### File Structure:
```
tools/windows/
├── README.md      # This file
├── pngquant.exe   # Downloaded executable
├── oxipng.exe     # Downloaded executable  
├── cjpeg.exe      # Downloaded executable
└── jpegtran.exe   # Downloaded executable
```

## Important Notes

- ⚠️ These files are **NOT committed to git** (see .gitignore)
- ✅ Each developer downloads their own copies
- ✅ The build system automatically includes them in distributions
- ✅ Different developers can use different tool versions if needed