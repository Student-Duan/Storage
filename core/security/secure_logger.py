"""
安全日志模块 - 防止敏感信息泄露
"""

import logging
import re
from typing import Optional, Dict, Any, Set
from functools import wraps
from pathlib import Path


class SensitiveDataFilter:
    """敏感数据过滤器"""
    
    # 默认敏感字段名
    DEFAULT_SENSITIVE_FIELDS = {
        'password', 'passwd', 'pwd', 'secret', 'token', 'api_key', 'apikey',
        'private_key', 'privatekey', 'credential', 'auth', 'session',
        'credit_card', 'creditcard', 'card_number', 'ssn', 'social_security',
        'serial', 'license', 'key', 'salt', 'iv', 'recovery_key'
    }
    
    # 敏感数据模式
    SENSITIVE_PATTERNS = [
        # 密码模式
        (r'password\s*[=:]\s*\S+', 'password=***'),
        (r'pwd\s*[=:]\s*\S+', 'pwd=***'),
        # API密钥
        (r'api[_-]?key\s*[=:]\s*\S+', 'api_key=***'),
        (r'token\s*[=:]\s*\S+', 'token=***'),
        # 私钥
        (r'private[_-]?key\s*[=:]\s*\S+', 'private_key=***'),
        # 信用卡号
        (r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b', '****-****-****-****'),
        # 邮箱（可选脱敏）
        (r'\b([a-zA-Z0-9_.+-]+)@([a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)\b', r'***@\2'),
        # 手机号
        (r'\b1[3-9]\d{9}\b', '1**********'),
        # 身份证号
        (r'\b\d{17}[\dXx]\b', '******************'),
        # Base64 编码的密钥（长字符串）
        (r'[A-Za-z0-9+/]{40,}={0,2}', '***BASE64_REDACTED***'),
    ]
    
    def __init__(self, additional_fields: Optional[Set[str]] = None):
        """
        初始化过滤器
        
        Args:
            additional_fields: 额外的敏感字段名集合
        """
        self.sensitive_fields = self.DEFAULT_SENSITIVE_FIELDS.copy()
        if additional_fields:
            self.sensitive_fields.update(additional_fields)
    
    def filter_message(self, message: str) -> str:
        """
        过滤消息中的敏感信息
        
        Args:
            message: 原始消息
            
        Returns:
            str: 过滤后的消息
        """
        result = message
        
        for pattern, replacement in self.SENSITIVE_PATTERNS:
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
        
        return result
    
    def filter_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        过滤字典中的敏感字段
        
        Args:
            data: 原始字典
            
        Returns:
            Dict[str, Any]: 过滤后的字典
        """
        result = {}
        for key, value in data.items():
            key_lower = key.lower().replace('-', '_')
            
            if key_lower in self.sensitive_fields:
                result[key] = '***REDACTED***'
            elif isinstance(value, dict):
                result[key] = self.filter_dict(value)
            elif isinstance(value, str):
                result[key] = self.filter_message(value)
            else:
                result[key] = value
        
        return result


class SecureFormatter(logging.Formatter):
    """安全日志格式化器"""
    
    def __init__(self, fmt: Optional[str] = None, datefmt: Optional[str] = None, 
                 filter: Optional[SensitiveDataFilter] = None):
        """
        初始化格式化器
        
        Args:
            fmt: 日志格式
            datefmt: 日期格式
            filter: 敏感数据过滤器
        """
        super().__init__(fmt, datefmt)
        self.filter = filter or SensitiveDataFilter()
    
    def format(self, record: logging.LogRecord) -> str:
        """
        格式化日志记录，过滤敏感信息
        
        Args:
            record: 日志记录
            
        Returns:
            str: 格式化后的日志
        """
        # 过滤消息
        if record.msg:
            record.msg = self.filter.filter_message(str(record.msg))
        
        # 过滤参数
        if record.args:
            if isinstance(record.args, dict):
                record.args = self.filter.filter_dict(record.args)
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    self.filter.filter_message(str(arg)) if isinstance(arg, str) else arg
                    for arg in record.args
                )
        
        return super().format(record)


class SecureLogger:
    """安全日志记录器"""
    
    _instances: Dict[str, 'SecureLogger'] = {}
    _filter = SensitiveDataFilter()
    
    def __new__(cls, name: str, level: int = logging.INFO):
        """单例模式"""
        if name not in cls._instances:
            instance = super().__new__(cls)
            instance._logger = logging.getLogger(name)
            instance._logger.setLevel(level)
            instance._setup_handlers()
            cls._instances[name] = instance
        return cls._instances[name]
    
    def _setup_handlers(self):
        """设置日志处理器"""
        if not self._logger.handlers:
            # 控制台处理器
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(SecureFormatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            ))
            self._logger.addHandler(console_handler)
    
    def add_file_handler(self, log_file: str, level: int = logging.DEBUG,
                        max_bytes: int = 10 * 1024 * 1024, backup_count: int = 5):
        """
        添加文件日志处理器
        
        Args:
            log_file: 日志文件路径
            level: 日志级别
            max_bytes: 单文件最大大小
            backup_count: 保留文件数量
        """
        from logging.handlers import RotatingFileHandler
        
        file_handler = RotatingFileHandler(
            log_file, maxBytes=max_bytes, backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(SecureFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
        ))
        self._logger.addHandler(file_handler)
    
    def _log(self, level: int, message: str, *args, **kwargs):
        """内部日志方法"""
        filtered_msg = self._filter.filter_message(message)
        self._logger.log(level, filtered_msg, *args, **kwargs)
    
    def debug(self, message: str, *args, **kwargs):
        self._log(logging.DEBUG, message, *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        self._log(logging.INFO, message, *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        self._log(logging.WARNING, message, *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        self._log(logging.ERROR, message, *args, **kwargs)
    
    def critical(self, message: str, *args, **kwargs):
        self._log(logging.CRITICAL, message, *args, **kwargs)
    
    def exception(self, message: str, *args, **kwargs):
        """记录异常信息"""
        filtered_msg = self._filter.filter_message(message)
        self._logger.exception(filtered_msg, *args, **kwargs)
    
    def log_operation(self, operation: str, details: Optional[Dict[str, Any]] = None,
                     success: bool = True, user: Optional[str] = None):
        """
        记录操作日志（审计日志）
        
        Args:
            operation: 操作名称
            details: 操作详情
            success: 是否成功
            user: 用户标识
        """
        log_data = {
            'operation': operation,
            'success': success,
            'user': user or 'system'
        }
        if details:
            log_data['details'] = self._filter.filter_dict(details)
        
        level = logging.INFO if success else logging.WARNING
        self._log(level, f"OPERATION: {log_data}")


def secure_log(func):
    """
    装饰器：安全记录函数调用
    
    自动过滤敏感参数并记录函数调用
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = SecureLogger(func.__module__)
        
        # 过滤参数
        filter_obj = SensitiveDataFilter()
        safe_kwargs = filter_obj.filter_dict(kwargs)
        
        logger.debug(f"Calling {func.__name__} with kwargs={safe_kwargs}")
        
        try:
            result = func(*args, **kwargs)
            logger.debug(f"{func.__name__} completed successfully")
            return result
        except Exception as e:
            logger.error(f"{func.__name__} failed: {type(e).__name__}")
            raise
    
    return wrapper


def get_secure_logger(name: str) -> SecureLogger:
    """
    获取安全日志记录器
    
    Args:
        name: 日志记录器名称
        
    Returns:
        SecureLogger: 安全日志记录器实例
    """
    return SecureLogger(name)
