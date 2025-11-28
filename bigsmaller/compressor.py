"""
Image compression functions for BigSmaller.

This module implements the core compression pipelines for PNG and JPEG images
using external optimization tools.
"""

import tempfile
from pathlib import Path
from typing import Tuple

from .tools import run_tool
from .exceptions import CompressionError, InvalidFileFormatError


def compress_png(input_file: Path, output_file: Path, png_quality: str = "65-80", 
                 verbose: bool = False) -> Tuple[int, int]:
    """
    Compress a PNG image using a two-stage pipeline: pngquant + oxipng.
    
    Args:
        input_file: Path to the input PNG file
        output_file: Path to the output PNG file
        png_quality: Quality range for pngquant (e.g., "65-80")
        verbose: Whether to print detailed processing information
    
    Returns:
        Tuple of (original_size, compressed_size) in bytes
    
    Raises:
        CompressionError: If compression fails
        InvalidFileFormatError: If input is not a PNG file
    """
    if not input_file.exists():
        raise CompressionError(input_file, "file validation", "Input file does not exist")
    
    if input_file.suffix.lower() != '.png':
        raise InvalidFileFormatError(input_file, ["png"])
    
    original_size = input_file.stat().st_size
    
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    if verbose:
        print(f"  Compressing PNG: {input_file.name}")
    
    try:
        # Stage 1: pngquant for lossy quantization
        temp_path = Path(tempfile.gettempdir()) / f"bigsmaller_{input_file.stem}_{id(input_file)}.png"
        
        try:
            # Run pngquant
            run_tool(
                "pngquant",
                f"--quality={png_quality}",
                "--speed", "1",
                "--force",
                "--output", str(temp_path),
                input_file=input_file
            )
            
            # Stage 2: oxipng for lossless optimization
            run_tool(
                "oxipng",
                "-o", "4",
                "--strip", "all",
                "--out", str(output_file),
                input_file=temp_path
            )
            
        finally:
            # Clean up temporary file
            if temp_path.exists():
                temp_path.unlink()
        
        compressed_size = output_file.stat().st_size
        
        if verbose:
            reduction = ((original_size - compressed_size) / original_size) * 100
            print(f"    {original_size:,} → {compressed_size:,} bytes ({reduction:.1f}% reduction)")
        
        return original_size, compressed_size
        
    except Exception as e:
        # Clean up output file if compression failed
        if output_file.exists():
            output_file.unlink()
        
        if isinstance(e, CompressionError):
            raise
        else:
            raise CompressionError(input_file, "PNG pipeline", str(e))


def compress_jpeg(input_file: Path, output_file: Path, jpg_quality: int = 75,
                  verbose: bool = False) -> Tuple[int, int]:
    """
    Compress a JPEG image using a two-stage pipeline: jpegtran + cjpeg.
    
    Args:
        input_file: Path to the input JPEG file
        output_file: Path to the output JPEG file  
        jpg_quality: JPEG quality (1-100)
        verbose: Whether to print detailed processing information
    
    Returns:
        Tuple of (original_size, compressed_size) in bytes
    
    Raises:
        CompressionError: If compression fails
        InvalidFileFormatError: If input is not a JPEG file
    """
    if not input_file.exists():
        raise CompressionError(input_file, "file validation", "Input file does not exist")
    
    if input_file.suffix.lower() not in ['.jpg', '.jpeg']:
        raise InvalidFileFormatError(input_file, ["jpg", "jpeg"])
    
    original_size = input_file.stat().st_size
    
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    if verbose:
        print(f"  Compressing JPEG: {input_file.name}")
    
    try:
        # Stage 1: jpegtran for lossless optimization + metadata stripping
        temp_path = Path(tempfile.gettempdir()) / f"bigsmaller_{input_file.stem}_{id(input_file)}.jpg"
        
        try:
            # Run jpegtran
            run_tool(
                "jpegtran",
                "-copy", "none",
                "-optimize", 
                "-progressive",
                "-outfile", str(temp_path),
                input_file=input_file
            )
            
            # Stage 2: cjpeg for recompression with quality setting
            run_tool(
                "cjpeg",
                "-quality", str(jpg_quality),
                "-progressive",
                "-optimize",
                "-outfile", str(output_file),
                input_file=temp_path
            )
            
        finally:
            # Clean up temporary file
            if temp_path.exists():
                temp_path.unlink()
        
        compressed_size = output_file.stat().st_size
        
        if verbose:
            reduction = ((original_size - compressed_size) / original_size) * 100
            print(f"    {original_size:,} → {compressed_size:,} bytes ({reduction:.1f}% reduction)")
        
        return original_size, compressed_size
        
    except Exception as e:
        # Clean up output file if compression failed
        if output_file.exists():
            output_file.unlink()
            
        if isinstance(e, CompressionError):
            raise
        else:
            raise CompressionError(input_file, "JPEG pipeline", str(e))
