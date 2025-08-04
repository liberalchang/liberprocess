#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
性能基准测试

测试liberprocess库的性能表现，包括：
1. 进程创建和启动性能
2. 进程池吞吐量测试
3. 通信性能基准
4. 内存使用效率测试
5. CPU利用率测试
6. 大规模并发测试
7. 长时间运行稳定性测试
"""

import os
import sys
import time
import json
import random
import threading
import multiprocessing
import statistics
import gc
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Tuple

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import (
    ProcessManager,
    ProcessCreator,
    ProcessPool,
    QueueCommunication,
    PipeCommunication,
    ManagerCommunication,
    ProcessMonitor,
    PerformanceCollector,
    ResourceManager,
    DataSerializer,
    DataValidator,
    Logger
)

try:
    import psutil
except ImportError:
    print("警告: psutil 未安装，某些性能监控功能将不可用")
    psutil = None


# ============================================================================
# 性能测试数据结构
# ============================================================================

@dataclass
class BenchmarkResult:
    """基准测试结果"""
    test_name: str
    start_time: float
    end_time: float
    duration: float
    operations_count: int
    throughput: float  # 操作/秒
    memory_usage: Dict[str, float]  # MB
    cpu_usage: float  # 百分比
    success_rate: float  # 百分比
    error_count: int
    additional_metrics: Dict[str, Any] = None


@dataclass
class SystemMetrics:
    """系统指标"""
    timestamp: float
    cpu_percent: float
    memory_percent: float
    memory_used_mb: float
    memory_available_mb: float
    process_count: int
    thread_count: int


class PerformanceBenchmark:
    """性能基准测试类"""
    
    def __init__(self, logger):
        self.logger = logger
        self.results = []
        self.system_metrics = []
        self.monitoring_active = False
        self.monitor_thread = None
    
    def start_monitoring(self, interval=1.0):
        """开始系统监控"""
        if not psutil:
            self.logger.warning("psutil 不可用，跳过系统监控")
            return
        
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._monitor_system, args=(interval,))
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        self.logger.info("系统监控已启动")
    
    def stop_monitoring(self):
        """停止系统监控"""
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
        self.logger.info("系统监控已停止")
    
    def _monitor_system(self, interval):
        """监控系统指标"""
        while self.monitoring_active:
            try:
                metrics = SystemMetrics(
                    timestamp=time.time(),
                    cpu_percent=psutil.cpu_percent(interval=0.1),
                    memory_percent=psutil.virtual_memory().percent,
                    memory_used_mb=psutil.virtual_memory().used / 1024 / 1024,
                    memory_available_mb=psutil.virtual_memory().available / 1024 / 1024,
                    process_count=len(psutil.pids()),
                    thread_count=sum(p.num_threads() for p in psutil.process_iter(['num_threads']) if p.info['num_threads'])
                )
                self.system_metrics.append(metrics)
            except Exception as e:
                self.logger.error(f"监控系统指标时出错: {e}")
            
            time.sleep(interval)
    
    def run_benchmark(self, test_name, test_func, *args, **kwargs):
        """运行基准测试"""
        self.logger.info(f"开始基准测试: {test_name}")
        print(f"\n{'='*60}")
        print(f"基准测试: {test_name}")
        print(f"{'='*60}")
        
        # 清理内存
        gc.collect()
        
        # 记录初始状态
        start_time = time.time()
        initial_memory = self._get_memory_usage()
        
        try:
            # 运行测试
            result = test_func(*args, **kwargs)
            
            # 记录结束状态
            end_time = time.time()
            final_memory = self._get_memory_usage()
            
            # 计算指标
            duration = end_time - start_time
            
            if isinstance(result, dict):
                operations_count = result.get('operations_count', 0)
                success_rate = result.get('success_rate', 100.0)
                error_count = result.get('error_count', 0)
                additional_metrics = result.get('additional_metrics', {})
            else:
                operations_count = result if isinstance(result, int) else 0
                success_rate = 100.0
                error_count = 0
                additional_metrics = {}
            
            throughput = operations_count / duration if duration > 0 else 0
            
            # 计算平均CPU使用率
            avg_cpu = self._calculate_average_cpu(start_time, end_time)
            
            # 创建基准测试结果
            benchmark_result = BenchmarkResult(
                test_name=test_name,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                operations_count=operations_count,
                throughput=throughput,
                memory_usage={
                    'initial_mb': initial_memory,
                    'final_mb': final_memory,
                    'delta_mb': final_memory - initial_memory
                },
                cpu_usage=avg_cpu,
                success_rate=success_rate,
                error_count=error_count,
                additional_metrics=additional_metrics
            )
            
            self.results.append(benchmark_result)
            
            # 打印结果
            print(f"\n测试结果:")
            print(f"  - 持续时间: {duration:.3f}s")
            print(f"  - 操作数量: {operations_count:,}")
            print(f"  - 吞吐量: {throughput:.1f} 操作/秒")
            print(f"  - 成功率: {success_rate:.1f}%")
            print(f"  - 错误数量: {error_count}")
            print(f"  - 内存使用: {final_memory - initial_memory:+.1f} MB")
            print(f"  - 平均CPU: {avg_cpu:.1f}%")
            
            if additional_metrics:
                print(f"  - 额外指标: {additional_metrics}")
            
            self.logger.info(f"基准测试 {test_name} 完成: {throughput:.1f} 操作/秒")
            
        except Exception as e:
            self.logger.error(f"基准测试 {test_name} 失败: {e}")
            print(f"\n❌ 测试失败: {e}")
            import traceback
            traceback.print_exc()
    
    def _get_memory_usage(self):
        """获取当前内存使用量 (MB)"""
        if psutil:
            return psutil.Process().memory_info().rss / 1024 / 1024
        return 0.0
    
    def _calculate_average_cpu(self, start_time, end_time):
        """计算指定时间段的平均CPU使用率"""
        if not self.system_metrics:
            return 0.0
        
        relevant_metrics = [
            m for m in self.system_metrics
            if start_time <= m.timestamp <= end_time
        ]
        
        if not relevant_metrics:
            return 0.0
        
        return statistics.mean(m.cpu_percent for m in relevant_metrics)
    
    def generate_report(self):
        """生成性能报告"""
        if not self.results:
            return {}
        
        # 计算总体统计
        total_operations = sum(r.operations_count for r in self.results)
        total_duration = sum(r.duration for r in self.results)
        avg_throughput = statistics.mean(r.throughput for r in self.results)
        avg_cpu = statistics.mean(r.cpu_usage for r in self.results)
        avg_success_rate = statistics.mean(r.success_rate for r in self.results)
        
        # 内存使用统计
        memory_deltas = [r.memory_usage['delta_mb'] for r in self.results]
        total_memory_delta = sum(memory_deltas)
        
        report = {
            'summary': {
                'total_tests': len(self.results),
                'total_operations': total_operations,
                'total_duration': total_duration,
                'average_throughput': avg_throughput,
                'average_cpu_usage': avg_cpu,
                'average_success_rate': avg_success_rate,
                'total_memory_delta_mb': total_memory_delta
            },
            'test_results': [asdict(r) for r in self.results],
            'system_metrics_summary': self._summarize_system_metrics()
        }
        
        return report
    
    def _summarize_system_metrics(self):
        """汇总系统指标"""
        if not self.system_metrics:
            return {}
        
        cpu_values = [m.cpu_percent for m in self.system_metrics]
        memory_values = [m.memory_percent for m in self.system_metrics]
        
        return {
            'cpu_usage': {
                'min': min(cpu_values),
                'max': max(cpu_values),
                'mean': statistics.mean(cpu_values),
                'median': statistics.median(cpu_values)
            },
            'memory_usage': {
                'min': min(memory_values),
                'max': max(memory_values),
                'mean': statistics.mean(memory_values),
                'median': statistics.median(memory_values)
            },
            'sample_count': len(self.system_metrics)
        }


# ============================================================================
# 基准测试任务函数
# ============================================================================

def cpu_intensive_task(iterations=1000000):
    """CPU密集型任务"""
    result = 0
    for i in range(iterations):
        result += i * i
        if i % 2 == 0:
            result -= i
    return result


def memory_intensive_task(size_mb=10):
    """内存密集型任务"""
    # 分配指定大小的内存
    data = bytearray(size_mb * 1024 * 1024)
    
    # 对内存进行一些操作
    for i in range(0, len(data), 1024):
        data[i] = i % 256
    
    # 计算校验和
    checksum = sum(data[::1024])
    return checksum


def io_intensive_task(file_count=10, file_size_kb=100):
    """IO密集型任务"""
    import tempfile
    import os
    
    temp_dir = tempfile.mkdtemp()
    files_created = []
    
    try:
        # 创建文件
        for i in range(file_count):
            file_path = os.path.join(temp_dir, f'test_file_{i}.txt')
            with open(file_path, 'wb') as f:
                data = os.urandom(file_size_kb * 1024)
                f.write(data)
            files_created.append(file_path)
        
        # 读取文件
        total_bytes = 0
        for file_path in files_created:
            with open(file_path, 'rb') as f:
                data = f.read()
                total_bytes += len(data)
        
        return total_bytes
    
    finally:
        # 清理临时文件
        for file_path in files_created:
            try:
                os.remove(file_path)
            except:
                pass
        try:
            os.rmdir(temp_dir)
        except:
            pass


def mixed_workload_task(task_id, cpu_work=100000, memory_mb=5, io_files=3):
    """混合工作负载任务"""
    results = {}
    
    # CPU工作
    start_time = time.time()
    cpu_result = cpu_intensive_task(cpu_work)
    results['cpu_time'] = time.time() - start_time
    results['cpu_result'] = cpu_result
    
    # 内存工作
    start_time = time.time()
    memory_result = memory_intensive_task(memory_mb)
    results['memory_time'] = time.time() - start_time
    results['memory_result'] = memory_result
    
    # IO工作
    start_time = time.time()
    io_result = io_intensive_task(io_files, 50)
    results['io_time'] = time.time() - start_time
    results['io_result'] = io_result
    
    results['task_id'] = task_id
    return results


# ============================================================================
# 基准测试函数
# ============================================================================

def benchmark_process_creation_performance():
    """基准测试：进程创建性能"""
    logger = Logger(name="process_creation_benchmark")
    manager = ProcessManager(logger=logger)
    
    process_count = 100
    successful_creations = 0
    failed_creations = 0
    
    try:
        for i in range(process_count):
            process_name = f"benchmark_process_{i}"
            
            success = manager.create_process(
                name=process_name,
                target=cpu_intensive_task,
                args=(10000,)
            )
            
            if success:
                successful_creations += 1
                # 立即启动进程
                manager.start_process(process_name)
                # 等待进程完成
                time.sleep(0.1)
            else:
                failed_creations += 1
        
        # 等待所有进程完成
        time.sleep(2)
        
        return {
            'operations_count': successful_creations,
            'success_rate': (successful_creations / process_count) * 100,
            'error_count': failed_creations,
            'additional_metrics': {
                'total_processes': process_count,
                'creation_success_rate': (successful_creations / process_count) * 100
            }
        }
    
    finally:
        manager.cleanup()


def benchmark_process_pool_throughput():
    """基准测试：进程池吞吐量"""
    logger = Logger(name="pool_throughput_benchmark")
    pool = ProcessPool(max_workers=multiprocessing.cpu_count(), logger=logger)
    
    task_count = 500
    successful_tasks = 0
    failed_tasks = 0
    
    try:
        # 提交任务
        futures = []
        for i in range(task_count):
            future = pool.submit(cpu_intensive_task, 50000)
            futures.append(future)
        
        # 收集结果
        for future in futures:
            try:
                result = future.get(timeout=30)
                successful_tasks += 1
            except Exception:
                failed_tasks += 1
        
        return {
            'operations_count': successful_tasks,
            'success_rate': (successful_tasks / task_count) * 100,
            'error_count': failed_tasks,
            'additional_metrics': {
                'total_tasks': task_count,
                'pool_workers': multiprocessing.cpu_count()
            }
        }
    
    finally:
        pool.shutdown()


def benchmark_queue_communication_performance():
    """基准测试：队列通信性能"""
    logger = Logger(name="queue_comm_benchmark")
    queue_comm = QueueCommunication(logger=logger)
    
    message_count = 10000
    successful_sends = 0
    successful_receives = 0
    
    try:
        queue_comm.start()
        
        # 发送消息
        send_start = time.time()
        for i in range(message_count):
            message = {
                'id': i,
                'data': f'benchmark_message_{i}',
                'timestamp': time.time(),
                'payload': list(range(10))  # 小负载
            }
            
            try:
                queue_comm.send_message(message)
                successful_sends += 1
            except Exception:
                pass
        
        send_duration = time.time() - send_start
        
        # 接收消息
        receive_start = time.time()
        while successful_receives < successful_sends:
            try:
                msg = queue_comm.receive_message(timeout=0.1)
                if msg:
                    successful_receives += 1
                else:
                    break
            except Exception:
                break
        
        receive_duration = time.time() - receive_start
        
        return {
            'operations_count': successful_sends + successful_receives,
            'success_rate': 100.0 if successful_sends == successful_receives else 
                           (successful_receives / successful_sends) * 100,
            'error_count': message_count - successful_sends,
            'additional_metrics': {
                'messages_sent': successful_sends,
                'messages_received': successful_receives,
                'send_rate': successful_sends / send_duration,
                'receive_rate': successful_receives / receive_duration,
                'send_duration': send_duration,
                'receive_duration': receive_duration
            }
        }
    
    finally:
        queue_comm.stop()


def benchmark_data_serialization_performance():
    """基准测试：数据序列化性能"""
    logger = Logger(name="serialization_benchmark")
    serializer = DataSerializer(logger=logger)
    
    # 创建测试数据
    test_data = {
        'simple_data': {
            'numbers': list(range(1000)),
            'strings': [f'string_{i}' for i in range(100)],
            'nested': {
                'level1': {
                    'level2': {
                        'data': [random.random() for _ in range(50)]
                    }
                }
            }
        }
    }
    
    operation_count = 1000
    successful_operations = 0
    
    # 序列化测试
    serialize_times = []
    deserialize_times = []
    
    for i in range(operation_count):
        try:
            # 序列化
            start_time = time.time()
            serialized = serializer.serialize(test_data)
            serialize_time = time.time() - start_time
            serialize_times.append(serialize_time)
            
            # 反序列化
            start_time = time.time()
            deserialized = serializer.deserialize(serialized)
            deserialize_time = time.time() - start_time
            deserialize_times.append(deserialize_time)
            
            # 验证数据完整性
            if deserialized == test_data:
                successful_operations += 1
        
        except Exception:
            pass
    
    return {
        'operations_count': successful_operations * 2,  # 序列化 + 反序列化
        'success_rate': (successful_operations / operation_count) * 100,
        'error_count': operation_count - successful_operations,
        'additional_metrics': {
            'avg_serialize_time': statistics.mean(serialize_times) if serialize_times else 0,
            'avg_deserialize_time': statistics.mean(deserialize_times) if deserialize_times else 0,
            'max_serialize_time': max(serialize_times) if serialize_times else 0,
            'max_deserialize_time': max(deserialize_times) if deserialize_times else 0,
            'serialized_size_bytes': len(serialized) if 'serialized' in locals() else 0
        }
    }


def benchmark_mixed_workload_performance():
    """基准测试：混合工作负载性能"""
    logger = Logger(name="mixed_workload_benchmark")
    pool = ProcessPool(max_workers=multiprocessing.cpu_count(), logger=logger)
    
    task_count = 100
    successful_tasks = 0
    failed_tasks = 0
    task_results = []
    
    try:
        # 提交混合工作负载任务
        futures = []
        for i in range(task_count):
            future = pool.submit(mixed_workload_task, i, 50000, 3, 2)
            futures.append(future)
        
        # 收集结果
        for future in futures:
            try:
                result = future.get(timeout=60)
                successful_tasks += 1
                task_results.append(result)
            except Exception:
                failed_tasks += 1
        
        # 分析结果
        if task_results:
            cpu_times = [r['cpu_time'] for r in task_results]
            memory_times = [r['memory_time'] for r in task_results]
            io_times = [r['io_time'] for r in task_results]
            
            additional_metrics = {
                'avg_cpu_time': statistics.mean(cpu_times),
                'avg_memory_time': statistics.mean(memory_times),
                'avg_io_time': statistics.mean(io_times),
                'max_cpu_time': max(cpu_times),
                'max_memory_time': max(memory_times),
                'max_io_time': max(io_times)
            }
        else:
            additional_metrics = {}
        
        return {
            'operations_count': successful_tasks,
            'success_rate': (successful_tasks / task_count) * 100,
            'error_count': failed_tasks,
            'additional_metrics': additional_metrics
        }
    
    finally:
        pool.shutdown()


def benchmark_large_scale_concurrency():
    """基准测试：大规模并发性能"""
    logger = Logger(name="large_scale_benchmark")
    
    # 使用多个进程池来模拟大规模并发
    pool_count = 4
    tasks_per_pool = 50
    total_tasks = pool_count * tasks_per_pool
    
    pools = []
    all_futures = []
    successful_tasks = 0
    failed_tasks = 0
    
    try:
        # 创建多个进程池
        for i in range(pool_count):
            pool = ProcessPool(max_workers=multiprocessing.cpu_count() // 2, logger=logger)
            pools.append(pool)
        
        # 向每个池提交任务
        for pool_idx, pool in enumerate(pools):
            for task_idx in range(tasks_per_pool):
                task_id = pool_idx * tasks_per_pool + task_idx
                future = pool.submit(cpu_intensive_task, 30000)
                all_futures.append(future)
        
        # 收集所有结果
        for future in all_futures:
            try:
                result = future.get(timeout=30)
                successful_tasks += 1
            except Exception:
                failed_tasks += 1
        
        return {
            'operations_count': successful_tasks,
            'success_rate': (successful_tasks / total_tasks) * 100,
            'error_count': failed_tasks,
            'additional_metrics': {
                'total_pools': pool_count,
                'tasks_per_pool': tasks_per_pool,
                'total_tasks': total_tasks,
                'workers_per_pool': multiprocessing.cpu_count() // 2
            }
        }
    
    finally:
        # 关闭所有进程池
        for pool in pools:
            pool.shutdown()


def benchmark_long_running_stability():
    """基准测试：长时间运行稳定性"""
    logger = Logger(name="stability_benchmark")
    manager = ProcessManager(logger=logger)
    
    duration_seconds = 30  # 运行30秒
    task_interval = 0.5    # 每0.5秒启动一个任务
    
    start_time = time.time()
    task_count = 0
    successful_tasks = 0
    failed_tasks = 0
    
    try:
        while time.time() - start_time < duration_seconds:
            task_name = f"stability_task_{task_count}"
            
            # 创建并启动任务
            success = manager.create_process(
                name=task_name,
                target=cpu_intensive_task,
                args=(20000,)
            )
            
            if success:
                manager.start_process(task_name)
                task_count += 1
                
                # 检查之前任务的状态
                if task_count > 5:  # 给任务一些时间完成
                    old_task_name = f"stability_task_{task_count - 5}"
                    info = manager.get_process_info(old_task_name)
                    if info:
                        if not info['is_alive']:
                            successful_tasks += 1
                    else:
                        failed_tasks += 1
            else:
                failed_tasks += 1
            
            time.sleep(task_interval)
        
        # 等待剩余任务完成
        time.sleep(5)
        
        # 检查最后几个任务
        for i in range(max(0, task_count - 5), task_count):
            task_name = f"stability_task_{i}"
            info = manager.get_process_info(task_name)
            if info and not info['is_alive']:
                successful_tasks += 1
            else:
                failed_tasks += 1
        
        return {
            'operations_count': successful_tasks,
            'success_rate': (successful_tasks / task_count) * 100 if task_count > 0 else 0,
            'error_count': failed_tasks,
            'additional_metrics': {
                'total_tasks_created': task_count,
                'test_duration': duration_seconds,
                'task_interval': task_interval,
                'tasks_per_second': task_count / duration_seconds
            }
        }
    
    finally:
        manager.cleanup()


if __name__ == "__main__":
    # 运行所有性能基准测试
    logger = Logger(name="performance_benchmarks")
    benchmark = PerformanceBenchmark(logger)
    
    print("开始运行 liberprocess 性能基准测试")
    print("=" * 60)
    
    # 启动系统监控
    benchmark.start_monitoring()
    
    try:
        # 运行各项基准测试
        benchmark.run_benchmark(
            "进程创建性能",
            benchmark_process_creation_performance
        )
        
        benchmark.run_benchmark(
            "进程池吞吐量",
            benchmark_process_pool_throughput
        )
        
        benchmark.run_benchmark(
            "队列通信性能",
            benchmark_queue_communication_performance
        )
        
        benchmark.run_benchmark(
            "数据序列化性能",
            benchmark_data_serialization_performance
        )
        
        benchmark.run_benchmark(
            "混合工作负载性能",
            benchmark_mixed_workload_performance
        )
        
        benchmark.run_benchmark(
            "大规模并发性能",
            benchmark_large_scale_concurrency
        )
        
        benchmark.run_benchmark(
            "长时间运行稳定性",
            benchmark_long_running_stability
        )
        
    finally:
        # 停止监控
        benchmark.stop_monitoring()
    
    # 生成性能报告
    report = benchmark.generate_report()
    
    print("\n" + "=" * 60)
    print("性能基准测试摘要")
    print("=" * 60)
    
    summary = report['summary']
    print(f"总测试数: {summary['total_tests']}")
    print(f"总操作数: {summary['total_operations']:,}")
    print(f"总耗时: {summary['total_duration']:.2f}s")
    print(f"平均吞吐量: {summary['average_throughput']:.1f} 操作/秒")
    print(f"平均CPU使用率: {summary['average_cpu_usage']:.1f}%")
    print(f"平均成功率: {summary['average_success_rate']:.1f}%")
    print(f"总内存变化: {summary['total_memory_delta_mb']:+.1f} MB")
    
    # 显示各项测试的详细结果
    print("\n详细测试结果:")
    print("-" * 60)
    for result in benchmark.results:
        print(f"{result.test_name}:")
        print(f"  吞吐量: {result.throughput:.1f} 操作/秒")
        print(f"  成功率: {result.success_rate:.1f}%")
        print(f"  内存使用: {result.memory_usage['delta_mb']:+.1f} MB")
        print(f"  CPU使用: {result.cpu_usage:.1f}%")
        print()
    
    # 保存详细报告
    report_file = "performance_benchmark_report.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"✓ 详细性能报告已保存到: {report_file}")
    print("\n" + "=" * 60)
    print("所有性能基准测试完成!")
    print("=" * 60)