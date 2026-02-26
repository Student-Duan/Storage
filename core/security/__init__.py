"""
安全模块 - 提供输入验证、安全日志、错误处理等安全功能

使用示例:
    from core.security import InputValidator, SecureLogger, handle_errors
    
    # 输入验证
    is_valid, path = InputValidator.validate_path(user_input)
    
    # 安全日志
    logger = SecureLogger("my_module")
    logger.info("Operation completed", user_id=123)
    
    # 错误处理
    @handle_errors(category=ErrorCategory.FILE_SYSTEM)
    def my_function():
        ...
"""

from .input_validator import (
    InputValidator,
    ValidationResult,
    validate_path,
    validate_filename,
)

from .secure_logger import (
    SecureLogger,
    SecureFormatter,
    SensitiveDataFilter,
    get_secure_logger,
    secure_log,
)

from .error_handler import (
    ErrorCategory,
    ErrorSeverity,
    SecureError,
    StorageSecurityError,
    ValidationError,
    FileSystemError,
    CryptoError,
    PermissionError,
    HardwareError,
    ErrorHandler,
    handle_errors,
    safe_execute,
)

from .secret_zone import (
    SecretZoneCrypto,
    EncryptResult,
    validate_password_strength,
    read_recovery_key,
)

__all__ = [
    # 输入验证
    'InputValidator',
    'ValidationResult',
    'validate_path',
    'validate_filename',
    
    # 安全日志
    'SecureLogger',
    'SecureFormatter',
    'SensitiveDataFilter',
    'get_secure_logger',
    'secure_log',
    
    # 错误处理
    'ErrorCategory',
    'ErrorSeverity',
    'SecureError',
    'StorageSecurityError',
    'ValidationError',
    'FileSystemError',
    'CryptoError',
    'PermissionError',
    'HardwareError',
    'ErrorHandler',
    'handle_errors',
    'safe_execute',
    
    # 加密
    'SecretZoneCrypto',
    'EncryptResult',
    'validate_password_strength',
    'read_recovery_key',
]
