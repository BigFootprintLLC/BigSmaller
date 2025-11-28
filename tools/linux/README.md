# Linux Tools for BigSmaller

To use BigSmaller on Linux, download the following tools and place them in this directory:

## Required Tools:

### pngquant
- **Download**: https://pngquant.org/
- **Package Manager**: `sudo apt install pngquant` (Ubuntu/Debian) or `sudo dnf install pngquant` (Fedora)
- **File**: `pngquant` (executable)

### oxipng  
- **Download**: https://github.com/shssoichiro/oxipng/releases
- **Package Manager**: `cargo install oxipng` (if Rust installed)
- **File**: `oxipng` (executable)

### mozjpeg (cjpeg/jpegtran)
- **Download**: https://github.com/mozilla/mozjpeg/releases
- **Build from source**: https://github.com/mozilla/mozjpeg
- **Files**: `cjpeg` and `jpegtran` (executables)

## File Structure:
```
linux/
├── pngquant
├── oxipng  
├── cjpeg
└── jpegtran
```

Make sure all files have executable permissions: `chmod +x *`