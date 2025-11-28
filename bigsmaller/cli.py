"""
Command-line interface for BigSmaller.

This module handles argument parsing, user interaction, and orchestrates
the main compression workflow.
"""

import argparse
import logging
import sys
from pathlib import Path

from . import __version__
from .tools import check_required_tools
from .walker import (
    find_all_files, create_output_path, 
    copy_non_image_file, prepare_output_directory, is_image_file
)
from .compressor import compress_png, compress_jpeg
from .stats import CompressionStats, FileStats, print_compression_summary
from .exceptions import (
    ToolNotFoundError, CompressionError, InvalidFileFormatError, 
    OutputDirectoryError
)


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        description="Compress PNG and JPEG images recursively using external optimization tools",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python bigsmaller.py photos/
  python bigsmaller.py input/ output/
  python bigsmaller.py photos/ --jpg-quality 85 --png-quality 60-85
  python bigsmaller.py input/ output/ --overwrite
        """
    )
    
    # Required arguments
    parser.add_argument(
        "input_path",
        type=Path,
        help="Input directory or file to compress"
    )
    
    # Optional arguments
    parser.add_argument(
        "output_path",
        type=Path,
        nargs="?",
        help="Output directory (default: <input>_compressed)"
    )
    
    parser.add_argument(
        "--jpg-quality",
        type=int,
        default=85,
        metavar="N",
        help="JPEG quality (1-100, default: 85)"
    )
    
    parser.add_argument(
        "--png-quality",
        type=str,
        default="70-95",
        metavar="MIN-MAX",
        help="PNG quality range (default: 70-95)"
    )
    
    parser.add_argument(
        "--recursive",
        action="store_true",
        default=True,
        help="Recursively process subdirectories (default: enabled)"
    )
    
    parser.add_argument(
        "--no-recursive",
        dest="recursive",
        action="store_false", 
        help="Only process files in the specified directory, not subdirectories"
    )
    
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite output directory if it exists"
    )
    
    parser.add_argument(
        "--copyalways",
        action="store_true",
        help="Copy original file if compression fails or results in larger file"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show detailed processing information"
    )
    
    parser.add_argument(
        "--log",
        nargs="?",
        const="bigsmaller.log",
        metavar="FILE",
        help="Write output to log file (default: bigsmaller.log in current directory)"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version=f"BigSmaller {__version__}"
    )
    
    return parser


def setup_logging(log_file: str = None) -> logging.Logger:
    """
    Configure logging for BigSmaller.
    
    This sets up cross-platform logging that works correctly on Windows,
    Linux, and macOS with proper encoding and line endings.
    
    Args:
        log_file: Path to log file, or None for console-only logging
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("bigsmaller")
    logger.setLevel(logging.INFO)
    
    logger.handlers.clear()
    
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    if log_file:
        log_path = Path(log_file)
        
        # Create parent directories if needed
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Use UTF-8 encoding for cross-platform compatibility
        file_handler = logging.FileHandler(
            log_path, 
            mode='a',  # Append mode
            encoding='utf-8'
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        logger.info(f"Logging to file: {log_path.absolute()}")
    
    return logger


def validate_arguments(args) -> str:
    """
    Validate command line arguments.
    
    Returns:
        Validated PNG quality string
        
    Raises:
        SystemExit: If validation fails
    """
    if not args.input_path.exists():
        print(f"Error: Input path '{args.input_path}' does not exist.", file=sys.stderr)
        sys.exit(1)
    
    # Validate JPEG quality
    if args.jpg_quality < 1 or args.jpg_quality > 100:
        print(f"Error: JPEG quality must be between 1-100, got {args.jpg_quality}", file=sys.stderr)
        sys.exit(1)
    
    # Parse and validate PNG quality range
    try:
        if "-" in args.png_quality:
            min_q, max_q = map(int, args.png_quality.split("-"))
            if not (0 <= min_q <= max_q <= 100):
                raise ValueError("PNG quality range must be between 0-100")
        else:
            min_q = max_q = int(args.png_quality)
            if not (0 <= min_q <= 100):
                raise ValueError("PNG quality must be between 0-100")
        return args.png_quality
    except ValueError as e:
        print(f"Error: Invalid PNG quality format '{args.png_quality}': {e}", file=sys.stderr)
        sys.exit(1)


def check_tools(verbose: bool = False) -> None:
    """
    Check for required external tools and exit if any are missing.
    
    Args:
        verbose: Whether to show detailed tool information
    """
    if verbose:
        print("Checking for required external tools...")
    
    tool_status = check_required_tools()
    missing_tools = [tool for tool, status in tool_status.items() if not status["available"]]
    
    if missing_tools:
        print("Error: Missing required external tools:", file=sys.stderr)
        for tool in missing_tools:
            print(f"  - {tool}: {tool_status[tool]['error']}", file=sys.stderr)
        print("\nPlease download and place the following tools in the tools/ directory:")
        print("  - pngquant.exe: https://pngquant.org/")
        print("  - oxipng.exe: https://github.com/shssoichiro/oxipng/releases")
        print("  - cjpeg.exe & jpegtran.exe: https://github.com/mozilla/mozjpeg/releases")
        sys.exit(1)
    
    if verbose:
        print("✓ All required tools found:")
        for tool, status in tool_status.items():
            print(f"  - {tool}: {status['path']}")
        print()


def process_files(input_path: Path, output_path: Path, args, verbose: bool = False, logger: logging.Logger = None, copyalways: bool = False) -> CompressionStats:
    """
    Process all files in the input path.
    
    Args:
        input_path: Input directory or file
        output_path: Output directory
        args: Parsed command line arguments
        verbose: Whether to show detailed processing information
        logger: Logger instance for file logging
        copyalways: Copy original file if compression fails or results in larger file
        
    Returns:
        Compression statistics
    """
    stats = CompressionStats()
    
    if input_path.is_file():
        input_root = input_path.parent
        all_files = [input_path]
    else:
        input_root = input_path
        all_files = list(find_all_files(input_path, recursive=args.recursive))
    
    if verbose:
        print(f"Processing {len(all_files)} files...\n")
    if logger:
        logger.info(f"Processing {len(all_files)} files...")
    
    for file_path in all_files:
        try:
            output_file = create_output_path(file_path, input_root, output_path)
            
            if is_image_file(file_path):
                if file_path.suffix.lower() == '.png':
                    original_size, compressed_size = compress_png(
                        file_path, output_file, args.png_quality, verbose
                    )
                    compression_type = "png"
                else:
                    original_size, compressed_size = compress_jpeg(
                        file_path, output_file, args.jpg_quality, verbose
                    )
                    compression_type = "jpeg"
                
                # Check for negative compression (file got larger)
                if compressed_size >= original_size:
                    if copyalways:
                        # Remove compressed file and copy original instead
                        if output_file.exists():
                            output_file.unlink()
                        copy_non_image_file(file_path, output_file, verbose=False)
                        
                        file_stats = FileStats(
                            input_file=file_path,
                            output_file=output_file,
                            original_size=original_size,
                            compressed_size=original_size,
                            compression_type="copy"
                        )
                        stats.add_file_result(file_stats)
                        
                        if verbose:
                            print(f"  Copied original (compression would increase size): {file_path.name}")
                        if logger:
                            logger.warning(f"Copied original {file_path.name}: compression would increase size ({original_size} -> {compressed_size} bytes)")
                    else:
                        # Treat as error - remove output file and record failure
                        if output_file.exists():
                            output_file.unlink()
                        error_msg = f"Compression would increase file size ({original_size} -> {compressed_size} bytes)"
                        if verbose:
                            print(f"  Failed: {file_path.name}: {error_msg}")
                        if logger:
                            logger.error(f"Failed {file_path.name}: {error_msg}")
                        stats.add_failed_file(file_path, error_msg)
                else:
                    file_stats = FileStats(
                        input_file=file_path,
                        output_file=output_file,
                        original_size=original_size,
                        compressed_size=compressed_size,
                        compression_type=compression_type
                    )
                    stats.add_file_result(file_stats)
                    
                    if logger:
                        reduction = ((original_size - compressed_size) / original_size * 100) if original_size > 0 else 0
                        logger.info(f"Compressed {file_path.name}: {original_size} -> {compressed_size} bytes ({reduction:.1f}% reduction)")
                
            else:
                # Copy non-image file unchanged
                file_size = copy_non_image_file(file_path, output_file, verbose)
                
                file_stats = FileStats(
                    input_file=file_path,
                    output_file=output_file,
                    original_size=file_size,
                    compressed_size=file_size,
                    compression_type="copy"
                )
                stats.add_file_result(file_stats)
                
                if logger:
                    logger.info(f"Copied {file_path.name}: {file_size} bytes (non-image)")
        
        except Exception as e:
            if copyalways:
                # Copy original file on error
                try:
                    copy_non_image_file(file_path, output_file, verbose=False)
                    file_size = file_path.stat().st_size
                    
                    file_stats = FileStats(
                        input_file=file_path,
                        output_file=output_file,
                        original_size=file_size,
                        compressed_size=file_size,
                        compression_type="copy"
                    )
                    stats.add_file_result(file_stats)
                    
                    if verbose:
                        print(f"  Copied original (compression failed): {file_path.name}: {e}")
                    if logger:
                        logger.warning(f"Copied original {file_path.name}: compression failed ({e})")
                except Exception as copy_error:
                    if verbose:
                        print(f"  Failed to process {file_path.name}: {e}")
                    if logger:
                        logger.error(f"Failed to process {file_path.name}: {e}")
                    stats.add_failed_file(file_path, str(e))
            else:
                if verbose:
                    print(f"  Failed to process {file_path.name}: {e}")
                if logger:
                    logger.error(f"Failed to process {file_path.name}: {e}")
                stats.add_failed_file(file_path, str(e))
    
    stats.finish()
    return stats


def main() -> None:
    """Main entry point for the CLI application."""
    parser = create_parser()
    args = parser.parse_args()
    
    png_quality = validate_arguments(args)
    
    logger = setup_logging(args.log)
    
    # Determine output path if not provided
    if args.output_path is None:
        if args.input_path.is_file():
            args.output_path = args.input_path.parent / f"{args.input_path.stem}_compressed"
        else:
            args.output_path = args.input_path.parent / f"{args.input_path.name}_compressed"
    
    # Print header
    header_lines = [
        "BigSmaller - Image Compression Tool",
        f"Input:  {args.input_path}",
        f"Output: {args.output_path}",
        f"JPEG quality: {args.jpg_quality}",
        f"PNG quality: {png_quality}",
        f"Recursive: {'Yes' if args.recursive else 'No (current directory only)'}",
    ]
    for line in header_lines:
        print(line)
        logger.info(line)
    print()
    
    check_tools(args.verbose)
    
    try:
        prepare_output_directory(args.output_path, args.overwrite)
    except OutputDirectoryError as e:
        error_msg = f"Error: {e}"
        print(error_msg, file=sys.stderr)
        logger.error(error_msg)
        sys.exit(1)
    
    # Process files
    try:
        stats = process_files(args.input_path, args.output_path, args, args.verbose, logger, args.copyalways)
    
        print_compression_summary(stats, args.verbose, logger)
        
        if stats.files_failed > 0:
            sys.exit(1)
        else:
            sys.exit(0)
            
    except KeyboardInterrupt:
        cancel_msg = "Operation cancelled by user."
        print(f"\n{cancel_msg}", file=sys.stderr)
        logger.warning(cancel_msg)
        sys.exit(1)
    except Exception as e:
        error_msg = f"Unexpected error: {e}"
        print(error_msg, file=sys.stderr)
        logger.error(error_msg)
        sys.exit(1)