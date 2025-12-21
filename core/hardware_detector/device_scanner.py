import wmi
import win32com.client
import logging
from typing import Dict, List, Optional

class StorageDevice:
    def __init__(self, caption: str, interface_type: str, media_type: str, size: int):
        self.caption = caption
        self.interface_type = interface_type
        self.media_type = media_type
        self.size = size
        self.health_score = 100
        self.temperature = 0
        self.smart_data = {}
        self.device_path = None
        self.serial_number = None
        self.firmware_version = None
        self.model = None

class DeviceScanner:
    def __init__(self):
        self.wmi = wmi.WMI()
        self.logger = logging.getLogger(__name__)

    def scan_storage_devices(self) -> List[StorageDevice]:
        """
        扫描系统中的所有存储设备
        返回: StorageDevice对象列表
        """
        try:
            devices = []
            # 使用WMI查询存储设备信息
            disk_drives = self.wmi.query(
                "SELECT Caption, InterfaceType, MediaType, Size, DeviceID, SerialNumber, FirmwareRevision, Model FROM Win32_DiskDrive"
            )
            
            for disk in disk_drives:
                device = StorageDevice(
                    caption=disk.Caption,
                    interface_type=disk.InterfaceType if hasattr(disk, 'InterfaceType') else 'Unknown',
                    media_type=disk.MediaType if hasattr(disk, 'MediaType') else 'Unknown',
                    size=int(disk.Size) if hasattr(disk, 'Size') else 0
                )
                # 添加额外属性
                device.device_path = disk.DeviceID if hasattr(disk, 'DeviceID') else None
                device.serial_number = disk.SerialNumber.strip() if hasattr(disk, 'SerialNumber') and disk.SerialNumber else None
                device.firmware_version = disk.FirmwareRevision.strip() if hasattr(disk, 'FirmwareRevision') and disk.FirmwareRevision else None
                device.model = disk.Model if hasattr(disk, 'Model') else None
                
                devices.append(device)
                self.logger.info(f"Found storage device: {device.caption} at {device.device_path}")
                
            return devices
            
        except Exception as e:
            self.logger.error(f"Error scanning storage devices: {str(e)}")
            return []

    def get_smart_data(self, device: StorageDevice) -> Dict:
        """
        获取设备的SMART数据
        参数:
            device: StorageDevice对象
        返回:
            包含SMART数据的字典
        """
        try:
            # 使用WMI查询SMART数据
            smart_data = {}
            namespace = r"root\WMI"
            wmi_smart = wmi.WMI(namespace=namespace)
            
            # 查询MSStorageDriver_FailurePredictStatus类
            for item in wmi_smart.MSStorageDriver_FailurePredictStatus():
                if device.caption in item.InstanceName:
                    smart_data['PredictFailure'] = item.PredictFailure
                    smart_data['Reason'] = item.Reason
                    break
                    
            # 查询MSStorageDriver_FailurePredictData类获取详细SMART值
            for item in wmi_smart.MSStorageDriver_FailurePredictData():
                if device.caption in item.InstanceName:
                    smart_data['VendorSpecific'] = item.VendorSpecific
                    break
                    
            return smart_data
            
        except Exception as e:
            self.logger.error(f"Error getting SMART data for {device.caption}: {str(e)}")
            return {}

    def get_device_temperature(self, device: StorageDevice) -> Optional[float]:
        """
        获取设备温度
        参数:
            device: StorageDevice对象
        返回:
            温度值(摄氏度)或None
        """
        try:
            namespace = r"root\WMI"
            wmi_temp = wmi.WMI(namespace=namespace)
            
            # 查询温度数据
            for item in wmi_temp.MSAcpi_ThermalZoneTemperature():
                if hasattr(item, 'CurrentTemperature'):
                    # 转换为摄氏度 (原始值需要减去273.15转换为开尔文)
                    return (item.CurrentTemperature / 10.0) - 273.15
                    
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting temperature for {device.caption}: {str(e)}")
            return None

if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 测试代码
    scanner = DeviceScanner()
    devices = scanner.scan_storage_devices()
    
    for device in devices:
        print(f"\nDevice: {device.caption}")
        print(f"Interface: {device.interface_type}")
        print(f"Media Type: {device.media_type}")
        print(f"Size: {device.size / (1024**3):.2f} GB")
        
        smart_data = scanner.get_smart_data(device)
        if smart_data:
            print("SMART Data:", smart_data)
            
        temp = scanner.get_device_temperature(device)
        if temp:
            print(f"Temperature: {temp:.1f}°C") 