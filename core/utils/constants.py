"""
Constants for storage-optimize application.

Contains application-wide constants including:
- Application metadata
- Default configurations
- Storage size units
- Common thresholds
"""

# Application metadata
APP_NAME = "storage-optimize"
APP_VERSION = "1.0.0"
APP_AUTHOR = "storage-optimize team"

# Logging defaults
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DEFAULT_LOG_FILE = "logs/storage_optimize.log"

# Storage size units (in bytes)
KB = 1024
MB = 1024 * KB
GB = 1024 * MB
TB = 1024 * GB
PB = 1024 * TB

# Size thresholds for categorization
SMALL_FILE_THRESHOLD = 1 * MB  # < 1MB
MEDIUM_FILE_THRESHOLD = 100 * MB  # 1MB - 100MB
LARGE_FILE_THRESHOLD = 1 * GB  # > 100MB

# Health status levels
HEALTH_EXCELLENT = "excellent"
HEALTH_GOOD = "good"
HEALTH_WARNING = "warning"
HEALTH_CRITICAL = "critical"

# SMART attribute thresholds
SMART_WARNING_THRESHOLD = 0.7  # 70% usage
SMART_CRITICAL_THRESHOLD = 0.9  # 90% usage

# Performance thresholds (in MB/s)
PERFORMANCE_EXCELLENT = 500  # MB/s
PERFORMANCE_GOOD = 300  # MB/s
PERFORMANCE_WARNING = 100  # MB/s

# Benchmark defaults
BENCHMARK_FILE_SIZE = 1 * GB
BENCHMARK_BLOCK_SIZE = 4 * KB
BENCHMARK_ITERATIONS = 5

# Supported storage types
STORAGE_TYPE_HDD = "HDD"
STORAGE_TYPE_SSD = "SSD"
STORAGE_TYPE_NVME = "NVMe"
STORAGE_TYPE_USB = "USB"
STORAGE_TYPE_UNKNOWN = "Unknown"

# Supported file systems
SUPPORTED_FILESYSTEMS = ["APFS", "HFS+", "exFAT", "FAT32", "NTFS", "EXT4", "XFS"]

# Report formats
REPORT_FORMAT_PDF = "pdf"
REPORT_FORMAT_HTML = "html"
REPORT_FORMAT_JSON = "json"

# Default paths
DEFAULT_REPORT_DIR = "reports"
DEFAULT_CACHE_DIR = ".cache"
DEFAULT_CONFIG_DIR = "config"
