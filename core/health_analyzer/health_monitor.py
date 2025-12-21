import numpy as np
from datetime import datetime, timedelta
import psutil
import wmi
import logging
from collections import deque
from core.health_analyzer.risk_assessment import RiskAssessment
class HealthMonitor:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.wmi = wmi.WMI()
        self.risk_assessment = RiskAssessment()  # 初始化RiskAssessment实例
        # 初始化数据缓存
        self.temp_history = deque(maxlen=720)  # 5分钟一次，存储24小时
        self.io_history = deque(maxlen=720)
        self.smart_history = deque(maxlen=144)  # 每小时一次，存储6天
        
        # 预定义温度加速因子表
        self.temp_factor_table = {
            25: 1.0,    # 基准温度
            30: 1.1,
            35: 1.2,
            40: 1.4,
            45: 1.6,
            50: 1.9,
            55: 2.2,
            60: 2.6,
            65: 3.1,
            70: 3.7
        }
        
        # 初始化模型参数
        self.model_weights = {
            'wear_rate': 0.35,      # 增加基础磨损的权重
            'temp_effect': 0.25,    # 增加温度影响的权重
            'bad_blocks': 0.20,     # 保持坏块影响的权重
            'write_amp': 0.10,      # 降低写入放大的权重
            'io_stress': 0.10       # 降低IO压力的权重
        }
        
        # 健康状态阈值
        self.health_thresholds = {
            'critical': 60,  # 调整危险阈值
            'warning': 80    # 调整警告阈值
        }
        
        # 上次更新时间
        self.last_update = datetime.now()

    def get_temperature(self):
        """获取存储设备温度"""
        try:
            # 优先使用 ACPI 温度接口（多数 Windows 设备可用）
            try:
                acpi_wmi = wmi.WMI(namespace=r"root\WMI")
                for sensor in acpi_wmi.MSAcpi_ThermalZoneTemperature():
                    if hasattr(sensor, 'CurrentTemperature'):
                        # 原始值为 0.1K，需要转为摄氏度
                        temp_c = (sensor.CurrentTemperature / 10.0) - 273.15
                        # 过滤异常值（部分机器返回0或极端值）
                        if -40 < temp_c < 150:
                            return round(temp_c, 1)
            except Exception:
                # ACPI 接口不可用时继续尝试备用方式
                pass

            # 回退到传统 Win32_TemperatureProbe（很多设备不返回有效值）
            for disk in self.wmi.Win32_TemperatureProbe():
                if hasattr(disk, 'CurrentReading'):
                    temp_c = (disk.CurrentReading / 10.0) - 273.15
                    if -40 < temp_c < 150:
                        return round(temp_c, 1)
            return None
        except Exception as e:
            self.logger.error(f"获取温度失败: {str(e)}")
            return None

    def calculate_health_score(self, smart_data=None):
        """计算健康分数（适配现有调用，内部委托给RiskAssessment）"""
        if not smart_data:
            return 90  # 默认健康分
        # 调用RiskAssessment的分析和计算方法
        risk_factors = self.risk_assessment.analyze_smart_data(smart_data)
        return self.risk_assessment.calculate_health_score(risk_factors)

        # 补充calculate_next_maintenance_date（若缺失，避免后续错误）

    def calculate_next_maintenance_date(self):
        """计算下次维护时间（依赖健康分数）"""
        try:
            # 使用补充的calculate_health_score获取分数
            smart_data = self.get_smart_data()  # 若有获取SMART数据的方法，无则传None
            health_score = self.calculate_health_score(smart_data)
            if health_score >= 80:
                return datetime.now() + timedelta(days=90)
            elif health_score >= 60:
                return datetime.now() + timedelta(days=30)
            else:
                return datetime.now() + timedelta(days=7)
        except Exception as e:
            self.logger.error(f"计算维护时间失败：{str(e)}")
            return datetime.now() + timedelta(days=30)
    def get_io_stats(self):
        """获取IO统计信息"""
        try:
            io_counters = psutil.disk_io_counters()
            return {
                'read_bytes': io_counters.read_bytes,
                'write_bytes': io_counters.write_bytes,
                'read_count': io_counters.read_count,
                'write_count': io_counters.write_count,
                'read_time': io_counters.read_time,
                'write_time': io_counters.write_time
            }
        except Exception as e:
            self.logger.error(f"获取IO统计失败: {str(e)}")
            return None

    def calculate_wear_rate(self, smart_data):
        """计算磨损率指数"""
        try:
            if not smart_data:
                return 0.0
                
            # 获取关键指标
            power_on_hours = smart_data.get('power_on_hours', 0)
            pe_cycles = smart_data.get('program_fail_count', 0)
            reallocated_sectors = smart_data.get('reallocated_sector_count', 0)
            pending_sectors = smart_data.get('current_pending_sector', 0)
            
            # 基础磨损率（基于通电时间）
            base_wear = min(1.0, power_on_hours / (5 * 365 * 24))  # 5年寿命基准
            
            # PE循环磨损
            pe_wear = min(1.0, pe_cycles / 10000) if pe_cycles > 0 else 0
            
            # 扇区重分配影响
            sector_wear = min(1.0, (reallocated_sectors + pending_sectors) / 1000)
            
            # 综合磨损率（给予不同权重）
            total_wear = (base_wear * 0.4 + pe_wear * 0.3 + sector_wear * 0.3)
            
            return total_wear
            
        except Exception as e:
            self.logger.error(f"计算磨损率失败: {str(e)}")
            return 0.0

    def calculate_temperature_effect(self):
        """计算温度累积效应"""
        try:
            if not self.temp_history:
                return 0.0
                
            total_effect = 0.0
            base_temp = 25.0  # 基准温度
            samples = list(self.temp_history)
            
            # 计算最近6小时的温度影响
            recent_samples = samples[-72:] if len(samples) > 72 else samples
            recent_effect = 0.0
            
            for temp in recent_samples:
                if temp <= base_temp:
                    continue
                closest_temp = min(self.temp_factor_table.keys(), 
                                 key=lambda x: abs(x - temp))
                factor = self.temp_factor_table[closest_temp]
                recent_effect += (factor - 1.0)
            
            # 计算24小时的温度趋势
            if len(samples) >= 288:  # 至少12小时的数据
                temp_trend = np.polyfit(range(len(samples)), samples, 1)[0]
                trend_effect = max(0, temp_trend * 0.1)  # 上升趋势增加影响
            else:
                trend_effect = 0
            
            # 综合温度效应
            total_effect = (recent_effect / len(recent_samples) * 0.7 + 
                          trend_effect * 0.3)
            
            return min(1.0, total_effect)
            
        except Exception as e:
            self.logger.error(f"计算温度效应失败: {str(e)}")
            return 0.0

    def calculate_bad_blocks_trend(self, smart_data):
        """计算坏块增长趋势"""
        try:
            if not smart_data:
                return 0.0
                
            # 获取各类坏块数据
            reallocated = smart_data.get('reallocated_sector_count', 0)
            pending = smart_data.get('current_pending_sector', 0)
            uncorrectable = smart_data.get('offline_uncorrectable', 0)
            
            # 计算总坏块数
            total_bad = reallocated + pending + uncorrectable
            
            # 基础影响（基于总数）
            base_effect = min(1.0, np.log10(total_bad + 1) / 4)
            
            # 增长趋势影响
            if len(self.smart_history) >= 2:
                prev_data = self.smart_history[-2]
                if prev_data:
                    prev_total = (prev_data.get('reallocated_sector_count', 0) +
                                prev_data.get('current_pending_sector', 0) +
                                prev_data.get('offline_uncorrectable', 0))
                    growth_rate = (total_bad - prev_total) / max(1, prev_total)
                    trend_effect = min(1.0, growth_rate)
                else:
                    trend_effect = 0
            else:
                trend_effect = 0
            
            # 综合评分
            return min(1.0, base_effect * 0.7 + trend_effect * 0.3)
                
        except Exception as e:
            self.logger.error(f"计算坏块趋势失败: {str(e)}")
            return 0.0

    def calculate_write_amplification(self, smart_data):
        """计算写入放大系数"""
        try:
            if not smart_data:
                return 0.0
                
            # 获取写入数据
            host_writes = smart_data.get('host_writes', 0)
            nand_writes = smart_data.get('nand_writes', 0)
            
            if host_writes == 0:
                return 0.0
                
            # 计算写入放大系数
            waf = nand_writes / host_writes if host_writes > 0 else 1.0
            
            # 正常的WAF范围是1-3，超过3开始影响寿命
            if waf <= 3:
                return 0.0
            else:
                return min(1.0, (waf - 3) / 7)  # 最大考虑到WAF=10
            
        except Exception as e:
            self.logger.error(f"计算写入放大失败: {str(e)}")
            return 0.0

    def calculate_io_stress(self):
        """计算IO压力"""
        try:
            if not self.io_history:
                return 0.0
                
            recent_io = list(self.io_history)[-12:]  # 最近1小时的数据
            if not recent_io:
                return 0.0
            
            # 计算平均IO负载
            total_bytes = sum(io['read_bytes'] + io['write_bytes'] 
                            for io in recent_io)
            avg_bytes_per_5min = total_bytes / len(recent_io)
            
            # 计算IO突发程度
            io_peaks = [io['read_bytes'] + io['write_bytes'] for io in recent_io]
            peak_ratio = max(io_peaks) / (sum(io_peaks) / len(io_peaks))
            
            # 假设SATA SSD的理论带宽上限为550MB/s
            max_bytes_5min = 550 * 1024 * 1024 * 300  # 300秒
            
            # 综合评分（考虑平均负载和突发情况）
            base_stress = min(1.0, avg_bytes_per_5min / max_bytes_5min)
            peak_stress = min(1.0, (peak_ratio - 1) / 9)  # 最大考虑10倍突发
            
            return min(1.0, base_stress * 0.7 + peak_stress * 0.3)
            
        except Exception as e:
            self.logger.error(f"计算IO压力失败: {str(e)}")
            return 0.0

    def update(self, smart_data):
        """更新健康状态"""
        try:
            current_time = datetime.now()
            
            # 获取当前温度
            temperature = self.get_temperature()
            if temperature:
                self.temp_history.append(temperature)
            
            # 获取IO统计
            io_stats = self.get_io_stats()
            if io_stats:
                self.io_history.append(io_stats)
            
            # 如果有SMART数据，添加到历史记录
            if smart_data:
                self.smart_history.append(smart_data)
            
            # 计算各项指标
            wear_rate = self.calculate_wear_rate(smart_data)
            temp_effect = self.calculate_temperature_effect()
            bad_blocks = self.calculate_bad_blocks_trend(smart_data)
            write_amp = self.calculate_write_amplification(smart_data)
            io_stress = self.calculate_io_stress()
            
            # 计算综合健康分数
            factors = {
                'wear_rate': wear_rate,
                'temp_effect': temp_effect,
                'bad_blocks': bad_blocks,
                'write_amp': write_amp,
                'io_stress': io_stress
            }
            
            # 使用新的权重计算方式
            base_score = 100
            
            # 基础磨损扣分（最多扣25分）
            wear_deduction = wear_rate * 25
            
            # 温度影响扣分（最多扣25分）
            temp_deduction = temp_effect * 25
            
            # 坏块影响扣分（最多扣25分）
            bad_blocks_deduction = bad_blocks * 25
            
            # 写入放大扣分（最多扣25分）
            write_amp_deduction = write_amp * 25
            
            # IO压力扣分（最多扣25分）
            io_stress_deduction = io_stress * 25
            
            # 计算最终得分
            health_score = base_score - (
                wear_deduction +
                temp_deduction +
                bad_blocks_deduction +
                write_amp_deduction +
                io_stress_deduction
            )
            
            # 确保分数在0-100之间
            health_score = max(0, min(100, health_score))
            
            # 估算剩余寿命
            base_life = 5.0  # 基准寿命5年
            if health_score >= 90:
                life_factor = 1.2  # 优秀状态，延长20%
            elif health_score >= 80:
                life_factor = 1.0  # 正常状态
            elif health_score >= 60:
                life_factor = 0.8  # 轻微损耗
            elif health_score >= 40:
                life_factor = 0.5  # 明显损耗
            else:
                life_factor = 0.3  # 严重损耗
            
            estimated_life = base_life * life_factor * (health_score / 100)
            
            # 更新时间
            self.last_update = current_time
            
            # 返回完整的健康信息
            return {
                'score': health_score,
                'temperature': temperature,
                'factors': factors,
                'estimated_life': estimated_life,
                'last_update': current_time.strftime('%Y-%m-%d %H:%M:%S'),
                'deductions': {
                    'wear_rate': wear_deduction,
                    'temp_effect': temp_deduction,
                    'bad_blocks': bad_blocks_deduction,
                    'write_amp': write_amp_deduction,
                    'io_stress': io_stress_deduction
                }
            }
            
        except Exception as e:
            self.logger.error(f"更新健康状态时出错: {str(e)}")
            return None

    def get_remaining_tbw(self):
        """获取剩余可写入量（TBW）"""
        try:
            # 从SMART数据中获取总写入量和额定寿命写入量
            total_written = self.smart_history[-1].get('total_lba_written', 0) if self.smart_history else 0
            rated_tbw = self.get_rated_tbw()  # 获取额定TBW值
            
            # 计算剩余可写入量
            remaining = max(0, rated_tbw - (total_written / (1024 * 1024)))  # 转换为TB
            return remaining
        except Exception as e:
            self.logger.error(f"计算剩余可写入量时出错: {str(e)}")
            return 0
    
    def get_error_count_last_30_days(self):
        """获取最近30天的错误次数"""
        try:
            if not self.smart_history:
                return 0
            
            # 获取30天前的时间戳
            thirty_days_ago = datetime.now() - timedelta(days=30)
            
            # 统计错误次数
            error_count = 0
            for record in self.smart_history:
                if record.get('timestamp', datetime.now()) >= thirty_days_ago:
                    # 检查各种错误指标
                    error_count += record.get('raw_read_error_rate', 0)
                    error_count += record.get('reallocated_sector_count', 0)
                    error_count += record.get('current_pending_sector', 0)
                    
            return error_count
        except Exception as e:
            self.logger.error(f"获取错误次数时出错: {str(e)}")
            return 0
    
    def get_wear_leveling_index(self):
        """获取NAND磨损均衡指数"""
        try:
            if not self.smart_history:
                return 100
            
            # 获取最新的SMART数据
            latest_smart = self.smart_history[-1]
            
            # 计算磨损均衡度
            wear_leveling_count = latest_smart.get('wear_leveling_count', 100)
            if wear_leveling_count > 0:
                # 将原始值转换为百分比
                wear_index = min(100, max(0, wear_leveling_count))
                return wear_index
            return 100
        except Exception as e:
            self.logger.error(f"计算磨损均衡指数时出错: {str(e)}")
            return 100
    
    def get_power_loss_count(self):
        """获取每月突发断电次数"""
        try:
            if not self.smart_history:
                return 0
            
            # 获取最近一个月的数据
            one_month_ago = datetime.now() - timedelta(days=30)
            
            # 统计断电次数
            power_loss_count = 0
            for record in self.smart_history:
                if record.get('timestamp', datetime.now()) >= one_month_ago:
                    power_loss_count += record.get('power_loss_count', 0)
            
            return power_loss_count
        except Exception as e:
            self.logger.error(f"获取断电次数时出错: {str(e)}")
            return 0
    
    def get_performance_degradation(self):
        """计算性能衰减率"""
        try:
            if not self.smart_history or len(self.smart_history) < 2:
                return 0
            
            # 获取初始性能和当前性能
            initial_perf = self.smart_history[0].get('sequential_read_speed', 100)
            current_perf = self.smart_history[-1].get('sequential_read_speed', 100)
            
            if initial_perf > 0:
                degradation = ((initial_perf - current_perf) / initial_perf) * 100
                return max(0, min(100, degradation))
            return 0
        except Exception as e:
            self.logger.error(f"计算性能衰减率时出错: {str(e)}")
            return 0
    
    def calculate_next_maintenance_date(self):
        """计算下次维护建议时间"""
        try:
            # 基于当前健康状况计算下次维护时间
            current_score = self.calculate_health_score()
            
            # 根据健康分数确定检查间隔
            if current_score >= 90:
                interval = 180  # 半年
            elif current_score >= 80:
                interval = 90   # 3个月
            elif current_score >= 60:
                interval = 30   # 1个月
            else:
                interval = 7    # 1周
            
            next_date = datetime.now() + timedelta(days=interval)
            return next_date
        except Exception as e:
            self.logger.error(f"计算下次维护时间时出错: {str(e)}")
            return datetime.now() + timedelta(days=30)
    
    def get_rated_tbw(self):
        """获取设备额定TBW值"""
        try:
            # 这里应该从设备规格中获取实际的TBW值
            # 当前使用默认值作为示例
            return 600  # 默认600TB
        except Exception as e:
            self.logger.error(f"获取额定TBW值时出错: {str(e)}")
            return 300  # 保守估计 