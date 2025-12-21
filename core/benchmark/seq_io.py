import os
import time
import random
import logging
from typing import Dict, Tuple
from pathlib import Path

class SequentialIOBenchmark:
    def __init__(self, test_file_size: int = 128 * 1024 * 1024):  # 默认128MB
        self.test_file_size = test_file_size
        self.chunk_size = 1024 * 1024  # 1MB chunks
        self.logger = logging.getLogger(__name__)
        self.test_file = None

    def _create_test_file(self) -> Path:
        """创建测试文件"""
        temp_dir = Path(os.getenv('TEMP', os.getenv('TMP', '.')))
        test_file = temp_dir / f"storage_test_{int(time.time())}.dat"
        return test_file

    def _cleanup(self):
        """清理测试文件"""
        try:
            if self.test_file and self.test_file.exists():
                self.test_file.unlink()
        except Exception as e:
            self.logger.error(f"Error cleaning up test file: {str(e)}")

    def run_write_test(self) -> Tuple[float, float]:
        """
        运行顺序写入测试
        返回: (写入速度MB/s, 耗时秒数)
        """
        try:
            self.test_file = self._create_test_file()
            data = os.urandom(self.chunk_size)
            total_chunks = self.test_file_size // self.chunk_size
            
            start_time = time.time()
            
            with open(self.test_file, 'wb') as f:
                for _ in range(total_chunks):
                    f.write(data)
                f.flush()
                os.fsync(f.fileno())
                
            end_time = time.time()
            duration = end_time - start_time
            speed = (self.test_file_size / 1024 / 1024) / duration  # MB/s
            
            return speed, duration
            
        except Exception as e:
            self.logger.error(f"Write test error: {str(e)}")
            return 0.0, 0.0
        finally:
            self._cleanup()

    def run_read_test(self) -> Tuple[float, float]:
        """
        运行顺序读取测试
        返回: (读取速度MB/s, 耗时秒数)
        """
        try:
            self.test_file = self._create_test_file()
            
            # 首先创建测试文件
            with open(self.test_file, 'wb') as f:
                f.write(os.urandom(self.test_file_size))
                f.flush()
                os.fsync(f.fileno())
            
            # 清除系统缓存（仅在管理员权限下有效）
            try:
                os.system('echo 3 > /proc/sys/vm/drop_caches')
            except:
                pass
            
            start_time = time.time()
            
            with open(self.test_file, 'rb') as f:
                while True:
                    chunk = f.read(self.chunk_size)
                    if not chunk:
                        break
                        
            end_time = time.time()
            duration = end_time - start_time
            speed = (self.test_file_size / 1024 / 1024) / duration  # MB/s
            
            return speed, duration
            
        except Exception as e:
            self.logger.error(f"Read test error: {str(e)}")
            return 0.0, 0.0
        finally:
            self._cleanup()

    def run_benchmark(self) -> Dict:
        """
        运行完整的顺序读写测试
        返回: 包含测试结果的字典
        """
        results = {
            'write_speed': 0.0,
            'write_time': 0.0,
            'read_speed': 0.0,
            'read_time': 0.0
        }
        
        # 写入测试
        write_speed, write_time = self.run_write_test()
        results['write_speed'] = write_speed
        results['write_time'] = write_time
        
        # 读取测试
        read_speed, read_time = self.run_read_test()
        results['read_speed'] = read_speed
        results['read_time'] = read_time
        
        return results

if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 测试代码
    benchmark = SequentialIOBenchmark()
    results = benchmark.run_benchmark()
    
    print("\nSequential I/O Benchmark Results:")
    print(f"Write Speed: {results['write_speed']:.2f} MB/s")
    print(f"Write Time: {results['write_time']:.2f} seconds")
    print(f"Read Speed: {results['read_speed']:.2f} MB/s")
    print(f"Read Time: {results['read_time']:.2f} seconds") 