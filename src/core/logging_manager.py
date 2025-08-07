"""
Centralized logging system for KODA VR Exporter
Provides consistent logging across all modules with proper error handling
"""

import logging
import sys
from pathlib import Path
from typing import Optional

# Global logger registry
_loggers = {}
_initialized = False


def setup_logging(level: str = "INFO", console_output: bool = True) -> None:
    """
    Initialize the logging system for the extension
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        console_output: Whether to output to console
    """
    global _initialized
    
    if _initialized:
        return
    
    # Configure root logger for the extension
    logger = logging.getLogger("koda_vr_exporter")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Console handler for Blender console
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)
        
        # Format for Blender console
        formatter = logging.Formatter(
            '[KODA VR] %(levelname)s - %(name)s: %(message)s'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # Prevent propagation to avoid Blender's logging interference
    logger.propagate = False
    
    _initialized = True
    logger.info("KODA VR Exporter logging system initialized")


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module
    
    Args:
        name: Module name (usually __name__)
        
    Returns:
        Logger instance for the module
    """
    if not _initialized:
        setup_logging()
    
    # Use short module names for cleaner output
    short_name = name.split('.')[-1] if '.' in name else name
    full_name = f"koda_vr_exporter.{short_name}"
    
    if full_name not in _loggers:
        _loggers[full_name] = logging.getLogger(full_name)
    
    return _loggers[full_name]


def log_exception(logger: logging.Logger, message: str, exc: Exception) -> None:
    """
    Log an exception with full traceback in debug mode
    
    Args:
        logger: Logger instance
        message: Context message
        exc: Exception to log
    """
    logger.error(f"{message}: {str(exc)}")
    if logger.isEnabledFor(logging.DEBUG):
        import traceback
        logger.debug(f"Full traceback:\n{traceback.format_exc()}")


class LogContext:
    """Context manager for scoped logging operations"""
    
    def __init__(self, logger: logging.Logger, operation: str):
        self.logger = logger
        self.operation = operation
    
    def __enter__(self):
        self.logger.info(f"Starting: {self.operation}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.logger.info(f"Completed: {self.operation}")
        else:
            self.logger.error(f"Failed: {self.operation} - {str(exc_val)}")
        return False  # Don't suppress exceptions