import os
import pathlib
from typing import Dict, List, Tuple
from dataclasses import dataclass
from collections import defaultdict

@dataclass
class FileInfo:
    path: str
    name: str
    size: int
    type: str
    last_modified: float

class FileAnalyzer:
    def __init__(self):
        self.file_types = defaultdict(list)
        self.total_size = 0
        self.type_sizes = defaultdict(int)
        self.all_files: List[FileInfo] = []
        
    def get_file_type(self, file_path: str) -> str:
        """获取文件类型"""
        ext = pathlib.Path(file_path).suffix.lower()
        if not ext:
            return "无扩展名"
        return ext[1:]  # 移除点号
    
    def analyze_directory(self, directory_path: str) -> None:
        """分析指定目录下的所有文件"""
        self.file_types.clear()
        self.total_size = 0
        self.type_sizes.clear()
        self.all_files.clear()
        
        for root, _, files in os.walk(directory_path):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    file_size = os.path.getsize(file_path)
                    file_type = self.get_file_type(file_path)
                    last_modified = os.path.getmtime(file_path)
                    
                    file_info = FileInfo(
                        path=file_path,
                        name=file,
                        size=file_size,
                        type=file_type,
                        last_modified=last_modified
                    )
                    
                    self.all_files.append(file_info)
                    self.file_types[file_type].append(file_info)
                    self.type_sizes[file_type] += file_size
                    self.total_size += file_size
                except (OSError, PermissionError):
                    continue
    
    def get_type_distribution(self) -> Dict[str, float]:
        """获取文件类型分布百分比"""
        if self.total_size == 0:
            return {}
        return {
            file_type: (size / self.total_size) * 100
            for file_type, size in self.type_sizes.items()
        }
    
    def get_files_by_type(self, file_type: str) -> List[FileInfo]:
        """获取指定类型的所有文件"""
        return sorted(
            self.file_types[file_type],
            key=lambda x: x.size,
            reverse=True
        )
    
    def get_optimization_suggestions(self) -> List[str]:
        """生成空间优化建议"""
        suggestions = []
        
        # 分析大文件
        large_files = sorted(
            self.all_files,
            key=lambda x: x.size,
            reverse=True
        )[:10]
        
        if large_files:
            suggestions.append("发现以下大文件可能占用较多空间：")
            for file in large_files:
                size_mb = file.size / (1024 * 1024)
                suggestions.append(f"- {file.name} ({size_mb:.2f} MB)")
        
        # 分析文件类型
        type_suggestions = {
            "mp4": "视频文件占用空间较大，建议将不常用的视频文件移动到外部存储设备",
            "zip": "存在大量压缩文件，建议解压后删除原始压缩包",
            "log": "日志文件可能占用大量空间，建议定期清理",
            "tmp": "临时文件可以安全删除以释放空间"
        }
        
        for file_type, suggestion in type_suggestions.items():
            if self.type_sizes[file_type] > 100 * 1024 * 1024:  # 大于100MB
                suggestions.append(suggestion)
        
        return suggestions

    def format_size(self, size: int) -> str:
        """将字节大小转换为人类可读格式"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} PB" 