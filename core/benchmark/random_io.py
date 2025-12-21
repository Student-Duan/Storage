import os
import time
import random
import logging
from typing import Dict, Tuple
from pathlib import Path
import numpy as np

class RandomIOBenchmark:
    def __init__(self, 
                 total_size: int = 1024 * 1024 * 1024,  # 1GB
                 block_size: int = 4 * 1024):  # 4KB
        self.total_size = total_size
        self.block_size = block_size
        self.num_blocks = total_size // block_size
        self.logger = logging.getLogger(__name__)
        self.test_file = None

    def _create_test_file(self) -> Path:
        """创建测试文件"""
        temp_dir = Path(os.getenv('TEMP', os.getenv('TMP', '.')))
        test_file = temp_dir / f"random_io_test_{int(time.time())}.dat"
        return test_file

    def _cleanup(self):
        """清理测试文件"""
        try:
            if self.test_file and self.test_file.exists():
                self.test_file.unlink()
        except Exception as e:
            self.logger.error(f"Error cleaning up test file: {str(e)}")

    def _generate_random_positions(self, count: int) -> np.ndarray:
        """生成随机测试位置"""
        return np.random.randint(0, self.num_blocks, size=count) * self.block_size

    def run_random_write_test(self, num_operations: int = 1000) -> Tuple[float, float]:
        """
        运行随机写入测试
        参数:
            num_operations: 写入操作次数
        返回:
            (IOPS, 平均延迟ms)
        """
        try:
            self.test_file = self._create_test_file()
            data = os.urandom(self.block_size)
            positions = self._generate_random_positions(num_operations)
            
            # 创建初始文件
            with open(self.test_file, 'wb') as f:
                f.write(b'\0' * self.total_size)
            
            total_time = 0
            latencies = []
            
            with open(self.test_file, 'r+b') as f:
                for pos in positions:
                    start_time = time.perf_counter()
                    f.seek(pos)
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                    end_time = time.perf_counter()
                    
                    latency = (end_time - start_time) * 1000  # 转换为毫秒
                    latencies.append(latency)
                    total_time += latency
            
            iops = num_operations / (total_time / 1000)  # 转换为每秒操作数
            avg_latency = sum(latencies) / len(latencies)
            
            return iops, avg_latency
            
        except Exception as e:
            self.logger.error(f"Random write test error: {str(e)}")
            return 0.0, 0.0
        finally:
            self._cleanup()

    def run_random_read_test(self, num_operations: int = 1000) -> Tuple[float, float]:
        """
        运行随机读取测试
        参数:
            num_operations: 读取操作次数
        返回:
            (IOPS, 平均延迟ms)
        """
        try:
            self.test_file = self._create_test_file()
            positions = self._generate_random_positions(num_operations)
            
            # 创建测试文件
            with open(self.test_file, 'wb') as f:
                f.write(os.urandom(self.total_size))
            
            # 清除系统缓存
            try:
                os.system('echo 3 > /proc/sys/vm/drop_caches')
            except:
                pass
            
            total_time = 0
            latencies = []
            
            with open(self.test_file, 'rb') as f:
                for pos in positions:
                    start_time = time.perf_counter()
                    f.seek(pos)
                    f.read(self.block_size)
                    end_time = time.perf_counter()
                    
                    latency = (end_time - start_time) * 1000  # 转换为毫秒
                    latencies.append(latency)
                    total_time += latency
            
            iops = num_operations / (total_time / 1000)
            avg_latency = sum(latencies) / len(latencies)
            
            return iops, avg_latency
            
        except Exception as e:
            self.logger.error(f"Random read test error: {str(e)}")
            return 0.0, 0.0
        finally:
            self._cleanup()

    def run_mixed_workload_test(self, 
                              num_operations: int = 1000,
                              read_ratio: float = 0.7) -> Dict:
        """
        运行混合负载测试（读写混合）
        参数:
            num_operations: 总操作次数
            read_ratio: 读操作比例 (0-1)
        返回:
            包含测试结果的字典
        """
        results = {
            'read_iops': 0.0,
            'write_iops': 0.0,
            'read_latency': 0.0,
            'write_latency': 0.0,
            'total_iops': 0.0,
            'avg_latency': 0.0
        }
        
        try:
            self.test_file = self._create_test_file()
            num_reads = int(num_operations * read_ratio)
            num_writes = num_operations - num_reads
            
            # 创建初始文件
            with open(self.test_file, 'wb') as f:
                f.write(os.urandom(self.total_size))
            
            read_positions = self._generate_random_positions(num_reads)
            write_positions = self._generate_random_positions(num_writes)
            write_data = os.urandom(self.block_size)
            
            read_latencies = []
            write_latencies = []
            total_time = 0
            
            with open(self.test_file, 'r+b') as f:
                # 交错执行读写操作
                read_idx = 0
                write_idx = 0
                
                while read_idx < num_reads or write_idx < num_writes:
                    if read_idx < num_reads and (write_idx >= num_writes or random.random() < read_ratio):
                        # 执行读操作
                        start_time = time.perf_counter()
                        f.seek(read_positions[read_idx])
                        f.read(self.block_size)
                        end_time = time.perf_counter()
                        
                        latency = (end_time - start_time) * 1000
                        read_latencies.append(latency)
                        total_time += latency
                        read_idx += 1
                    else:
                        # 执行写操作
                        start_time = time.perf_counter()
                        f.seek(write_positions[write_idx])
                        f.write(write_data)
                        f.flush()
                        os.fsync(f.fileno())
                        end_time = time.perf_counter()
                        
                        latency = (end_time - start_time) * 1000
                        write_latencies.append(latency)
                        total_time += latency
                        write_idx += 1
            
            # 计算结果
            if read_latencies:
                results['read_iops'] = len(read_latencies) / (sum(read_latencies) / 1000)
                results['read_latency'] = sum(read_latencies) / len(read_latencies)
            
            if write_latencies:
                results['write_iops'] = len(write_latencies) / (sum(write_latencies) / 1000)
                results['write_latency'] = sum(write_latencies) / len(write_latencies)
            
            results['total_iops'] = num_operations / (total_time / 1000)
            results['avg_latency'] = total_time / num_operations
            
            return results
            
        except Exception as e:
            self.logger.error(f"Mixed workload test error: {str(e)}")
            return results
        finally:
            self._cleanup()

if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 测试代码
    benchmark = RandomIOBenchmark()
    
    print("\nRandom Write Test:")
    write_iops, write_latency = benchmark.run_random_write_test()
    print(f"Write IOPS: {write_iops:.2f}")
    print(f"Write Latency: {write_latency:.2f} ms")
    
    print("\nRandom Read Test:")
    read_iops, read_latency = benchmark.run_random_read_test()
    print(f"Read IOPS: {read_iops:.2f}")
    print(f"Read Latency: {read_latency:.2f} ms")
    
    print("\nMixed Workload Test:")
    mixed_results = benchmark.run_mixed_workload_test()
    print(f"Total IOPS: {mixed_results['total_iops']:.2f}")
    print(f"Read IOPS: {mixed_results['read_iops']:.2f}")
    print(f"Write IOPS: {mixed_results['write_iops']:.2f}")
    print(f"Average Latency: {mixed_results['avg_latency']:.2f} ms") 