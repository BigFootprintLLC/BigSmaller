"""
Directory walking and file discovery for BigSmaller.

This module handles recursive directory traversal, file filtering,
and output directory structure creation.
"""

import shutil
from pathlib import Path
from typing import Generator

from .exceptions import InvalidFileFormatError, OutputDirectoryError


SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg'}


def is_image_file(file_path: Path) -> bool:
    """
    Check if a file is a supported image format.
    
    Args:
        file_path: Path to the file
        
    Returns:
        True if the file is a supported image format
    """
    return file_path.suffix.lower() in SUPPORTED_EXTENSIONS


def find_image_files(input_path: Path, recursive: bool = True) -> Generator[Path, None, None]:
    """
    Find all supported image files in the input path.
    
    Args:
        input_path: Directory or file path to search
        recursive: Whether to search recursively in subdirectories
        
    Yields:
        Path objects for each supported image file found
        
    Raises:
        FileNotFoundError: If input path doesn't exist
    """
    if not input_path.exists():
        raise FileNotFoundError(f"Input path does not exist: {input_path}")
    
    if input_path.is_file():
        if is_image_file(input_path):
            yield input_path
        return
    
    if recursive:
        pattern = "**/*"
    else:
        pattern = "*"
    
    for file_path in input_path.glob(pattern):
        if file_path.is_file() and is_image_file(file_path):
            yield file_path


def find_all_files(input_path: Path, recursive: bool = True) -> Generator[Path, None, None]:
    """
    Find all files in the input path (including non-image files).
    
    Args:
        input_path: Directory or file path to search
        recursive: Whether to search recursively in subdirectories
        
    Yields:
        Path objects for each file found
        
    Raises:
        FileNotFoundError: If input path doesn't exist
    """
    if not input_path.exists():
        raise FileNotFoundError(f"Input path does not exist: {input_path}")
    
    if input_path.is_file():
        yield input_path
        return
    
    if recursive:
        pattern = "**/*"
    else:
        pattern = "*"
    
    for file_path in input_path.glob(pattern):
        if file_path.is_file():
            yield file_path


def create_output_path(input_file: Path, input_root: Path, output_root: Path) -> Path:
    """
    Create the corresponding output path for an input file.
    
    Args:
        input_file: Path to the input file
        input_root: Root directory of the input
        output_root: Root directory for output
        
    Returns:
        Path where the output file should be saved
    """
    try:
        relative_path = input_file.relative_to(input_root)
    except ValueError:
        relative_path = input_file.name
    
    return output_root / relative_path


def copy_non_image_file(input_file: Path, output_file: Path, verbose: bool = False) -> int:
    """
    Copy a non-image file to the output directory unchanged.
    
    Args:
        input_file: Path to the input file
        output_file: Path to the output file
        verbose: Whether to print detailed information
        
    Returns:
        Size of the copied file in bytes
    """
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    if verbose:
        print(f"  Copying: {input_file.name}")
    
    shutil.copy2(input_file, output_file)
    return input_file.stat().st_size


def prepare_output_directory(output_path: Path, overwrite: bool = False) -> None:
    """
    Prepare the output directory for compression.
    
    Args:
        output_path: Path to the output directory
        overwrite: Whether to overwrite existing directory
        
    Raises:
        OutputDirectoryError: If directory exists and overwrite is False
    """
    if output_path.exists():
        if not overwrite:
            raise OutputDirectoryError(
                f"Output directory '{output_path}' already exists. "
                "Use --overwrite to replace it."
            )
        
        if output_path.is_dir():
            shutil.rmtree(output_path)
        else:
            output_path.unlink()
    
    output_path.mkdir(parents=True, exist_ok=True)


def count_files_by_type(input_path: Path) -> dict:
    """
    Count files by type in the input path.
    
    Args:
        input_path: Directory or file path to analyze
        
    Returns:
        Dictionary with file counts by extension
    """
    counts = {}
    
    for file_path in find_all_files(input_path):
        ext = file_path.suffix.lower()
        if not ext:
            ext = "no_extension"
        
        counts[ext] = counts.get(ext, 0) + 1
    
    return counts