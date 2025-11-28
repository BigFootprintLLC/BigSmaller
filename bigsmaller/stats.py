"""
Statistics tracking and reporting for BigSmaller.

This module handles compression statistics, progress tracking,
and summary report generation.
"""

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class FileStats:
    """Statistics for a single file compression operation."""
    input_file: Path
    output_file: Path
    original_size: int
    compressed_size: int
    compression_type: str  # "png", "jpeg", "copy"
    processing_time: float = 0.0
    
    @property
    def size_reduction(self) -> int:
        """Size reduction in bytes."""
        return self.original_size - self.compressed_size
    
    @property
    def compression_ratio(self) -> float:
        """Compression ratio as percentage (0-100)."""
        if self.original_size == 0:
            return 0.0
        return (self.size_reduction / self.original_size) * 100
    
    @property
    def size_ratio(self) -> float:
        """Final size as percentage of original (0-100)."""
        if self.original_size == 0:
            return 100.0
        return (self.compressed_size / self.original_size) * 100


@dataclass  
class CompressionStats:
    """Overall compression statistics for a batch operation."""
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    
    total_files_processed: int = 0
    png_files_processed: int = 0
    jpeg_files_processed: int = 0
    files_copied: int = 0
    files_failed: int = 0
    
    total_original_size: int = 0
    total_compressed_size: int = 0
    
    file_results: List[FileStats] = field(default_factory=list)
    failed_files: List[str] = field(default_factory=list)
    
    def add_file_result(self, file_stats: FileStats) -> None:
        """Add statistics for a processed file."""
        self.file_results.append(file_stats)
        self.total_files_processed += 1
        self.total_original_size += file_stats.original_size
        self.total_compressed_size += file_stats.compressed_size
        
        if file_stats.compression_type == "png":
            self.png_files_processed += 1
        elif file_stats.compression_type == "jpeg":
            self.jpeg_files_processed += 1
        elif file_stats.compression_type == "copy":
            self.files_copied += 1
    
    def add_failed_file(self, file_path: Path, error_message: str) -> None:
        """Record a failed file processing attempt."""
        self.files_failed += 1
        self.failed_files.append(f"{file_path}: {error_message}")
    
    def finish(self) -> None:
        """Mark the compression operation as finished."""
        self.end_time = time.time()
    
    @property
    def total_processing_time(self) -> float:
        """Total processing time in seconds."""
        end = self.end_time if self.end_time else time.time()
        return end - self.start_time
    
    @property
    def total_size_reduction(self) -> int:
        """Total size reduction in bytes."""
        return self.total_original_size - self.total_compressed_size
    
    @property
    def overall_compression_ratio(self) -> float:
        """Overall compression ratio as percentage."""
        if self.total_original_size == 0:
            return 0.0
        return (self.total_size_reduction / self.total_original_size) * 100
    
    @property
    def average_compression_ratio(self) -> float:
        """Average compression ratio across all compressed files."""
        compressed_files = [f for f in self.file_results if f.compression_type in ["png", "jpeg"]]
        if not compressed_files:
            return 0.0
        
        total_ratio = sum(f.compression_ratio for f in compressed_files)
        return total_ratio / len(compressed_files)


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string (e.g., "1.5 MB", "500 KB")
    """
    if size_bytes == 0:
        return "0 B"
    
    units = ["B", "KB", "MB", "GB", "TB"]
    unit_index = 0
    size = float(size_bytes)
    
    while size >= 1024.0 and unit_index < len(units) - 1:
        size /= 1024.0
        unit_index += 1
    
    if unit_index == 0:
        return f"{int(size)} {units[unit_index]}"
    else:
        return f"{size:.1f} {units[unit_index]}"


def print_compression_summary(stats: CompressionStats, verbose: bool = False, logger: logging.Logger = None) -> None:
    """
    Print a comprehensive summary of compression results.
    
    Args:
        stats: Compression statistics object
        verbose: Whether to show detailed per-file results
        logger: Logger instance for file logging
    """
    def output(msg: str):
        """Print and optionally log a message."""
        print(msg)
        if logger:
            logger.info(msg)
    
    output("\n" + "="*60)
    output("COMPRESSION SUMMARY")
    output("="*60)
    
    output(f"Files processed: {stats.total_files_processed}")
    if stats.png_files_processed > 0:
        output(f"  PNG files:     {stats.png_files_processed}")
    if stats.jpeg_files_processed > 0:
        output(f"  JPEG files:    {stats.jpeg_files_processed}")
    if stats.files_copied > 0:
        output(f"  Files copied:  {stats.files_copied}")
    if stats.files_failed > 0:
        output(f"  Files failed:  {stats.files_failed}")
    
    output("")
    
    output(f"Original size:    {format_file_size(stats.total_original_size)}")
    output(f"Compressed size:  {format_file_size(stats.total_compressed_size)}")
    output(f"Size reduction:   {format_file_size(stats.total_size_reduction)}")
    output(f"Compression:      {stats.overall_compression_ratio:.1f}%")
    
    output(f"Processing time:  {stats.total_processing_time:.1f} seconds")
    
    if stats.total_files_processed > 0:
        avg_time = stats.total_processing_time / stats.total_files_processed
        output(f"Average per file: {avg_time:.2f} seconds")
    
    if stats.failed_files:
        output("\nFAILED FILES:")
        for failure in stats.failed_files:
            fail_msg = f"  {failure}"
            print(fail_msg)
            if logger:
                logger.error(f"Failed: {failure}")
    
    if verbose and stats.file_results:
        output("\nDETAILED RESULTS:")
        for file_stat in stats.file_results:
            output(f"  {file_stat.input_file.name}:")
            output(f"    {format_file_size(file_stat.original_size)} -> {format_file_size(file_stat.compressed_size)}")
            output(f"    {file_stat.compression_ratio:.1f}% reduction ({file_stat.compression_type})")
    
    output("="*60)