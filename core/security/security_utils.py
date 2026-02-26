"""
安全模块测试和使用示例
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.security import (
    InputValidator,
    SecureLogger,
    get_secure_logger,
    SensitiveDataFilter,
    ErrorCategory,
    ErrorSeverity,
    handle_errors,
    safe_execute,
    StorageSecurityError,
    ValidationError,
    FileSystemError,
)


def test_input_validator():
    """测试输入验证器"""
    print("=" * 50)
    print("测试输入验证器")
    print("=" * 50)
    
    # 测试路径验证
    print("\n1. 路径验证测试:")
    test_paths = [
        "/home/user/documents",
        "../../../etc/passwd",  # 路径遍历攻击
        "/tmp/test\x00.txt",    # 空字节注入
        "C:\\Users\\Test\\Documents",
    ]
    
    for path in test_paths:
        result = InputValidator.validate_path(path)
        status = "✓ 有效" if result.is_valid else f"✗ 无效: {result.error}"
        print(f"  {path[:30]:30s} -> {status}")
    
    # 测试文件名验证
    print("\n2. 文件名验证测试:")
    test_filenames = [
        "document.pdf",
        "CON.txt",              # Windows保留名
        "file<name>.txt",       # 非法字符
        "   spaced.txt   ",     # 前后空格
    ]
    
    for filename in test_filenames:
        result = InputValidator.validate_filename(filename)
        status = "✓ 有效" if result.is_valid else f"✗ 无效: {result.error}"
        print(f"  {filename[:30]:30s} -> {status}")
    
    # 测试密码验证
    print("\n3. 密码强度验证测试:")
    test_passwords = [
        "123456",           # 弱密码
        "password",         # 常见密码
        "Abc123!@#",        # 较强密码
        "Str0ngP@ssw0rd!",  # 强密码
    ]
    
    for password in test_passwords:
        is_valid, issues = InputValidator.validate_password(password)
        status = "✓ 强密码" if is_valid else f"✗ 问题: {', '.join(issues)}"
        print(f"  {password[:20]:20s} -> {status}")


def test_secure_logger():
    """测试安全日志"""
    print("\n" + "=" * 50)
    print("测试安全日志")
    print("=" * 50)
    
    logger = get_secure_logger("test_module")
    
    # 测试敏感数据过滤
    print("\n1. 敏感数据过滤测试:")
    
    # 这些消息会自动过滤敏感信息
    logger.info("用户登录: password=secret123, token=abc123xyz")
    logger.info("API调用: api_key=sk-1234567890abcdef")
    
    # 测试字典过滤
    filter_obj = SensitiveDataFilter()
    data = {
        "username": "admin",
        "password": "secret123",
        "api_key": "sk-test-key",
        "email": "test@example.com",
        "normal_field": "normal value"
    }
    filtered = filter_obj.filter_dict(data)
    print("\n  原始数据:", data)
    print("  过滤后:", filtered)


def test_error_handler():
    """测试错误处理"""
    print("\n" + "=" * 50)
    print("测试错误处理")
    print("=" * 50)
    
    # 使用装饰器处理错误
    @handle_errors(category=ErrorCategory.FILE_SYSTEM, recovery_hint="请检查文件是否存在")
    def read_file_safely(filepath: str):
        with open(filepath, 'r') as f:
            return f.read()
    
    print("\n1. 文件操作错误测试:")
    try:
        read_file_safely("/nonexistent/file.txt")
    except StorageSecurityError as e:
        secure_error = e.to_secure_error()
        print(f"  错误代码: {secure_error.code}")
        print(f"  错误类别: {secure_error.category.value}")
        print(f"  严重程度: {secure_error.severity.name}")
        print(f"  用户消息: {secure_error.to_user_message()}")
    
    # 测试 safe_execute
    print("\n2. safe_execute 测试:")
    
    def risky_division(a, b):
        return a / b
    
    success, result = safe_execute(risky_division, 10, 2)
    print(f"  10 / 2 -> 成功: {success}, 结果: {result}")
    
    success, result = safe_execute(risky_division, 10, 0, default="计算错误")
    print(f"  10 / 0 -> 成功: {success}, 结果: {result}")


def test_sensitive_data_filter():
    """测试敏感数据过滤器"""
    print("\n" + "=" * 50)
    print("测试敏感数据过滤器")
    print("=" * 50)
    
    filter_obj = SensitiveDataFilter()
    
    test_messages = [
        "信用卡号: 6225-8801-2345-6789",
        "手机号: 13812345678",
        "邮箱: test.user@example.com",
        "身份证: 110101199001011234",
        "密码: password=MySecretPass123!",
        "API密钥: api_key=sk-proj-1234567890abcdefghijklmnopqrstuvwxyz",
    ]
    
    print("\n消息过滤测试:")
    for msg in test_messages:
        filtered = filter_obj.filter_message(msg)
        print(f"  原始: {msg}")
        print(f"  过滤: {filtered}")
        print()


if __name__ == "__main__":
    test_input_validator()
    test_secure_logger()
    test_error_handler()
    test_sensitive_data_filter()
    
    print("\n" + "=" * 50)
    print("所有测试完成!")
    print("=" * 50)
