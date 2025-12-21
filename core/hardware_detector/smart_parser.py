import wmi
import logging
from typing import Dict, Optional, List
from dataclasses import dataclass
import subprocess
from datetime import datetime

@dataclass
class SmartAttribute:
    id: int
    name: str
    value: int
    worst: int
    thresh: int
    raw_value: int
    status: str
    description: str

class SmartParser:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.DEBUG)  # 设置为DEBUG级别以显示更多信息
        self.smart_attributes = {
            1: ("Raw_Read_Error_Rate", "读取错误率"),
            2: ("Throughput_Performance", "传输性能"),
            3: ("Spin_Up_Time", "启动时间"),
            4: ("Start_Stop_Count", "启停次数"),
            5: ("Reallocated_Sector_Ct", "重定位扇区计数"),
            7: ("Seek_Error_Rate", "寻道错误率"),
            8: ("Seek_Time_Performance", "寻道性能"),
            9: ("Power_On_Hours", "通电时间"),
            10: ("Spin_Retry_Count", "主轴重试次数"),
            11: ("Calibration_Retry_Count", "校准重试次数"),
            12: ("Power_Cycle_Count", "通电次数"),
            13: ("Read_Soft_Error_Rate", "软读取错误率"),
            170: ("Available_Reserved_Space", "可用保留空间"),
            171: ("Program_Fail_Count", "编程失败计数"),
            172: ("Erase_Fail_Count", "擦除失败计数"),
            173: ("Wear_Leveling_Count", "磨损均衡计数"),
            174: ("Unexpected_Power_Loss", "意外断电次数"),
            175: ("Program_Fail_Count_Chip", "芯片编程失败计数"),
            176: ("Erase_Fail_Count_Chip", "芯片擦除失败计数"),
            177: ("Wear_Leveling_Count", "磨损均衡计数"),
            178: ("Used_Reserved_Block_Count", "已用保留块计数"),
            179: ("Used_Reserved_Block_Count_Total", "总已用保留块"),
            180: ("Unused_Reserved_Block_Count_Total", "总未用保留块"),
            181: ("Program_Fail_Count_Total", "总编程失败计数"),
            182: ("Erase_Fail_Count", "擦除失败计数"),
            183: ("Runtime_Bad_Block", "运行时坏块"),
            184: ("End-to-End_Error", "端到端错误"),
            185: ("Head_Stability", "磁头稳定性"),
            186: ("Induced_Op_Vibration_Detection", "操作振动检测"),
            187: ("Reported_Uncorrectable_Errors", "不可修正错误数"),
            188: ("Command_Timeout", "命令超时"),
            189: ("High_Fly_Writes", "高飞写入"),
            190: ("Temperature_Celsius", "温度"),
            191: ("G-Sense_Error_Rate", "G-Sense错误率"),
            192: ("Power-Off_Retract_Count", "断电缩回计数"),
            193: ("Load_Cycle_Count", "加载周期计数"),
            194: ("Temperature_Celsius_2", "温度2"),
            195: ("Hardware_ECC_Recovered", "硬件ECC恢复"),
            196: ("Reallocation_Event_Count", "重分配事件计数"),
            197: ("Current_Pending_Sector", "当前待处理扇区"),
            198: ("Offline_Uncorrectable", "离线不可修正"),
            199: ("UDMA_CRC_Error_Count", "UDMA CRC错误计数"),
            200: ("Multi_Zone_Error_Rate", "多区域错误率"),
            201: ("Soft_Read_Error_Rate", "软读取错误率"),
            202: ("Data_Address_Mark_Errs", "数据地址标记错误"),
            223: ("Load_Retry_Count", "加载重试计数"),
            225: ("Load_Cycle_Count", "加载周期计数"),
            240: ("Head_Flying_Hours", "磁头飞行时间"),
            241: ("Total_LBAs_Written", "总写入扇区数"),
            242: ("Total_LBAs_Read", "总读取扇区数"),
            250: ("Read_Error_Retry_Rate", "读取错误重试率")
        }
        self.wmi = wmi.WMI()
        self.wmi_smart = wmi.WMI(namespace="root\\WMI")

    def check_and_enable_smart(self, device_path: str) -> bool:
        """检查并尝试启用设备的SMART功能"""
        try:
            self.logger.info(f"检查设备 {device_path} 的SMART功能状态...")
            
            # 使用PowerShell命令获取SMART状态
            # 获取设备的物理驱动器号
            physical_drive = None
            for disk in self.wmi.Win32_DiskDrive():
                if device_path.lower() in disk.Caption.lower():
                    physical_drive = disk.DeviceID.replace('\\\\.\\', '')
                    break
            
            if not physical_drive:
                self.logger.error(f"未找到设备 {device_path} 的物理驱动器号")
                return False
            
            # 使用smartctl检查SMART状态
            try:
                # 尝试使用smartctl工具
                cmd = f'smartctl -i {physical_drive}'
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                
                if "SMART support is: Available" in result.stdout:
                    self.logger.info("SMART功能可用")
                    
                    # 检查是否已启用
                    if "SMART support is: Enabled" in result.stdout:
                        self.logger.info("SMART功能已启用")
                        return True
                    else:
                        # 尝试启用SMART
                        self.logger.info("尝试启用SMART功能...")
                        cmd = f'smartctl -s on {physical_drive}'
                        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                        
                        if "SMART Enabled" in result.stdout:
                            self.logger.info("SMART功能已成功启用")
                            return True
                        else:
                            self.logger.error("无法启用SMART功能")
                            return False
                else:
                    self.logger.error("设备不支持SMART功能")
                    return False
                    
            except FileNotFoundError:
                self.logger.warning("未找到smartctl工具，尝试使用WMI方法...")
                
                # 使用WMI方法检查和启用SMART
                try:
                    for item in self.wmi_smart.MSStorageDriver_FailurePredictStatus():
                        if device_path.lower() in item.InstanceName.lower():
                            # SMART功能已经可用
                            self.logger.info("通过WMI检测到SMART功能可用")
                            return True
                    
                    self.logger.error("通过WMI未检测到SMART功能")
                    return False
                    
                except Exception as e:
                    self.logger.error(f"使用WMI检查SMART状态时出错: {str(e)}")
                    return False
            
        except Exception as e:
            self.logger.error(f"检查SMART功能时出错: {str(e)}")
            self.logger.exception("详细错误信息:")
            return False

    def get_smart_data(self, device_path: str) -> Optional[Dict]:
        """获取设备的SMART数据"""
        try:
            self.logger.info(f"开始获取设备 {device_path} 的SMART数据...")
            
            # 首先检查并尝试启用SMART功能
            if not self.check_and_enable_smart(device_path):
                self.logger.error("SMART功能未启用或不可用")
                return None
                
            smart_data = {}
            
            # 获取SMART状态
            try:
                smart_enabled = False
                self.logger.debug("尝试连接 WMI SMART 接口...")
                wmi_smart_items = self.wmi_smart.MSStorageDriver_FailurePredictStatus()
                self.logger.debug(f"获取到 {len(list(wmi_smart_items))} 个设备的SMART状态")
                
                for item in wmi_smart_items:
                    self.logger.debug(f"检查设备: {item.InstanceName}")
                    if device_path.lower() in item.InstanceName.lower():
                        smart_enabled = True
                        self.logger.info(f"找到匹配设备: {item.InstanceName}")
                        smart_data['smart_status'] = {
                            'passed': not item.PredictFailure,
                            'message': "设备状态正常" if not item.PredictFailure else "设备存在问题"
                        }
                        break
                
                if not smart_enabled:
                    self.logger.warning(f"未找到设备 {device_path} 的SMART状态信息")
                    self.logger.debug("可用设备列表:")
                    for disk in self.wmi.Win32_DiskDrive():
                        self.logger.debug(f"  - {disk.Caption} ({disk.DeviceID})")
                    return None
                    
            except Exception as e:
                self.logger.error(f"获取SMART状态时出错: {str(e)}")
                self.logger.exception("详细错误信息:")
                return None

            # 获取SMART属性数据
            try:
                attributes = []
                self.logger.debug("尝试获取SMART属性数据...")
                smart_items = self.wmi_smart.MSStorageDriver_FailurePredictData()
                self.logger.debug(f"获取到 {len(list(smart_items))} 个设备的SMART属性")
                
                for item in smart_items:
                    self.logger.debug(f"检查设备属性: {item.InstanceName}")
                    if device_path.lower() in item.InstanceName.lower():
                        self.logger.info(f"找到匹配设备属性: {item.InstanceName}")
                        vendor_data = item.VendorSpecific
                        self.logger.debug(f"原始数据长度: {len(vendor_data)}")
                        attributes = self._parse_vendor_data(vendor_data)
                        break
                
                if not attributes:
                    self.logger.warning(f"未找到设备 {device_path} 的SMART属性数据")
                    return None
                
                smart_data['attributes'] = attributes
                
            except Exception as e:
                self.logger.error(f"获取SMART属性数据时出错: {str(e)}")
                self.logger.exception("详细错误信息:")
                return None

            # 获取设备基本信息
            try:
                self.logger.debug("尝试获取设备基本信息...")
                found_device = False
                for disk in self.wmi.Win32_DiskDrive():
                    self.logger.debug(f"检查磁盘: {disk.Caption}")
                    if device_path.lower() in disk.Caption.lower():
                        found_device = True
                        self.logger.info(f"找到匹配设备: {disk.Caption}")
                        smart_data['device_info'] = {
                            'model': disk.Model,
                            'serial': disk.SerialNumber.strip() if disk.SerialNumber else 'Unknown',
                            'firmware': disk.FirmwareRevision.strip() if disk.FirmwareRevision else 'Unknown',
                            'capacity': f"{int(disk.Size) / (1024**3):.1f}GB",
                            'interface': disk.InterfaceType,
                            'form_factor': self._get_form_factor(disk),
                            'temperature': self._get_temperature(attributes),
                            'power_on_hours': self._get_power_on_hours(attributes),
                            'total_lba_written': self._get_total_lba_written(attributes),
                            'total_lba_read': self._get_total_lba_read(attributes),
                            'reallocated_sector_count': self._get_attribute_value(attributes, 5),
                            'current_pending_sector': self._get_attribute_value(attributes, 197),
                            'offline_uncorrectable': self._get_attribute_value(attributes, 198),
                            'udma_crc_error_count': self._get_attribute_value(attributes, 199)
                        }
                        break
                
                if not found_device:
                    self.logger.warning(f"未找到设备 {device_path} 的基本信息")
                    return None
                    
            except Exception as e:
                self.logger.error(f"获取设备基本信息时出错: {str(e)}")
                self.logger.exception("详细错误信息:")

            # 获取错误日志
            try:
                self.logger.debug("尝试获取错误日志...")
                error_log = []
                
                # 尝试获取SMART错误日志
                for item in self.wmi_smart.MSStorageDriver_FailurePredictData():
                    if device_path.lower() in item.InstanceName.lower():
                        vendor_data = item.VendorSpecific
                        if len(vendor_data) >= 512:  # 确保有足够的数据
                            # 解析错误日志数据
                            error_count = vendor_data[400]  # 错误日志计数通常在此位置
                            if error_count > 0:
                                for i in range(min(error_count, 5)):  # 最多显示5条错误记录
                                    offset = 401 + i * 20  # 每条错误记录20字节
                                    if offset + 20 <= len(vendor_data):
                                        error_data = vendor_data[offset:offset + 20]
                                        error_entry = self._parse_error_log_entry(error_data)
                                        if error_entry:
                                            error_log.append(error_entry)
                
                smart_data['error_log'] = error_log
                
            except Exception as e:
                self.logger.error(f"获取错误日志时出错: {str(e)}")
                self.logger.exception("详细错误信息:")
                smart_data['error_log'] = []
                
            return smart_data
            
        except Exception as e:
            self.logger.error(f"获取SMART数据时出错: {str(e)}")
            self.logger.exception("详细错误信息:")
            return None

    def _get_form_factor(self, disk):
        """获取硬盘形态"""
        size = disk.Size
        if "NVMe" in disk.Caption:
            return "M.2"
        elif size and int(size) < 1024**4:  # 小于1TB
            return "2.5\""
        else:
            return "3.5\""

    def _get_temperature(self, attributes):
        """从SMART属性中获取温度"""
        for attr in attributes:
            if attr['id'] in [190, 194]:
                return attr['value']
        return None

    def _get_power_on_hours(self, attributes):
        """从SMART属性中获取通电时间"""
        for attr in attributes:
            if attr['id'] == 9:
                return attr['raw_value']
        return None

    def _get_total_lba_written(self, attributes):
        """从SMART属性中获取总写入扇区数"""
        for attr in attributes:
            if attr['id'] == 241:
                return attr['raw_value']
        return None

    def _get_total_lba_read(self, attributes):
        """从SMART属性中获取总读取扇区数"""
        for attr in attributes:
            if attr['id'] == 242:
                return attr['raw_value']
        return None

    def _get_attribute_value(self, attributes, attr_id):
        """从SMART属性中获取指定ID的值"""
        for attr in attributes:
            if attr['id'] == attr_id:
                return attr['raw_value']
        return 0

    def _parse_vendor_data(self, vendor_data: List[int]) -> List[Dict]:
        """解析供应商特定的SMART数据"""
        attributes = []
        try:
            # SMART数据从第2个字节开始，每12个字节为一组
            for i in range(2, len(vendor_data), 12):
                if i + 12 > len(vendor_data):
                    break
                    
                attr_id = vendor_data[i]
                if attr_id == 0:
                    continue
                
                # 解析SMART属性值
                status = vendor_data[i + 1]
                value = vendor_data[i + 3]
                worst = vendor_data[i + 4]
                thresh = vendor_data[i + 5]
                raw_bytes = vendor_data[i + 6:i + 12]
                
                # 计算原始值（考虑大小端）
                raw_value = sum(b << (8 * j) for j, b in enumerate(raw_bytes))
                
                # 对于温度属性，使用原始值而不是标准化值
                if attr_id in [190, 194]:
                    value = raw_value & 0xFF  # 只使用第一个字节作为温度值
                
                # 创建属性对象
                attribute = SmartAttribute(
                    id=attr_id,
                    name=self._get_attribute_name(attr_id),
                    value=value,
                    worst=worst,
                    thresh=thresh,
                    raw_value=raw_value,
                    status=self._get_attribute_status(value, thresh),
                    description=self._get_attribute_description(attr_id)
                )
                
                attributes.append(vars(attribute))
                self.logger.debug(f"解析到SMART属性: ID={attr_id}, 名称={attribute.name}, 值={value}")
                
        except Exception as e:
            self.logger.error(f"解析供应商数据时出错: {str(e)}")
        
        return attributes

    def _get_attribute_name(self, attr_id: int) -> str:
        """获取属性名称"""
        return self.smart_attributes.get(attr_id, (f"Unknown_{attr_id}", f"未知属性 {attr_id}"))[1]

    def _get_attribute_description(self, attr_id: int) -> str:
        """获取属性描述"""
        return self.smart_attributes.get(attr_id, (f"Unknown_{attr_id}", f"未知属性 {attr_id}"))[1]

    def _get_attribute_status(self, value: int, thresh: int) -> str:
        """获取属性状态"""
        if thresh == 0:
            return "正常"
        elif value <= thresh:
            return "严重"
        elif value <= thresh + 10:
            return "警告"
        else:
            return "正常"

    def _parse_error_log_entry(self, error_data):
        """解析错误日志条目"""
        try:
            if len(error_data) < 20:
                return None
                
            # 解析错误日志数据
            # 错误日志格式可能因设备而异，这里使用一个通用格式
            error_type = error_data[0]
            error_status = error_data[1]
            sector = int.from_bytes(error_data[2:10], byteorder='little')
            timestamp = int.from_bytes(error_data[10:14], byteorder='little')
            
            # 转换错误类型
            error_types = {
                0x01: "读取错误",
                0x02: "写入错误",
                0x03: "通用错误",
                0x04: "错误纠正",
                0x05: "重映射事件",
                0x06: "扇区重定位",
                0x07: "设备错误",
                0x08: "数据完整性",
                0x09: "主机接口错误",
                0x0A: "设备内部错误"
            }
            
            # 转换错误状态
            error_statuses = {
                0x00: "已恢复",
                0x01: "正在处理",
                0x02: "未恢复",
                0x03: "未纠正",
                0xFF: "未知"
            }
            
            # 转换时间戳
            try:
                error_time = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
            except:
                error_time = "未知时间"
            
            return {
                'time': error_time,
                'error_type': error_types.get(error_type, f"未知错误(0x{error_type:02X})"),
                'status': error_statuses.get(error_status, "未知状态"),
                'sector': sector
            }
            
        except Exception as e:
            self.logger.error(f"解析错误日志条目时出错: {str(e)}")
            return None

if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 测试代码
    parser = SmartParser()
    smart_data = parser.get_smart_data("SAMSUNG MZ...")  # 替换为实际设备名称
    
    if smart_data:
        print("\n设备信息:")
        print(smart_data['device_info'])
        
        print("\nSMART状态:")
        print(smart_data['smart_status'])
        
        print("\nSMART属性:")
        for attr in smart_data.get('attributes', []):
            print(f"\n{attr['name']} (ID: {attr['id']}):")
            print(f"  当前值: {attr['value']}")
            print(f"  状态: {attr['status']}")
            print(f"  描述: {attr['description']}") 