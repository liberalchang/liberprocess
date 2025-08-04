#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试工具模块

提供测试过程中需要的各种辅助函数和工具类，包括：
1. 测试装饰器
2. 性能测量工具
3. 资源监控工具
4. 数据生成工具
5. 断言辅助函数
6. 测试环境管理
7. 错误注入工具
"""

import os
import sys
import time
import random
import string
import threading
import multiprocessing
import functools
import contextlib
import tempfile
import shutil
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union, Generator
from dataclasses import dataclass
from datetime import datetime, timedelta

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import Logger


# ============================================================================
# 性能测量工具
# ============================================================================

@dataclass
class PerformanceMetrics:
    """性能指标数据类"""
    start_time: float
    end_time: float
    duration: float
    cpu_usage: float
    memory_usage: float
    peak_memory: float
    operations_count: int = 0
    throughput: float = 0.0  # 操作/秒
    
    def __post_init__(self):
        if self.operations_count > 0 and self.duration > 0:
            self.throughput = self.operations_count / self.duration


class PerformanceTimer:
    """性能计时器"""
    
    def __init__(self, name: str = "operation"):
        self.name = name
        self.start_time = None
        self.end_time = None
        self.metrics = None
        self._initial_memory = None
        self._peak_memory = 0
        self._operations_count = 0
    
    def __enter__(self):
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
    
    def start(self):
        """开始计时"""
        self.start_time = time.perf_counter()
        self._initial_memory = self._get_memory_usage()
        self._peak_memory = self._initial_memory
    
    def stop(self):
        """停止计时"""
        self.end_time = time.perf_counter()
        
        if self.start_time is None:
            raise RuntimeError("计时器未启动")
        
        duration = self.end_time - self.start_time
        current_memory = self._get_memory_usage()
        
        self.metrics = PerformanceMetrics(
            start_time=self.start_time,
            end_time=self.end_time,
            duration=duration,
            cpu_usage=self._get_cpu_usage(),
            memory_usage=current_memory,
            peak_memory=self._peak_memory,
            operations_count=self._operations_count
        )
    
    def add_operation(self, count: int = 1):
        """添加操作计数"""
        self._operations_count += count
        # 更新峰值内存
        current_memory = self._get_memory_usage()
        if current_memory > self._peak_memory:
            self._peak_memory = current_memory
    
    def _get_memory_usage(self) -> float:
        """获取当前内存使用量（MB）"""
        try:
            import psutil
            process = psutil.Process()
            return process.memory_info().rss / 1024 / 1024
        except ImportError:
            return 0.0
    
    def _get_cpu_usage(self) -> float:
        """获取CPU使用率"""
        try:
            import psutil
            return psutil.cpu_percent(interval=0.1)
        except ImportError:
            return 0.0
    
    def get_summary(self) -> str:
        """获取性能摘要"""
        if self.metrics is None:
            return f"{self.name}: 未完成测量"
        
        m = self.metrics
        summary = f"{self.name}: {m.duration:.3f}s"
        
        if m.operations_count > 0:
            summary += f", {m.throughput:.1f} ops/s"
        
        if m.memory_usage > 0:
            summary += f", 内存: {m.memory_usage:.1f}MB (峰值: {m.peak_memory:.1f}MB)"
        
        if m.cpu_usage > 0:
            summary += f", CPU: {m.cpu_usage:.1f}%"
        
        return summary


def performance_test(name: str = None, iterations: int = 1):
    """性能测试装饰器"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            test_name = name or func.__name__
            
            # 预热
            if iterations > 1:
                func(*args, **kwargs)
            
            # 正式测试
            with PerformanceTimer(test_name) as timer:
                for i in range(iterations):
                    result = func(*args, **kwargs)
                    timer.add_operation()
            
            print(f"性能测试结果: {timer.get_summary()}")
            return result, timer.metrics
        
        return wrapper
    return decorator


# ============================================================================
# 资源监控工具
# ============================================================================

class ResourceMonitor:
    """资源监控器"""
    
    def __init__(self, interval: float = 1.0):
        self.interval = interval
        self.monitoring = False
        self.monitor_thread = None
        self.metrics_history = []
        self.logger = Logger(name="resource_monitor")
    
    def start_monitoring(self):
        """开始监控"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.metrics_history.clear()
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        self.logger.info("资源监控已启动")
    
    def stop_monitoring(self):
        """停止监控"""
        if not self.monitoring:
            return
        
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        self.logger.info(f"资源监控已停止，收集了 {len(self.metrics_history)} 个数据点")
    
    def _monitor_loop(self):
        """监控循环"""
        try:
            import psutil
        except ImportError:
            self.logger.warning("psutil不可用，无法进行资源监控")
            return
        
        while self.monitoring:
            try:
                # 收集系统指标
                cpu_percent = psutil.cpu_percent(interval=None)
                memory = psutil.virtual_memory()
                
                # 收集当前进程指标
                process = psutil.Process()
                process_memory = process.memory_info()
                process_cpu = process.cpu_percent()
                
                metrics = {
                    'timestamp': time.time(),
                    'system_cpu_percent': cpu_percent,
                    'system_memory_percent': memory.percent,
                    'system_memory_available_mb': memory.available / 1024 / 1024,
                    'process_memory_rss_mb': process_memory.rss / 1024 / 1024,
                    'process_memory_vms_mb': process_memory.vms / 1024 / 1024,
                    'process_cpu_percent': process_cpu,
                    'process_num_threads': process.num_threads(),
                }
                
                # 添加子进程信息
                try:
                    children = process.children(recursive=True)
                    metrics['child_processes_count'] = len(children)
                    
                    total_child_memory = 0
                    total_child_cpu = 0
                    
                    for child in children:
                        try:
                            child_memory = child.memory_info()
                            total_child_memory += child_memory.rss
                            total_child_cpu += child.cpu_percent()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            continue
                    
                    metrics['child_processes_memory_mb'] = total_child_memory / 1024 / 1024
                    metrics['child_processes_cpu_percent'] = total_child_cpu
                
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    metrics['child_processes_count'] = 0
                    metrics['child_processes_memory_mb'] = 0
                    metrics['child_processes_cpu_percent'] = 0
                
                self.metrics_history.append(metrics)
                
                # 限制历史记录大小
                if len(self.metrics_history) > 10000:
                    self.metrics_history = self.metrics_history[-5000:]
                
                time.sleep(self.interval)
            
            except Exception as e:
                self.logger.error(f"监控过程中发生错误: {e}")
                time.sleep(self.interval)
    
    def get_summary(self) -> Dict[str, Any]:
        """获取监控摘要"""
        if not self.metrics_history:
            return {}
        
        # 计算统计信息
        cpu_values = [m['system_cpu_percent'] for m in self.metrics_history]
        memory_values = [m['system_memory_percent'] for m in self.metrics_history]
        process_memory_values = [m['process_memory_rss_mb'] for m in self.metrics_history]
        process_cpu_values = [m['process_cpu_percent'] for m in self.metrics_history]
        
        summary = {
            'duration_seconds': self.metrics_history[-1]['timestamp'] - self.metrics_history[0]['timestamp'],
            'data_points': len(self.metrics_history),
            'system_cpu': {
                'avg': sum(cpu_values) / len(cpu_values),
                'max': max(cpu_values),
                'min': min(cpu_values)
            },
            'system_memory': {
                'avg': sum(memory_values) / len(memory_values),
                'max': max(memory_values),
                'min': min(memory_values)
            },
            'process_memory_mb': {
                'avg': sum(process_memory_values) / len(process_memory_values),
                'max': max(process_memory_values),
                'min': min(process_memory_values)
            },
            'process_cpu': {
                'avg': sum(process_cpu_values) / len(process_cpu_values),
                'max': max(process_cpu_values),
                'min': min(process_cpu_values)
            }
        }
        
        return summary
    
    def save_metrics(self, filename: str):
        """保存监控指标到文件"""
        import json
        
        data = {
            'summary': self.get_summary(),
            'metrics_history': self.metrics_history
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, default=str)
        
        self.logger.info(f"监控指标已保存到 {filename}")


@contextlib.contextmanager
def resource_monitoring(interval: float = 1.0) -> Generator[ResourceMonitor, None, None]:
    """资源监控上下文管理器"""
    monitor = ResourceMonitor(interval)
    monitor.start_monitoring()
    try:
        yield monitor
    finally:
        monitor.stop_monitoring()


# ============================================================================
# 数据生成工具
# ============================================================================

class DataGenerator:
    """测试数据生成器"""
    
    @staticmethod
    def random_string(length: int = 10, charset: str = None) -> str:
        """生成随机字符串"""
        if charset is None:
            charset = string.ascii_letters + string.digits
        return ''.join(random.choices(charset, k=length))
    
    @staticmethod
    def random_bytes(size: int) -> bytes:
        """生成随机字节数据"""
        return bytes(random.getrandbits(8) for _ in range(size))
    
    @staticmethod
    def random_dict(depth: int = 3, width: int = 5) -> Dict[str, Any]:
        """生成随机字典"""
        if depth <= 0:
            return random.choice([
                random.randint(1, 1000),
                random.uniform(0, 100),
                DataGenerator.random_string(),
                random.choice([True, False])
            ])
        
        result = {}
        for i in range(random.randint(1, width)):
            key = f"key_{i}_{DataGenerator.random_string(5)}"
            if random.random() < 0.3:  # 30%概率创建嵌套结构
                result[key] = DataGenerator.random_dict(depth - 1, width)
            elif random.random() < 0.2:  # 20%概率创建列表
                result[key] = [DataGenerator.random_dict(0, 1) for _ in range(random.randint(1, 5))]
            else:
                result[key] = DataGenerator.random_dict(0, 1)
        
        return result
    
    @staticmethod
    def random_list(length: int = 10, element_type: str = "mixed") -> List[Any]:
        """生成随机列表"""
        if element_type == "int":
            return [random.randint(1, 1000) for _ in range(length)]
        elif element_type == "float":
            return [random.uniform(0, 100) for _ in range(length)]
        elif element_type == "string":
            return [DataGenerator.random_string() for _ in range(length)]
        else:  # mixed
            types = ["int", "float", "string", "bool"]
            result = []
            for _ in range(length):
                t = random.choice(types)
                if t == "int":
                    result.append(random.randint(1, 1000))
                elif t == "float":
                    result.append(random.uniform(0, 100))
                elif t == "string":
                    result.append(DataGenerator.random_string())
                else:  # bool
                    result.append(random.choice([True, False]))
            return result
    
    @staticmethod
    def create_test_file(filepath: str, size_mb: float, content_type: str = "random"):
        """创建测试文件"""
        size_bytes = int(size_mb * 1024 * 1024)
        
        with open(filepath, 'wb') as f:
            if content_type == "random":
                # 随机内容
                chunk_size = min(8192, size_bytes)
                written = 0
                while written < size_bytes:
                    remaining = size_bytes - written
                    current_chunk_size = min(chunk_size, remaining)
                    chunk = DataGenerator.random_bytes(current_chunk_size)
                    f.write(chunk)
                    written += current_chunk_size
            
            elif content_type == "zeros":
                # 零填充
                f.write(b'\x00' * size_bytes)
            
            elif content_type == "pattern":
                # 重复模式
                pattern = b'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
                pattern_len = len(pattern)
                written = 0
                while written < size_bytes:
                    remaining = size_bytes - written
                    if remaining >= pattern_len:
                        f.write(pattern)
                        written += pattern_len
                    else:
                        f.write(pattern[:remaining])
                        written += remaining


# ============================================================================
# 断言辅助函数
# ============================================================================

def assert_performance(metrics: PerformanceMetrics, 
                      max_duration: float = None,
                      min_throughput: float = None,
                      max_memory_mb: float = None,
                      max_cpu_percent: float = None):
    """性能断言"""
    if max_duration is not None:
        assert metrics.duration <= max_duration, \
            f"执行时间 {metrics.duration:.3f}s 超过限制 {max_duration}s"
    
    if min_throughput is not None:
        assert metrics.throughput >= min_throughput, \
            f"吞吐量 {metrics.throughput:.1f} ops/s 低于要求 {min_throughput} ops/s"
    
    if max_memory_mb is not None:
        assert metrics.peak_memory <= max_memory_mb, \
            f"峰值内存 {metrics.peak_memory:.1f}MB 超过限制 {max_memory_mb}MB"
    
    if max_cpu_percent is not None:
        assert metrics.cpu_usage <= max_cpu_percent, \
            f"CPU使用率 {metrics.cpu_usage:.1f}% 超过限制 {max_cpu_percent}%"


def assert_eventually(condition: Callable[[], bool], 
                     timeout: float = 10.0, 
                     interval: float = 0.1,
                     message: str = "条件未在超时时间内满足"):
    """最终断言 - 等待条件在超时时间内变为真"""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        if condition():
            return
        time.sleep(interval)
    
    raise AssertionError(f"{message} (超时: {timeout}s)")


def assert_process_alive(process, timeout: float = 5.0):
    """断言进程存活"""
    def check_alive():
        return process.is_alive() if hasattr(process, 'is_alive') else process.poll() is None
    
    assert_eventually(check_alive, timeout, message=f"进程未在 {timeout}s 内启动")


def assert_process_terminated(process, timeout: float = 5.0):
    """断言进程终止"""
    def check_terminated():
        return not (process.is_alive() if hasattr(process, 'is_alive') else process.poll() is None)
    
    assert_eventually(check_terminated, timeout, message=f"进程未在 {timeout}s 内终止")


# ============================================================================
# 测试环境管理
# ============================================================================

class TestEnvironment:
    """测试环境管理器"""
    
    def __init__(self, name: str = "test_env"):
        self.name = name
        self.temp_dir = None
        self.temp_files = []
        self.processes = []
        self.threads = []
        self.logger = Logger(name=f"test_env_{name}")
    
    def __enter__(self):
        self.setup()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
    
    def setup(self):
        """设置测试环境"""
        # 创建临时目录
        self.temp_dir = tempfile.mkdtemp(prefix=f"{self.name}_")
        self.logger.info(f"测试环境已设置，临时目录: {self.temp_dir}")
    
    def cleanup(self):
        """清理测试环境"""
        # 终止所有进程
        for process in self.processes:
            try:
                if hasattr(process, 'terminate'):
                    process.terminate()
                    if hasattr(process, 'join'):
                        process.join(timeout=5)
                elif hasattr(process, 'kill'):
                    process.kill()
            except Exception as e:
                self.logger.warning(f"终止进程时发生错误: {e}")
        
        # 等待所有线程
        for thread in self.threads:
            try:
                if thread.is_alive():
                    thread.join(timeout=5)
            except Exception as e:
                self.logger.warning(f"等待线程时发生错误: {e}")
        
        # 删除临时文件
        for filepath in self.temp_files:
            try:
                if os.path.exists(filepath):
                    os.remove(filepath)
            except Exception as e:
                self.logger.warning(f"删除临时文件 {filepath} 时发生错误: {e}")
        
        # 删除临时目录
        if self.temp_dir and os.path.exists(self.temp_dir):
            try:
                shutil.rmtree(self.temp_dir)
                self.logger.info(f"临时目录已清理: {self.temp_dir}")
            except Exception as e:
                self.logger.warning(f"清理临时目录时发生错误: {e}")
        
        self.processes.clear()
        self.threads.clear()
        self.temp_files.clear()
    
    def get_temp_path(self, filename: str) -> str:
        """获取临时文件路径"""
        if not self.temp_dir:
            raise RuntimeError("测试环境未设置")
        return os.path.join(self.temp_dir, filename)
    
    def create_temp_file(self, filename: str, content: Union[str, bytes] = "") -> str:
        """创建临时文件"""
        filepath = self.get_temp_path(filename)
        
        mode = 'w' if isinstance(content, str) else 'wb'
        encoding = 'utf-8' if isinstance(content, str) else None
        
        with open(filepath, mode, encoding=encoding) as f:
            f.write(content)
        
        self.temp_files.append(filepath)
        return filepath
    
    def register_process(self, process):
        """注册进程以便清理"""
        self.processes.append(process)
    
    def register_thread(self, thread):
        """注册线程以便清理"""
        self.threads.append(thread)


# ============================================================================
# 错误注入工具
# ============================================================================

class ErrorInjector:
    """错误注入器"""
    
    def __init__(self, error_rate: float = 0.1):
        self.error_rate = error_rate
        self.injection_count = 0
        self.total_calls = 0
    
    def should_inject_error(self) -> bool:
        """判断是否应该注入错误"""
        self.total_calls += 1
        if random.random() < self.error_rate:
            self.injection_count += 1
            return True
        return False
    
    def inject_random_error(self):
        """注入随机错误"""
        if not self.should_inject_error():
            return
        
        error_types = [
            ValueError("注入的值错误"),
            RuntimeError("注入的运行时错误"),
            ConnectionError("注入的连接错误"),
            TimeoutError("注入的超时错误"),
            MemoryError("注入的内存错误")
        ]
        
        raise random.choice(error_types)
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取注入统计"""
        return {
            'total_calls': self.total_calls,
            'injection_count': self.injection_count,
            'actual_error_rate': self.injection_count / max(self.total_calls, 1),
            'target_error_rate': self.error_rate
        }


def error_injection(error_rate: float = 0.1):
    """错误注入装饰器"""
    injector = ErrorInjector(error_rate)
    
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            injector.inject_random_error()
            return func(*args, **kwargs)
        
        wrapper.error_injector = injector
        return wrapper
    
    return decorator


# ============================================================================
# 测试重试工具
# ============================================================================

def retry_on_failure(max_attempts: int = 3, 
                    delay: float = 1.0, 
                    backoff: float = 2.0,
                    exceptions: Tuple = (Exception,)):
    """失败重试装饰器"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        sleep_time = delay * (backoff ** attempt)
                        print(f"测试失败 (尝试 {attempt + 1}/{max_attempts}): {e}")
                        print(f"等待 {sleep_time:.1f}s 后重试...")
                        time.sleep(sleep_time)
                    else:
                        print(f"测试最终失败 (尝试 {max_attempts}/{max_attempts}): {e}")
            
            raise last_exception
        
        return wrapper
    return decorator


# ============================================================================
# 并发测试工具
# ============================================================================

def run_concurrent_test(func: Callable, 
                       args_list: List[Tuple], 
                       max_workers: int = None,
                       timeout: float = 60.0) -> List[Any]:
    """运行并发测试"""
    import concurrent.futures
    
    if max_workers is None:
        max_workers = min(len(args_list), multiprocessing.cpu_count())
    
    results = []
    exceptions = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        future_to_args = {
            executor.submit(func, *args): args 
            for args in args_list
        }
        
        # 收集结果
        for future in concurrent.futures.as_completed(future_to_args, timeout=timeout):
            args = future_to_args[future]
            try:
                result = future.result()
                results.append((args, result, None))
            except Exception as e:
                exceptions.append((args, None, e))
                results.append((args, None, e))
    
    if exceptions:
        print(f"并发测试中有 {len(exceptions)} 个任务失败:")
        for args, _, exc in exceptions:
            print(f"  参数 {args}: {exc}")
    
    return results


# ============================================================================
# 测试报告工具
# ============================================================================

class TestReporter:
    """测试报告生成器"""
    
    def __init__(self, name: str = "test_report"):
        self.name = name
        self.start_time = time.time()
        self.test_results = []
        self.performance_metrics = []
        self.resource_usage = []
    
    def add_test_result(self, test_name: str, success: bool, 
                       duration: float, message: str = ""):
        """添加测试结果"""
        self.test_results.append({
            'test_name': test_name,
            'success': success,
            'duration': duration,
            'message': message,
            'timestamp': time.time()
        })
    
    def add_performance_metric(self, name: str, metrics: PerformanceMetrics):
        """添加性能指标"""
        self.performance_metrics.append({
            'name': name,
            'metrics': metrics,
            'timestamp': time.time()
        })
    
    def generate_summary(self) -> Dict[str, Any]:
        """生成测试摘要"""
        total_tests = len(self.test_results)
        successful_tests = sum(1 for r in self.test_results if r['success'])
        total_duration = time.time() - self.start_time
        
        return {
            'report_name': self.name,
            'total_duration': total_duration,
            'total_tests': total_tests,
            'successful_tests': successful_tests,
            'failed_tests': total_tests - successful_tests,
            'success_rate': successful_tests / max(total_tests, 1) * 100,
            'performance_tests': len(self.performance_metrics),
            'generated_at': datetime.now().isoformat()
        }
    
    def save_report(self, filename: str):
        """保存报告到文件"""
        import json
        
        report_data = {
            'summary': self.generate_summary(),
            'test_results': self.test_results,
            'performance_metrics': [
                {
                    'name': pm['name'],
                    'timestamp': pm['timestamp'],
                    'metrics': {
                        'duration': pm['metrics'].duration,
                        'throughput': pm['metrics'].throughput,
                        'memory_usage': pm['metrics'].memory_usage,
                        'peak_memory': pm['metrics'].peak_memory,
                        'cpu_usage': pm['metrics'].cpu_usage,
                        'operations_count': pm['metrics'].operations_count
                    }
                }
                for pm in self.performance_metrics
            ]
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False, default=str)


if __name__ == "__main__":
    # 测试工具函数
    print("测试数据生成器:")
    print(f"随机字符串: {DataGenerator.random_string(20)}")
    print(f"随机字典: {DataGenerator.random_dict(2, 3)}")
    print(f"随机列表: {DataGenerator.random_list(5, 'mixed')}")
    
    print("\n性能计时器测试:")
    with PerformanceTimer("测试操作") as timer:
        time.sleep(0.1)
        timer.add_operation(10)
    
    print(timer.get_summary())
    
    print("\n错误注入器测试:")
    injector = ErrorInjector(0.3)
    
    for i in range(10):
        try:
            injector.inject_random_error()
            print(f"调用 {i+1}: 成功")
        except Exception as e:
            print(f"调用 {i+1}: 错误 - {e}")
    
    print(f"错误注入统计: {injector.get_statistics()}")