"""
输入验证模块 - 防止路径遍历、命令注入等安全风险
"""

import os
import re
from pathlib import Path
from typing import Optional, Tuple, List
from dataclasses import dataclass


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    value: Optional[str] = None
    error: Optional[str] = None


class InputValidator:
    """输入验证器 - 提供多种安全验证功能"""

    # 危险字符模式
    DANGEROUS_CHARS = ['..', '~', '|', '&', ';', '$', '`', '(', ')', '{', '}', '[', ']']
    
    # 允许的路径字符（相对安全）
    SAFE_PATH_PATTERN = re.compile(r'^[a-zA-Z0-9_\-./\\:\s\u4e00-\u9fff]+$')
    
    # 路径遍历模式
    PATH_TRAVERSAL_PATTERNS = [
        r'\.\./',           # ../
        r'\.\.\\',          # ..\
        r'\.\.%2[fF]',      # ..%2f (URL encoded /)
        r'\.\.%5[cC]',      # ..%5c (URL encoded \)
    ]
    
    # 文件名危险字符
    UNSAFE_FILENAME_CHARS = ['<', '>', ':', '"', '|', '?', '*', '\x00']

    @classmethod
    def validate_path(cls, path: str, base_dir: Optional[str] = None) -> ValidationResult:
        """
        验证路径安全性
        
        Args:
            path: 待验证的路径
            base_dir: 可选的基础目录，用于确保路径不会逃逸
            
        Returns:
            ValidationResult: 验证结果
        """
        if not path:
            return ValidationResult(False, error="路径不能为空")
        
        # 检查路径长度
        if len(path) > 4096:
            return ValidationResult(False, error="路径长度超过限制")
        
        # 检查路径遍历攻击
        for pattern in cls.PATH_TRAVERSAL_PATTERNS:
            if re.search(pattern, path, re.IGNORECASE):
                return ValidationResult(False, error="检测到路径遍历攻击")
        
        # 检查空字节注入
        if '\x00' in path:
            return ValidationResult(False, error="路径包含非法字符")
        
        try:
            # 规范化路径
            normalized = os.path.normpath(path)
            
            # 如果提供了基础目录，确保路径在其范围内
            if base_dir:
                base_normalized = os.path.normpath(base_dir)
                full_path = os.path.normpath(os.path.join(base_dir, normalized))
                if not full_path.startswith(base_normalized):
                    return ValidationResult(False, error="路径逃逸基础目录")
                normalized = full_path
            
            return ValidationResult(True, value=normalized)
            
        except Exception as e:
            return ValidationResult(False, error=f"路径验证失败: {str(e)}")

    @classmethod
    def validate_filename(cls, filename: str) -> ValidationResult:
        """
        验证文件名安全性
        
        Args:
            filename: 待验证的文件名
            
        Returns:
            ValidationResult: 验证结果
        """
        if not filename:
            return ValidationResult(False, error="文件名不能为空")
        
        # 检查长度
        if len(filename) > 255:
            return ValidationResult(False, error="文件名过长")
        
        # 检查危险字符
        for char in cls.UNSAFE_FILENAME_CHARS:
            if char in filename:
                return ValidationResult(False, error=f"文件名包含非法字符: {repr(char)}")
        
        # 检查保留名称 (Windows)
        reserved_names = [
            'CON', 'PRN', 'AUX', 'NUL',
            'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
            'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
        ]
        base_name = os.path.splitext(filename.upper())[0]
        if base_name in reserved_names:
            return ValidationResult(False, error=f"文件名使用了系统保留名称: {base_name}")
        
        # 检查以点开头的隐藏文件（可选警告）
        if filename.startswith('.'):
            pass  # 允许但可以记录
        
        # 检查前后空格
        if filename != filename.strip():
            return ValidationResult(False, error="文件名不应包含前导或尾随空格")
        
        return ValidationResult(True, value=filename)

    @classmethod
    def validate_password(cls, password: str, min_length: int = 8) -> Tuple[bool, List[str]]:
        """
        验证密码强度
        
        Args:
            password: 待验证的密码
            min_length: 最小长度要求
            
        Returns:
            Tuple[bool, List[str]]: (是否通过, 问题列表)
        """
        issues = []
        
        if not password:
            return False, ["密码不能为空"]
        
        if len(password) < min_length:
            issues.append(f"密码长度需至少 {min_length} 位")
        
        if len(password) > 128:
            issues.append("密码长度不能超过 128 位")
        
        # 检查字符类型
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(not c.isalnum() for c in password)
        
        if not has_upper:
            issues.append("密码需包含大写字母")
        if not has_lower:
            issues.append("密码需包含小写字母")
        if not has_digit:
            issues.append("密码需包含数字")
        if not has_special:
            issues.append("密码需包含特殊字符")
        
        # 检查常见弱密码
        common_passwords = [
            'password', '123456', 'qwerty', 'admin', 'letmein',
            'welcome', 'monkey', 'dragon', 'password123'
        ]
        if password.lower() in common_passwords:
            issues.append("密码过于常见，请使用更强的密码")
        
        # 检查连续字符
        for i in range(len(password) - 2):
            if ord(password[i+1]) - ord(password[i]) == 1 and \
               ord(password[i+2]) - ord(password[i+1]) == 1:
                issues.append("密码不应包含连续字符序列")
                break
        
        return len(issues) == 0, issues

    @classmethod
    def validate_command_input(cls, input_str: str) -> ValidationResult:
        """
        验证命令输入安全性
        
        Args:
            input_str: 待验证的输入字符串
            
        Returns:
            ValidationResult: 验证结果
        """
        if not input_str:
            return ValidationResult(False, error="输入不能为空")
        
        # 检查命令注入危险字符
        dangerous_patterns = [
            (r'\|', "管道符"),
            (r'&&', "命令连接符"),
            (r'\|\|', "命令连接符"),
            (r';', "命令分隔符"),
            (r'\$\(', "命令替换"),
            (r'`', "命令替换"),
            (r'\$\{', "变量替换"),
            (r'>', "重定向符"),
            (r'<', "重定向符"),
        ]
        
        for pattern, desc in dangerous_patterns:
            if re.search(pattern, input_str):
                return ValidationResult(False, error=f"输入包含危险的{desc}")
        
        return ValidationResult(True, value=input_str)

    @classmethod
    def sanitize_input(cls, input_str: str, max_length: int = 1000) -> str:
        """
        清理输入字符串
        
        Args:
            input_str: 待清理的字符串
            max_length: 最大允许长度
            
        Returns:
            str: 清理后的字符串
        """
        if not input_str:
            return ""
        
        # 截断长度
        result = input_str[:max_length]
        
        # 移除控制字符（保留换行和制表符）
        result = ''.join(char for char in result 
                        if char >= ' ' or char in '\n\t\r')
        
        # 移除前后空白
        result = result.strip()
        
        return result

    @classmethod
    def validate_file_size(cls, size: int, max_size: int = 10 * 1024 * 1024 * 1024) -> ValidationResult:
        """
        验证文件大小是否在安全范围内
        
        Args:
            size: 文件大小（字节）
            max_size: 最大允许大小（默认10GB）
            
        Returns:
            ValidationResult: 验证结果
        """
        if size < 0:
            return ValidationResult(False, error="文件大小不能为负数")
        
        if size > max_size:
            max_size_gb = max_size / (1024 ** 3)
            return ValidationResult(False, error=f"文件大小超过限制 ({max_size_gb:.1f} GB)")
        
        return ValidationResult(True, value=str(size))


def validate_path(path: str, base_dir: Optional[str] = None) -> Tuple[bool, str]:
    """
    便捷函数：验证路径
    
    Args:
        path: 待验证的路径
        base_dir: 可选的基础目录
        
    Returns:
        Tuple[bool, str]: (是否有效, 规范化路径或错误消息)
    """
    result = InputValidator.validate_path(path, base_dir)
    return result.is_valid, result.value or result.error or ""


def validate_filename(filename: str) -> Tuple[bool, str]:
    """
    便捷函数：验证文件名
    
    Args:
        filename: 待验证的文件名
        
    Returns:
        Tuple[bool, str]: (是否有效, 文件名或错误消息)
    """
    result = InputValidator.validate_filename(filename)
    return result.is_valid, result.value or result.error or ""
