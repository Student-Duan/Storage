import logging

class HealthMonitor:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def calculate_health_score(self, smart_data):
        """计算设备健康评分"""
        try:
            if not smart_data or 'attributes' not in smart_data:
                return 100  # 如果没有SMART数据，返回默认值
                
            attributes = smart_data['attributes']
            total_score = 100
            deductions = 0
            
            # 定义各项指标的权重
            weights = {
                '01': 30,  # 严重警告标志
                '02': 10,  # 综合温度
                '03': 15,  # 可用备用空间
                '05': 20,  # 已用寿命百分比
                '0D': 10,  # 不安全关机计数
                '0E': 15   # 介质与数据完整性错误计数
            }
            
            for attr in attributes:
                attr_id = attr.get('id')
                if attr_id in weights:
                    value = attr.get('value', 100)
                    weight = weights[attr_id]
                    
                    if value < 100:
                        deduction = (100 - value) * (weight / 100)
                        deductions += deduction
            
            final_score = max(0, min(100, total_score - deductions))
            return round(final_score, 1)
            
        except Exception as e:
            self.logger.error(f"计算健康评分时出错: {str(e)}")
            return 100  # 发生错误时返回默认值 