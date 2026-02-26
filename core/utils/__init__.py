"""
Core utilities module for storage-optimize.

This module provides common utilities used across the application:
- logger: Logging configuration and helpers
- constants: Application-wide constants
"""

from .logger import get_logger, setup_logging
from .constants import (
    APP_NAME,
    APP_VERSION,
    DEFAULT_LOG_LEVEL,
    DEFAULT_LOG_FORMAT,
    DEFAULT_LOG_FILE,
    KB,
    MB,
    GB,
    TB,
    PB,
)

__all__ = [
    # Logger
    "get_logger",
    "setup_logging",
    # Constants
    "APP_NAME",
    "APP_VERSION",
    "DEFAULT_LOG_LEVEL",
    "DEFAULT_LOG_FORMAT",
    "DEFAULT_LOG_FILE",
    "KB",
    "MB",
    "GB",
    "TB",
    "PB",
]
