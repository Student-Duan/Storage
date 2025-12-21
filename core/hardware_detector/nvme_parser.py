import logging
from typing import Dict, Optional

class NvmeParser:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def format_raw_value(self, raw_value: int, attr_id: str) -> str:
        """格式化NVMe原始值显示"""
        try:
            if attr_id in ['06', '07']:  # 数据单位
                gb_value = raw_value / (1024**3)
                if gb_value >= 1024:
                    return f"{gb_value/1024:.1f} TB"
                return f"{gb_value:.1f} GB"
            elif attr_id in ['0C']:  # 通电时间
                days = raw_value // 24
                if days > 0:
                    return f"{days:,} 天 {raw_value % 24} 小时"
                return f"{raw_value:,} 小时"
            elif attr_id in ['02']:  # 温度
                return f"{raw_value} °C"
            elif attr_id in ['03', '05']:  # 百分比
                return f"{raw_value}%"
            elif attr_id in ['08', '09']:  # 命令计数
                if raw_value >= 1000000000:
                    return f"{raw_value/1000000000:.1f}B 次"
                elif raw_value >= 1000000:
                    return f"{raw_value/1000000:.1f}M 次"
                elif raw_value >= 1000:
                    return f"{raw_value/1000:.1f}K 次"
                return f"{raw_value:,} 次"
            else:
                return f"{raw_value:,}"
        except Exception as e:
            self.logger.error(f"格式化显示值时出错: {str(e)}")
            return str(raw_value)
            
    def get_smart_data(self, device_path: str) -> Optional[Dict]:
        """获取NVMe设备的SMART数据"""
        try:
            self.logger.info(f"开始获取NVMe设备 {device_path} 的SMART数据...")
            
            # 使用NvmeSmartParser获取数据
            from .nvme_smart_parser import NvmeSmartParser
            nvme_parser = NvmeSmartParser()
            smart_data = nvme_parser.get_nvme_smart_data(device_path)
            
            if not smart_data:
                self.logger.error("无法获取NVMe SMART数据")
                return None
                
            return smart_data
            
        except Exception as e:
            self.logger.error(f"获取NVMe设备信息时出错: {str(e)}")
            self.logger.exception("详细错误信息:")
            return None 