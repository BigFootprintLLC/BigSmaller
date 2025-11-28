"""
External tool management for BigSmaller.

This module handles path resolution, tool availability checking,
and subprocess execution for external optimization tools.
Supports Windows, Linux, and macOS platforms.
"""

import sys
import platform
import subprocess
from pathlib import Path
from typing import Dict, Union

from .exceptions import ToolNotFoundError, CompressionError


def get_base_dir() -> Path:
    """
    Get the base directory for the application.
    Handles both development and PyInstaller frozen executable cases.
    
    Returns:
        Path: Base directory where the application is running from
    """
    if getattr(sys, 'frozen', False):
        # PyInstaller frozen executable
        # sys._MEIPASS is the temporary directory where PyInstaller extracts files
        if hasattr(sys, '_MEIPASS'):
            return Path(sys._MEIPASS)
        else:
            # Fallback to executable directory
            return Path(sys.executable).parent
    else:
        # Development mode - use package directory
        # Go up one level from this module to get to the main package directory
        return Path(__file__).parent.parent


def get_platform_name() -> str:
    """
    Get the platform name for tool directory selection.
    
    Returns:
        Platform name: 'windows', 'linux', or 'macos'
        
    Raises:
        ToolNotFoundError: If platform is not supported
    """
    system = platform.system().lower()
    if system == "windows":
        return "windows"
    elif system == "linux":
        return "linux"
    elif system == "darwin":  # macOS
        return "macos"
    else:
        raise ToolNotFoundError(f"Unsupported platform: {platform.system()}", None)


def get_platform_tools_dir() -> Path:
    """
    Get the platform-specific tools directory.
    
    Returns:
        Path to platform-specific tools directory
    """
    base_dir = get_base_dir()
    platform_name = get_platform_name()
    return base_dir / "tools" / platform_name


def get_tool_name(base_name: str) -> str:
    """
    Get the platform-specific tool name.
    
    Args:
        base_name: Base name of the tool (without extension)
        
    Returns:
        Platform-specific tool name with appropriate extension
    """
    if platform.system() == "Windows":
        return f"{base_name}.exe"
    else:
        return base_name


def tool_path(tool_name: str) -> Path:
    """
    Resolve the path to an external tool executable.
    
    Args:
        tool_name: Name of the tool executable (e.g., 'pngquant.exe' or 'pngquant')
    
    Returns:
        Full path to the tool executable
    
    Raises:
        ToolNotFoundError: If the tool is not found in the platform-specific tools directory
    """
    base_name = tool_name.replace('.exe', '')
    
    platform_tool_name = get_tool_name(base_name)
    tools_dir = get_platform_tools_dir()
    tool_path_full = tools_dir / platform_tool_name
    
    if not tool_path_full.exists():
        raise ToolNotFoundError(platform_tool_name, tool_path_full)
    
    return tool_path_full


def check_required_tools() -> Dict[str, Dict[str, Union[bool, str, Path]]]:
    """
    Check if all required external tools are available.
    
    Returns:
        Dictionary mapping tool names to their availability status
    """
    required_tools = [
        "pngquant",
        "oxipng", 
        "cjpeg",
        "jpegtran"
    ]
    
    tool_status = {}
    for tool in required_tools:
        try:
            path = tool_path(tool)
            tool_status[tool] = {"available": True, "path": path}
        except ToolNotFoundError as e:
            tool_status[tool] = {"available": False, "error": str(e)}
    
    return tool_status


def run_tool(tool_name: str, *args: str, input_file: Path = None, 
             output_file: Path = None, capture_output: bool = True) -> subprocess.CompletedProcess:
    """
    Execute an external tool with the given arguments.
    
    Args:
        tool_name: Name of the tool executable (e.g., 'pngquant.exe')
        *args: Command line arguments to pass to the tool
        input_file: Input file path (optional)
        output_file: Output file path (optional)
        capture_output: Whether to capture stdout/stderr
    
    Returns:
        Result of the subprocess execution
    
    Raises:
        ToolNotFoundError: If the tool is not found
        CompressionError: If the tool execution fails
    """
    try:
        tool_exe = tool_path(tool_name)
    except ToolNotFoundError:
        raise ToolNotFoundError(tool_name, None)
    
    cmd = [str(tool_exe)] + list(args)
    
    if input_file:
        cmd.append(str(input_file))
    if output_file:
        cmd.append(str(output_file))
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=capture_output,
            text=True,
            check=True
        )
        return result
    except subprocess.CalledProcessError as e:
        error_msg = e.stderr if e.stderr else "Unknown error"
        raise CompressionError(
            file_path=input_file or "unknown", 
            tool_name=tool_name,
            error_message=error_msg
        )