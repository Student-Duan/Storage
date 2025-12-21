import logging
import time

class PerformanceTest:
    def __init__(self, device_path, block_size=1024*1024):
        self.device_path = device_path
        self.block_size = block_size
        self.logger = logging.getLogger(__name__)
        self.is_running = False
        self.results = {
            'sequential': None,
            'random': None
        }

    def run_sequential_test(self, size_mb=128, read_write_ratio=0.7):
        """运行顺序读写测试"""
        try:
            self.is_running = True
            total_size = size_mb * 1024 * 1024  # 转换为字节
            num_blocks = total_size // self.block_size
            
            # 写入测试
            write_start = time.time()
            self._sequential_write_test(num_blocks)
            write_time = time.time() - write_start
            write_speed = (total_size / write_time) / (1024 * 1024)  # MB/s
            
            # 读取测试
            read_start = time.time()
            self._sequential_read_test(num_blocks)
            read_time = time.time() - read_start
            read_speed = (total_size / read_time) / (1024 * 1024)  # MB/s
            
            self.results['sequential'] = {
                'read_speed': read_speed,
                'write_speed': write_speed,
                'test_size': size_mb,
                'block_size': self.block_size
            }
            
            return self.results['sequential']
            
        except Exception as e:
            self.logger.error(f"顺序测试出错: {str(e)}")
            raise
        finally:
            self.is_running = False

    def run_random_test(self, duration=10, queue_depth=32):
        """运行随机IO测试"""
        try:
            self.is_running = True
            
            # 随机写入测试
            write_start = time.time()
            write_count = self._random_write_test(duration, queue_depth)
            write_time = time.time() - write_start
            write_iops = write_count / write_time
            write_latency = (write_time * 1000) / write_count if write_count > 0 else 0
            
            # 随机读取测试
            read_start = time.time()
            read_count = self._random_read_test(duration, queue_depth)
            read_time = time.time() - read_start
            read_iops = read_count / read_time
            read_latency = (read_time * 1000) / read_count if read_count > 0 else 0
            
            self.results['random'] = {
                'read_iops': read_iops,
                'write_iops': write_iops,
                'read_latency': read_latency,
                'write_latency': write_latency,
                'queue_depth': queue_depth,
                'duration': duration
            }
            
            return self.results['random']
            
        except Exception as e:
            self.logger.error(f"随机测试出错: {str(e)}")
            raise
        finally:
            self.is_running = False

    def get_results(self):
        """获取测试结果"""
        return self.results

    def stop_test(self):
        """停止测试"""
        self.is_running = False 