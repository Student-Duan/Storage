"""
增强错误处理模块 - 提供安全的异常处理和错误报告
"""

import sys
import traceback
import functools
from typing import Optional, Callable, Any, Dict, Type, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime

from .secure_logger import get_secure_logger, secure_log


class ErrorCategory(Enum):
    """错误类别"""
    VALIDATION = "validation"      # 输入验证错误
    FILE_SYSTEM = "file_system"    # 文件系统错误
    CRYPTO = "crypto"              # 加密相关错误
    PERMISSION = "permission"      # 权限错误
    NETWORK = "network"            # 网络错误
    HARDWARE = "hardware"          # 硬件错误
    INTERNAL = "internal"          # 内部错误
    UNKNOWN = "unknown"            # 未知错误


class ErrorSeverity(Enum):
    """错误严重程度"""
    LOW = 1        # 低 - 可忽略或自动恢复
    MEDIUM = 2     # 中 - 需要用户干预
    HIGH = 3       # 高 - 功能受影响
    CRITICAL = 4   # 关键 - 系统不稳定


@dataclass
class SecureError:
    """安全错误对象"""
    category: ErrorCategory
    severity: ErrorSeverity
    message: str           # 用户友好的消息
    details: str           # 详细信息（不对外暴露）
    code: str              # 错误代码
    timestamp: datetime
    recoverable: bool      # 是否可恢复
    recovery_hint: Optional[str] = None  # 恢复建议

    def to_user_message(self) -> str:
        """转换为用户可见消息"""
        base = f"[{self.code}] {self.message}"
        if self.recovery_hint:
            base += f"\n建议: {self.recovery_hint}"
        return base


class StorageSecurityError(Exception):
    """存储安全基础异常"""
    
    def __init__(self, message: str, category: ErrorCategory = ErrorCategory.UNKNOWN,
                 severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                 recoverable: bool = False, recovery_hint: Optional[str] = None,
                 original_error: Optional[Exception] = None):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.recoverable = recoverable
        self.recovery_hint = recovery_hint
        self.original_error = original_error
        self.code = self._generate_code()
        self.timestamp = datetime.now()
    
    def _generate_code(self) -> str:
        """生成错误代码"""
        return f"ERR_{self.category.value.upper()}_{abs(hash(self.message)) % 10000:04d}"
    
    def to_secure_error(self) -> SecureError:
        """转换为安全错误对象"""
        return SecureError(
            category=self.category,
            severity=self.severity,
            message=self.message,
            details=str(self.original_error) if self.original_error else "",
            code=self.code,
            timestamp=self.timestamp,
            recoverable=self.recoverable,
            recovery_hint=self.recovery_hint
        )


class ValidationError(StorageSecurityError):
    """验证错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault('category', ErrorCategory.VALIDATION)
        kwargs.setdefault('severity', ErrorSeverity.LOW)
        kwargs.setdefault('recoverable', True)
        kwargs.setdefault('recovery_hint', '请检查输入是否正确')
        super().__init__(message, **kwargs)


class FileSystemError(StorageSecurityError):
    """文件系统错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault('category', ErrorCategory.FILE_SYSTEM)
        kwargs.setdefault('recoverable', True)
        super().__init__(message, **kwargs)


class CryptoError(StorageSecurityError):
    """加密错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault('category', ErrorCategory.CRYPTO)
        kwargs.setdefault('severity', ErrorSeverity.HIGH)
        kwargs.setdefault('recovery_hint', '请确认密码正确或文件未损坏')
        super().__init__(message, **kwargs)


class PermissionError(StorageSecurityError):
    """权限错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault('category', ErrorCategory.PERMISSION)
        kwargs.setdefault('recoverable', True)
        kwargs.setdefault('recovery_hint', '请检查文件/目录权限')
        super().__init__(message, **kwargs)


class HardwareError(StorageSecurityError):
    """硬件错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.setdefault('category', ErrorCategory.HARDWARE)
        kwargs.setdefault('severity', ErrorSeverity.HIGH)
        super().__init__(message, **kwargs)


class ErrorHandler:
    """错误处理器"""
    
    def __init__(self, logger_name: str = "error_handler"):
        self.logger = get_secure_logger(logger_name)
    
    def handle(self, error: Exception, context: Optional[Dict[str, Any]] = None,
               reraise: bool = False) -> SecureError:
        """
        处理异常
        
        Args:
            error: 异常对象
            context: 上下文信息
            reraise: 是否重新抛出
            
        Returns:
            SecureError: 安全错误对象
        """
        # 转换为安全错误
        if isinstance(error, StorageSecurityError):
            secure_error = error.to_secure_error()
        else:
            secure_error = self._convert_to_secure_error(error)
        
        # 记录日志
        self._log_error(secure_error, context)
        
        if reraise:
            raise error
        
        return secure_error
    
    def _convert_to_secure_error(self, error: Exception) -> SecureError:
        """将普通异常转换为安全错误"""
        error_mapping = {
            FileNotFoundError: (FileSystemError, ErrorSeverity.MEDIUM),
            PermissionError: (PermissionError, ErrorSeverity.MEDIUM),
            IsADirectoryError: (FileSystemError, ErrorSeverity.LOW),
            ValueError: (ValidationError, ErrorSeverity.LOW),
            TypeError: (ValidationError, ErrorSeverity.LOW),
            OSError: (FileSystemError, ErrorSeverity.HIGH),
        }
        
        error_class, severity = error_mapping.get(
            type(error), 
            (StorageSecurityError, ErrorSeverity.MEDIUM)
        )
        
        return SecureError(
            category=ErrorCategory.UNKNOWN if error_class == StorageSecurityError else 
                    ErrorCategory[error_class.__name__.replace('Error', '').upper()],
            severity=severity,
            message=self._get_user_message(error),
            details=self._get_safe_details(error),
            code=f"ERR_{type(error).__name__.upper()[:8]}_{abs(hash(str(error))) % 10000:04d}",
            timestamp=datetime.now(),
            recoverable=severity in (ErrorSeverity.LOW, ErrorSeverity.MEDIUM)
        )
    
    def _get_user_message(self, error: Exception) -> str:
        """获取用户友好的错误消息"""
        if isinstance(error, FileNotFoundError):
            return "指定的文件或目录不存在"
        elif isinstance(error, PermissionError):
            return "没有足够的权限执行此操作"
        elif isinstance(error, IsADirectoryError):
            return "操作目标是目录而非文件"
        elif isinstance(error, ValueError):
            return "输入值无效"
        elif isinstance(error, OSError):
            return "系统操作失败"
        else:
            return "操作过程中发生错误"
    
    def _get_safe_details(self, error: Exception) -> str:
        """获取安全的错误详情（移除敏感路径等）"""
        details = str(error)
        # 移除可能的绝对路径
        import re
        details = re.sub(r'/[\w/.-]+/', '/***/', details)
        details = re.sub(r'\\[\w\\.-]+\\', '\\***\\', details)
        return details
    
    def _log_error(self, error: SecureError, context: Optional[Dict[str, Any]] = None):
        """记录错误日志"""
        log_data = {
            'code': error.code,
            'category': error.category.value,
            'severity': error.severity.name,
            'message': error.message,
            'recoverable': error.recoverable
        }
        if context:
            log_data['context'] = context
        
        if error.severity in (ErrorSeverity.HIGH, ErrorSeverity.CRITICAL):
            self.logger.error(f"CRITICAL ERROR: {log_data}")
        else:
            self.logger.warning(f"ERROR: {log_data}")


def handle_errors(category: ErrorCategory = ErrorCategory.UNKNOWN,
                  severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                  recoverable: bool = False,
                  recovery_hint: Optional[str] = None,
                  reraise: bool = False):
    """
    装饰器：自动处理函数中的异常
    
    Args:
        category: 错误类别
        severity: 严重程度
        recoverable: 是否可恢复
        recovery_hint: 恢复提示
        reraise: 是否重新抛出异常
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            handler = ErrorHandler(func.__module__)
            try:
                return func(*args, **kwargs)
            except StorageSecurityError:
                raise  # 已经是安全异常，直接抛出
            except Exception as e:
                secure_error = handler.handle(
                    e, 
                    context={'function': func.__name__},
                    reraise=reraise
                )
                if reraise:
                    raise
                # 返回 None 或抛出包装后的异常
                raise StorageSecurityError(
                    secure_error.message,
                    category=secure_error.category,
                    severity=secure_error.severity,
                    recoverable=secure_error.recoverable,
                    recovery_hint=secure_error.recovery_hint,
                    original_error=e
                )
        return wrapper
    return decorator


def safe_execute(func: Callable, *args, default: Any = None,
                 log_errors: bool = True, **kwargs) -> Tuple[bool, Any]:
    """
    安全执行函数
    
    Args:
        func: 要执行的函数
        default: 失败时的默认返回值
        log_errors: 是否记录错误
        **kwargs: 函数参数
        
    Returns:
        Tuple[bool, Any]: (是否成功, 返回值或错误消息)
    """
    try:
        result = func(*args, **kwargs)
        return True, result
    except Exception as e:
        if log_errors:
            logger = get_secure_logger("safe_execute")
            logger.error(f"Safe execute failed for {func.__name__}: {type(e).__name__}")
        return False, default
