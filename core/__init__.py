"""
Core package for storage-optimize application.

This package contains the main modules:
- utils: Common utilities (logging, constants)
- benchmark: Storage performance benchmarks
- hardware_detector: Device detection and SMART parsing
- health_analyzer: Device health monitoring and risk assessment
- performance: Performance testing tools
- report: Report generation (PDF, HTML)
"""

from .utils import (
    get_logger,
    setup_logging,
    APP_NAME,
    APP_VERSION,
)

# Module availability flags
__all__ = [
    # Utils
    "get_logger",
    "setup_logging",
    "APP_NAME",
    "APP_VERSION",
    # Subpackages (import lazily)
    "benchmark",
    "hardware_detector",
    "health_analyzer",
    "performance",
    "report",
    "utils",
]
