"""
Performance testing module for storage devices.

Provides tools for:
- Performance benchmarks
- Read/write speed testing
- Latency measurement
- IOPS testing
"""

from .performance_test import PerformanceTest

__all__ = [
    "PerformanceTest",
]
