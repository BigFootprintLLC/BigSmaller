"""
Custom exception classes for BigSmaller.
"""


class BigSmallerError(Exception):
    """Base exception class for BigSmaller."""
    pass


class ToolNotFoundError(BigSmallerError):
    """Raised when a required external tool is not found."""
    
    def __init__(self, tool_name, expected_path=None):
        self.tool_name = tool_name
        self.expected_path = expected_path
        
        if expected_path:
            message = f"Tool '{tool_name}' not found at {expected_path}"
        else:
            message = f"Tool '{tool_name}' not found"
            
        super().__init__(message)


class CompressionError(BigSmallerError):
    """Raised when image compression fails."""
    
    def __init__(self, file_path, tool_name, error_message=None):
        self.file_path = file_path
        self.tool_name = tool_name
        self.error_message = error_message
        
        message = f"Failed to compress '{file_path}' using {tool_name}"
        if error_message:
            message += f": {error_message}"
            
        super().__init__(message)


class InvalidFileFormatError(BigSmallerError):
    """Raised when attempting to compress an unsupported file format."""
    
    def __init__(self, file_path, supported_formats=None):
        self.file_path = file_path
        self.supported_formats = supported_formats or ["png", "jpg", "jpeg"]
        
        message = f"Unsupported file format: '{file_path}'"
        message += f". Supported formats: {', '.join(self.supported_formats)}"
        
        super().__init__(message)


class OutputDirectoryError(BigSmallerError):
    """Raised when there are issues with the output directory."""
    pass