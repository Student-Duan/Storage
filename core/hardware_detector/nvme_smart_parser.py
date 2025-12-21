import wmi
import logging
from typing import Dict, Optional, List
import win32com.client
import struct
import ctypes
from ctypes import windll, create_string_buffer, byref, sizeof, c_ulong

# NVMe Command Set定义
NVME_ADMIN_IDENTIFY = 0x06
NVME_ADMIN_GET_LOG_PAGE = 0x02
NVME_SMART_HEALTH_LOG_PAGE = 0x02

class NVME_PASS_THROUGH_IOCTL(ctypes.Structure):
    _fields_ = [
        ("SrbIoCtrl", ctypes.c_byte * 32),
        ("NVMeCmd", ctypes.c_byte * 64),
        ("DataBuffer", ctypes.c_byte * 4096),
        ("DataBufferLen", ctypes.c_ulong),
        ("ReturnBufferLen", ctypes.c_ulong),
        ("Status", ctypes.c_ulong)
    ]

class NvmeSmartParser:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.DEBUG)
        self.wmi = wmi.WMI()
        
        # NVMe SMART 属性定义
        self.nvme_attributes = {
            0x01: ("严重警告标志", "Critical Warning"),
            0x02: ("综合温度", "Composite Temperature"),
            0x03: ("可用备用空间", "Available Spare"),
            0x04: ("可用备用空间阈值", "Available Spare Threshold"),
            0x05: ("已用寿命百分比", "Percentage Used"),
            0x06: ("读取单位计数", "Data Units Read"),
            0x07: ("写入单位计数", "Data Units Written"),
            0x08: ("主机读命令计数", "Host Read Commands"),
            0x09: ("主机写命令计数", "Host Write Commands"),
            0x0A: ("控制器忙时间", "Controller Busy Time"),
            0x0B: ("启动-关闭循环次数", "Power Cycles"),
            0x0C: ("通电时间", "Power On Hours"),
            0x0D: ("不安全关机计数", "Unsafe Shutdowns"),
            0x0E: ("介质与数据完整性错误计数", "Media and Data Integrity Errors"),
            0x0F: ("错误日志项数", "Number of Error Information Log Entries")
        }

    def _send_nvme_command(self, device_handle, cmd_type, data_len=4096):
        """发送NVMe命令"""
        try:
            ioctl = NVME_PASS_THROUGH_IOCTL()
            ioctl.DataBufferLen = data_len
            
            # 设置NVMe命令
            if cmd_type == NVME_ADMIN_GET_LOG_PAGE:
                ioctl.NVMeCmd[0] = NVME_ADMIN_GET_LOG_PAGE  # CDW0: Opcode
                ioctl.NVMeCmd[1] = NVME_SMART_HEALTH_LOG_PAGE  # CDW10: Log Page ID
                ioctl.NVMeCmd[2] = (data_len // 4 - 1) << 16  # CDW10: Number of DWords
            elif cmd_type == NVME_ADMIN_IDENTIFY:
                ioctl.NVMeCmd[0] = NVME_ADMIN_IDENTIFY  # CDW0: Opcode
                ioctl.NVMeCmd[1] = 1  # CDW10: CNS=1 (Controller)
            
            # 发送IOCTL
            result = windll.kernel32.DeviceIoControl(
                device_handle,
                0x2D1400,  # IOCTL_SCSI_MINIPORT
                byref(ioctl),
                sizeof(NVME_PASS_THROUGH_IOCTL),
                byref(ioctl),
                sizeof(NVME_PASS_THROUGH_IOCTL),
                byref(c_ulong()),
                None
            )
            
            if result == 0:
                raise ctypes.WinError()
                
            return bytes(ioctl.DataBuffer[:data_len])
            
        except Exception as e:
            self.logger.error(f"发送NVMe命令时出错: {str(e)}")
            return None

    def get_nvme_smart_data(self, device_path: str) -> Optional[Dict]:
        """获取NVMe设备的SMART数据"""
        try:
            self.logger.info(f"开始获取NVMe设备 {device_path} 的SMART数据...")
            smart_data = {}
            
            # 获取设备基本信息
            device_found = False
            for disk in self.wmi.Win32_DiskDrive():
                if device_path.lower() in disk.Caption.lower():
                    device_found = True
                    device_id = disk.DeviceID
                    
                    # 打开设备句柄
                    handle = windll.kernel32.CreateFileW(
                        device_id,
                        0x80000000 | 0x40000000,  # GENERIC_READ | GENERIC_WRITE
                        0x1 | 0x2,  # FILE_SHARE_READ | FILE_SHARE_WRITE
                        None,
                        3,  # OPEN_EXISTING
                        0x80 | 0x40000000,  # FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OVERLAPPED
                        None
                    )
                    
                    if handle == -1:
                        self.logger.error("无法打开设备句柄")
                        return None
                        
                    try:
                        # 获取SMART数据
                        smart_data_raw = self._send_nvme_command(handle, NVME_ADMIN_GET_LOG_PAGE)
                        if not smart_data_raw:
                            self.logger.error("无法获取SMART数据")
                            return None
                            
                        # 解析SMART数据
                        smart_attrs = []
                        
                        # 解析关键属性
                        critical_warning = smart_data_raw[0]
                        temperature_k = struct.unpack("<H", smart_data_raw[1:3])[0]  # 开尔文温度
                        temperature = temperature_k - 273 if temperature_k >= 273 else temperature_k  # 转换为摄氏度
                        available_spare = smart_data_raw[3]
                        spare_threshold = smart_data_raw[4]
                        percentage_used = smart_data_raw[5]
                        data_units_read = struct.unpack("<Q", smart_data_raw[32:40])[0]
                        data_units_written = struct.unpack("<Q", smart_data_raw[40:48])[0]
                        host_reads = struct.unpack("<Q", smart_data_raw[48:56])[0]
                        host_writes = struct.unpack("<Q", smart_data_raw[56:64])[0]
                        controller_busy_time = struct.unpack("<Q", smart_data_raw[64:72])[0]
                        power_cycles = struct.unpack("<Q", smart_data_raw[72:80])[0]
                        power_on_hours = struct.unpack("<Q", smart_data_raw[80:88])[0]
                        unsafe_shutdowns = struct.unpack("<Q", smart_data_raw[88:96])[0]
                        media_errors = struct.unpack("<Q", smart_data_raw[96:104])[0]
                        num_err_log_entries = struct.unpack("<Q", smart_data_raw[104:112])[0]

                        # 状态判断逻辑
                        def get_status(value, thresholds, is_zero_normal=False):
                            if is_zero_normal and value == 0:
                                return "正常"
                            for threshold, status in thresholds:
                                if value <= threshold:
                                    return status
                            return "正常"

                        # 添加属性（匹配CrystalDiskInfo格式）
                        smart_attrs.extend([
                            {
                                'id': '01',
                                'name': "严重警告标志",
                                'raw_value': critical_warning,
                                'value': 100 if critical_warning == 0 else 0,
                                'worst': 100 if critical_warning == 0 else 0,
                                'thresh': 0,
                                'status': "正常" if critical_warning == 0 else "警告"
                            },
                            {
                                'id': '02',
                                'name': "综合温度",
                                'raw_value': temperature,
                                'value': 100 if temperature < 50 else max(0, 100 - (temperature - 50) * 2),
                                'worst': 100,
                                'thresh': 70,
                                'status': get_status(temperature, [(70, "警告"), (60, "注意")])
                            },
                            {
                                'id': '03',
                                'name': "可用备用空间",
                                'raw_value': available_spare,
                                'value': available_spare,
                                'worst': available_spare,
                                'thresh': spare_threshold,
                                'status': "警告" if available_spare < spare_threshold else "正常"
                            },
                            {
                                'id': '04',
                                'name': "可用备用空间阈值",
                                'raw_value': spare_threshold,
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': "正常"
                            },
                            {
                                'id': '05',
                                'name': "已用寿命百分比",
                                'raw_value': percentage_used,
                                'value': 100 - percentage_used,
                                'worst': 100 - percentage_used,
                                'thresh': 10,
                                'status': "警告" if percentage_used > 90 else "正常"
                            },
                            {
                                'id': '06',
                                'name': "读取单位计数",
                                'raw_value': data_units_read * 512000,  # 转换为字节
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': "正常"
                            },
                            {
                                'id': '07',
                                'name': "写入单位计数",
                                'raw_value': data_units_written * 512000,  # 转换为字节
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': "正常"
                            },
                            {
                                'id': '08',
                                'name': "主机读命令计数",
                                'raw_value': host_reads,
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': "正常"
                            },
                            {
                                'id': '09',
                                'name': "主机写命令计数",
                                'raw_value': host_writes,
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': "正常"
                            },
                            {
                                'id': '0A',
                                'name': "控制器忙时间",
                                'raw_value': controller_busy_time,
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': "正常"
                            },
                            {
                                'id': '0B',
                                'name': "启动-关闭循环次数",
                                'raw_value': power_cycles,
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': "正常"
                            },
                            {
                                'id': '0C',
                                'name': "通电时间",
                                'raw_value': power_on_hours,
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': "正常"
                            },
                            {
                                'id': '0D',
                                'name': "不安全关机计数",
                                'raw_value': unsafe_shutdowns,
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': get_status(unsafe_shutdowns, [(10, "警告")], True)
                            },
                            {
                                'id': '0E',
                                'name': "介质与数据完整性错误计数",
                                'raw_value': media_errors,
                                'value': 100 if media_errors == 0 else 0,
                                'worst': 100 if media_errors == 0 else 0,
                                'thresh': 0,
                                'status': get_status(media_errors, [(1, "错误")], True)
                            },
                            {
                                'id': '0F',
                                'name': "错误日志项数",
                                'raw_value': num_err_log_entries,
                                'value': 100,
                                'worst': 100,
                                'thresh': 0,
                                'status': get_status(num_err_log_entries, [(1, "警告")], True)
                            }
                        ])
                        
                        # 获取设备标识信息
                        identify_data = self._send_nvme_command(handle, NVME_ADMIN_IDENTIFY)
                        if identify_data:
                            try:
                                # 处理设备标识信息
                                model_bytes = identify_data[24:64]
                                serial_bytes = identify_data[4:24]
                                firmware_bytes = identify_data[64:72]
                                
                                # 移除空字节和不可打印字符
                                def clean_bytes(b):
                                    return bytes(x for x in b if x >= 32 and x < 127)
                                
                                model = clean_bytes(model_bytes).decode('ascii', errors='ignore').strip()
                                serial = clean_bytes(serial_bytes).decode('ascii', errors='ignore').strip()
                                firmware = clean_bytes(firmware_bytes).decode('ascii', errors='ignore').strip()
                                
                                smart_data['device_info'] = {
                                    'model': model,
                                    'serial': serial,
                                    'firmware': firmware,
                                    'capacity': f"{int(disk.Size) / (1024**3):.1f}GB",
                                    'interface': "NVM Express",
                                    'form_factor': "M.2" if "M.2" in disk.Caption else "Add-in Card",
                                    'temperature': temperature
                                }
                            except Exception as e:
                                self.logger.error(f"解析设备标识信息时出错: {str(e)}")
                                
                        smart_data['attributes'] = smart_attrs
                        
                        # 综合状态判断
                        overall_status = "正常"
                        if critical_warning != 0 or media_errors > 0:
                            overall_status = "错误"
                        elif any(attr['status'] == "警告" for attr in smart_attrs):
                            overall_status = "警告"
                        elif any(attr['status'] == "注意" for attr in smart_attrs):
                            overall_status = "注意"
                            
                        smart_data['smart_status'] = {
                            'passed': overall_status == "正常",
                            'message': f"设备状态{overall_status}"
                        }
                        
                    finally:
                        windll.kernel32.CloseHandle(handle)
                    break
            
            if not device_found:
                self.logger.error(f"未找到NVMe设备: {device_path}")
                return None
            
            return smart_data
            
        except Exception as e:
            self.logger.error(f"获取NVMe设备信息时出错: {str(e)}")
            self.logger.exception("详细错误信息:")
            return None

    def format_raw_value(self, value: int, attr_id: str) -> str:
        """格式化原始值显示"""
        try:
            if attr_id in ['06', '07']:  # 数据单位
                gb_value = value / (1024**3)
                if gb_value >= 1024:
                    return f"{gb_value/1024:.1f} TB"
                return f"{gb_value:.1f} GB"
            elif attr_id in ['0C']:  # 通电时间
                days = value // 24
                if days > 0:
                    return f"{days:,} 天 {value % 24} 小时"
                return f"{value:,} 小时"
            elif attr_id in ['02']:  # 温度
                return f"{value} °C"
            elif attr_id in ['03', '05']:  # 百分比
                return f"{value}%"
            elif attr_id in ['08', '09']:  # 命令计数
                if value >= 1000000000:
                    return f"{value/1000000000:.1f}B 次"
                elif value >= 1000000:
                    return f"{value/1000000:.1f}M 次"
                elif value >= 1000:
                    return f"{value/1000:.1f}K 次"
                return f"{value:,} 次"
            else:
                return f"{value:,}"
        except Exception as e:
            self.logger.error(f"格式化显示值时出错: {str(e)}")
            return str(value) 