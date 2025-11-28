# macOS Tools for BigSmaller

To use BigSmaller on macOS, download the following tools and place them in this directory:

## Required Tools:

### pngquant
- **Download**: https://pngquant.org/
- **Homebrew**: `brew install pngquant`
- **File**: `pngquant` (executable)

### oxipng
- **Download**: https://github.com/shssoichiro/oxipng/releases
- **Homebrew**: `brew install oxipng`
- **Cargo**: `cargo install oxipng` (if Rust installed)
- **File**: `oxipng` (executable)

### mozjpeg (cjpeg/jpegtran)
- **Download**: https://github.com/mozilla/mozjpeg/releases
- **Homebrew**: `brew install mozjpeg`
- **Files**: `cjpeg` and `jpegtran` (executables)

## File Structure:
```
macos/
├── pngquant
├── oxipng
├── cjpeg
└── jpegtran
```

Note: macOS may require you to allow the executables in System Preferences > Security & Privacy if downloaded directly.