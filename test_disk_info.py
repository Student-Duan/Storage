import wmi
import psutil
import sys
from datetime import datetime
import time
import random
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                           QLabel, QProgressBar, QListWidget, QListWidgetItem)
from PyQt6.QtCore import QThread, pyqtSignal, Qt

def test_disk_info():
    print("开始测试磁盘信息获取...")
    print("-" * 50)
    
    try:
        # 初始化 WMI
        c = wmi.WMI()
        print("WMI 连接成功")
        
        # 测试物理磁盘信息
        print("\n1. 测试物理磁盘信息:")
        for disk in c.Win32_DiskDrive():
            print(f"设备名称: {disk.Caption}")
            print(f"序列号: {disk.SerialNumber}")
            print(f"固件版本: {disk.FirmwareRevision}")
            print(f"接口类型: {disk.InterfaceType}")
            print(f"大小: {int(disk.Size) / (1024**3):.2f} GB")
            print(f"媒体类型: {disk.MediaType}")
            print(f"SCSI逻辑单元: {disk.SCSILogicalUnit}")
            print(f"SCSI目标ID: {disk.SCSITargetId}")
            print(f"SCSI端口: {disk.SCSIPort}")
            print(f"SCSI总线: {disk.SCSIBus}")
            print(f"设备ID: {disk.DeviceID}")
            print(f"PNP设备ID: {disk.PNPDeviceID}")
            print("-" * 30)
        
        # 测试分区信息
        print("\n2. 测试分区信息:")
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                print(f"设备: {partition.device}")
                print(f"挂载点: {partition.mountpoint}")
                print(f"文件系统: {partition.fstype}")
                print(f"总容量: {usage.total / (1024**3):.2f} GB")
                print(f"已用空间: {usage.used / (1024**3):.2f} GB")
                print(f"可用空间: {usage.free / (1024**3):.2f} GB")
                print(f"使用率: {usage.percent}%")
                print("-" * 30)
            except Exception as e:
                print(f"获取分区 {partition.device} 信息失败: {str(e)}")
        
        print("\n测试完成!")
        
    except Exception as e:
        print(f"测试过程中出现错误: {str(e)}")
        print(f"错误类型: {type(e).__name__}")

class DiskMonitor:
    """磁盘监控类"""
    def __init__(self, device_path):
        self.device_path = self._get_disk_name(device_path)
        self.last_io_stats = None
        self.last_check_time = None
        print(f"监控设备: {self.device_path}")  # 调试信息
        
    def _get_disk_name(self, path):
        """获取正确的磁盘设备名称"""
        try:
            # 获取所有磁盘IO计数器
            disk_io = psutil.disk_io_counters(perdisk=True)
            # 打印所有可用的磁盘名称（调试用）
            print("可用的磁盘:", list(disk_io.keys()))
            
            # 对于Windows系统，通常是PhysicalDrive0, PhysicalDrive1等
            if path.startswith("C:"):
                for disk_name in disk_io.keys():
                    if "PhysicalDrive" in disk_name:
                        return disk_name
            return path
        except Exception as e:
            print(f"获取磁盘名称失败: {str(e)}")
            return path
        
    def get_smart_data(self):
        """模拟获取SMART数据"""
        return {
            'Temperature_Celsius': random.randint(30, 45),
            'Power_On_Hours': random.randint(1000, 5000),
            'Health_Status': random.choice(['良好', '正常', '注意']),
            'Wear_Leveling_Count': random.randint(80, 100),
            'Total_LBAs_Written': random.randint(1000000, 5000000),
            'Total_LBAs_Read': random.randint(2000000, 8000000),
        }
    
    def get_io_stats(self):
        """获取实时IO统计"""
        try:
            disk_io = psutil.disk_io_counters(perdisk=True)
            
            if self.device_path in disk_io:
                current_stats = disk_io[self.device_path]
                current_time = time.time()
                
                if self.last_io_stats and self.last_check_time:
                    time_diff = current_time - self.last_check_time
                    read_speed = (current_stats.read_bytes - self.last_io_stats.read_bytes) / time_diff
                    write_speed = (current_stats.write_bytes - self.last_io_stats.write_bytes) / time_diff
                    
                    stats = {
                        'read_speed': read_speed,
                        'write_speed': write_speed,
                        'read_bytes': current_stats.read_bytes,
                        'write_bytes': current_stats.write_bytes,
                        'busy_time': 0  # Windows下不使用此值
                    }
                else:
                    stats = {
                        'read_speed': 0,
                        'write_speed': 0,
                        'read_bytes': current_stats.read_bytes,
                        'write_bytes': current_stats.write_bytes,
                        'busy_time': 0  # Windows下不使用此值
                    }
                
                self.last_io_stats = current_stats
                self.last_check_time = current_time
                return stats
                
        except Exception as e:
            print(f"获取IO统计失败: {str(e)}")
        return None

class HealthAnalyzer:
    """健康状态分析类"""
    def __init__(self):
        self.health_history = []
        
    def analyze_smart_data(self, smart_data):
        """分析SMART数据并生成健康评分"""
        # 模拟健康评分计算
        base_score = 100
        
        # 温度评分 (理想温度30-40度)
        temp = smart_data.get('Temperature_Celsius', 35)
        if temp > 50:
            base_score -= 20
        elif temp > 45:
            base_score -= 10
            
        # 使用时间评分
        hours = smart_data.get('Power_On_Hours', 0)
        if hours > 4000:
            base_score -= 15
        elif hours > 2000:
            base_score -= 5
            
        # 写入量评分
        writes = smart_data.get('Total_LBAs_Written', 0)
        if writes > 4000000:
            base_score -= 10
            
        return max(0, min(100, base_score))
    
    def predict_health_trend(self, smart_data, health_score):
        """预测健康趋势"""
        self.health_history.append({
            'timestamp': datetime.now(),
            'score': health_score
        })
        
        # 保持最近30天的数据
        if len(self.health_history) > 30:
            self.health_history.pop(0)
            
        # 分析趋势
        if len(self.health_history) >= 7:
            recent_scores = [h['score'] for h in self.health_history[-7:]]
            avg_change = (recent_scores[-1] - recent_scores[0]) / 6
            
            if avg_change < -1:
                return "下降趋势", "建议关注设备状态"
            elif avg_change < -0.5:
                return "轻微下降", "建议定期检查"
            elif avg_change > 0.5:
                return "改善趋势", "设备状态良好"
            else:
                return "稳定", "设备运行正常"
                
        return "数据收集中", "需要更多数据来分析趋势"

class MonitorThread(QThread):
    """监控线程"""
    update_signal = pyqtSignal(dict)
    
    def __init__(self, disk_monitor, health_analyzer):
        super().__init__()
        self.disk_monitor = disk_monitor
        self.health_analyzer = health_analyzer
        self.running = True
        
    def run(self):
        while self.running:
            try:
                # 获取SMART数据
                smart_data = self.disk_monitor.get_smart_data()
                
                # 获取IO统计
                io_stats = self.disk_monitor.get_io_stats()
                
                # 计算健康评分
                health_score = self.health_analyzer.analyze_smart_data(smart_data)
                
                # 预测健康趋势
                trend, advice = self.health_analyzer.predict_health_trend(smart_data, health_score)
                
                # 发送更新信号
                self.update_signal.emit({
                    'smart_data': smart_data,
                    'io_stats': io_stats,
                    'health_score': health_score,
                    'trend': trend,
                    'advice': advice
                })
                
            except Exception as e:
                print(f"监控更新失败: {str(e)}")
                
            time.sleep(2)  # 每2秒更新一次
            
    def stop(self):
        self.running = False

class TestWindow(QMainWindow):
    """测试窗口"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("存储设备监控测试")
        self.setGeometry(100, 100, 400, 600)
        
        # 创建主窗口部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # 健康状态显示
        layout.addWidget(QLabel("健康状态"))
        self.health_progress = QProgressBar()
        self.health_progress.setRange(0, 100)
        layout.addWidget(self.health_progress)
        
        # 温度显示
        self.temp_label = QLabel("温度: --")
        layout.addWidget(self.temp_label)
        
        # 健康趋势显示
        self.trend_label = QLabel("趋势: 数据收集中")
        layout.addWidget(self.trend_label)
        
        # 建议显示
        self.advice_label = QLabel("建议: --")
        layout.addWidget(self.advice_label)
        
        # IO统计显示
        self.io_stats_label = QLabel("IO统计:")
        self.io_stats_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.io_stats_label.setStyleSheet("QLabel { background-color: #f0f0f0; padding: 10px; border-radius: 5px; }")
        self.io_stats_label.setMinimumHeight(100)
        layout.addWidget(self.io_stats_label)
        
        # 初始化监控组件
        self.disk_monitor = DiskMonitor("C:")  # 根据实际设备路径修改
        self.health_analyzer = HealthAnalyzer()
        
        # 启动监控线程
        self.monitor_thread = MonitorThread(self.disk_monitor, self.health_analyzer)
        self.monitor_thread.update_signal.connect(self.update_display)
        self.monitor_thread.start()
        
    def update_display(self, data):
        """更新显示"""
        # 更新健康评分
        self.health_progress.setValue(data['health_score'])
        
        # 更新温度
        if 'smart_data' in data:
            temp = data['smart_data'].get('Temperature_Celsius')
            self.temp_label.setText(f"温度: {temp}°C")
            
        # 更新趋势和建议
        self.trend_label.setText(f"趋势: {data['trend']}")
        self.advice_label.setText(f"建议: {data['advice']}")
        
        # 更新IO统计
        if 'io_stats' in data and data['io_stats']:
            stats = data['io_stats']
            io_text = (f"读取速度: {stats['read_speed']/1024/1024:.1f} MB/s\n"
                      f"写入速度: {stats['write_speed']/1024/1024:.1f} MB/s\n"
                      f"总读取: {stats['read_bytes']/1024/1024/1024:.1f} GB\n"
                      f"总写入: {stats['write_bytes']/1024/1024/1024:.1f} GB")
            self.io_stats_label.setText(io_text)
            
    def closeEvent(self, event):
        """关闭窗口时停止监控线程"""
        self.monitor_thread.stop()
        self.monitor_thread.wait()
        event.accept()

def main():
    app = QApplication(sys.argv)
    window = TestWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    main() 