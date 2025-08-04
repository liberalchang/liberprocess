#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
兼容性测试

测试liberprocess库在不同环境下的兼容性，包括：
1. Python版本兼容性
2. 操作系统兼容性
3. 多进程启动方法兼容性
4. 第三方库兼容性
5. 内存和CPU架构兼容性
6. 网络环境兼容性
7. 权限和安全兼容性
"""

import os
import sys
import time
import platform
import multiprocessing
import unittest
import subprocess
import threading
import tempfile
import shutil
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple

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


# ============================================================================
# 兼容性测试数据结构
# ============================================================================

@dataclass
class CompatibilityTestResult:
    """兼容性测试结果"""
    test_name: str
    environment_info: Dict[str, Any]
    test_passed: bool
    error_message: Optional[str]
    performance_metrics: Dict[str, float]
    warnings: List[str]
    additional_info: Dict[str, Any] = None


@dataclass
class SystemEnvironment:
    """系统环境信息"""
    python_version: str
    python_implementation: str
    operating_system: str
    architecture: str
    cpu_count: int
    memory_total_gb: float
    multiprocessing_start_method: str
    available_start_methods: List[str]


class CompatibilityTestFramework:
    """兼容性测试框架"""
    
    def __init__(self, logger):
        self.logger = logger
        self.test_results = []
        self.system_env = self._get_system_environment()
    
    def _get_system_environment(self):
        """获取系统环境信息"""
        try:
            import psutil
            memory_total = psutil.virtual_memory().total / (1024**3)
        except ImportError:
            memory_total = 0.0
        
        return SystemEnvironment(
            python_version=platform.python_version(),
            python_implementation=platform.python_implementation(),
            operating_system=platform.system(),
            architecture=platform.machine(),
            cpu_count=multiprocessing.cpu_count(),
            memory_total_gb=memory_total,
            multiprocessing_start_method=multiprocessing.get_start_method(),
            available_start_methods=multiprocessing.get_all_start_methods()
        )
    
    def run_compatibility_test(self, test_name, test_func, *args, **kwargs):
        """运行兼容性测试"""
        self.logger.info(f"运行兼容性测试: {test_name}")
        print(f"\n{'='*50}")
        print(f"兼容性测试: {test_name}")
        print(f"环境: {self.system_env.operating_system} {self.system_env.architecture}")
        print(f"Python: {self.system_env.python_version} ({self.system_env.python_implementation})")
        print(f"{'='*50}")
        
        test_passed = False
        error_message = None
        performance_metrics = {}
        warnings = []
        additional_info = {}
        
        start_time = time.time()
        
        try:
            result = test_func(*args, **kwargs)
            
            if isinstance(result, dict):
                test_passed = result.get('success', True)
                performance_metrics = result.get('performance_metrics', {})
                warnings = result.get('warnings', [])
                additional_info = result.get('additional_info', {})
                error_message = result.get('error_message')
            else:
                test_passed = bool(result)
            
            duration = time.time() - start_time
            performance_metrics['test_duration'] = duration
            
            if test_passed:
                print(f"✓ 测试通过 (耗时: {duration:.3f}s)")
            else:
                print(f"❌ 测试失败: {error_message or '未知错误'}")
            
            if warnings:
                for warning in warnings:
                    print(f"⚠️  警告: {warning}")
        
        except Exception as e:
            duration = time.time() - start_time
            performance_metrics['test_duration'] = duration
            error_message = str(e)
            print(f"❌ 测试异常: {e}")
            import traceback
            traceback.print_exc()
        
        # 记录测试结果
        test_result = CompatibilityTestResult(
            test_name=test_name,
            environment_info=self.system_env.__dict__,
            test_passed=test_passed,
            error_message=error_message,
            performance_metrics=performance_metrics,
            warnings=warnings,
            additional_info=additional_info
        )
        
        self.test_results.append(test_result)
        self.logger.info(f"兼容性测试 {test_name} 完成: {'通过' if test_passed else '失败'}")
    
    def generate_compatibility_report(self):
        """生成兼容性测试报告"""
        if not self.test_results:
            return {}
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results if r.test_passed)
        failed_tests = total_tests - passed_tests
        
        # 统计警告
        total_warnings = sum(len(r.warnings) for r in self.test_results)
        
        # 性能统计
        durations = [r.performance_metrics.get('test_duration', 0) for r in self.test_results]
        avg_duration = sum(durations) / len(durations) if durations else 0
        
        return {
            'system_environment': self.system_env.__dict__,
            'summary': {
                'total_tests': total_tests,
                'passed_tests': passed_tests,
                'failed_tests': failed_tests,
                'success_rate': (passed_tests / total_tests) * 100,
                'total_warnings': total_warnings,
                'average_test_duration': avg_duration
            },
            'test_results': [
                {
                    'test_name': r.test_name,
                    'test_passed': r.test_passed,
                    'error_message': r.error_message,
                    'performance_metrics': r.performance_metrics,
                    'warnings': r.warnings,
                    'additional_info': r.additional_info
                }
                for r in self.test_results
            ]
        }


# ============================================================================
# 兼容性测试任务函数
# ============================================================================

def simple_worker_task(data):
    """简单的工作任务"""
    return {
        'input': data,
        'result': data * 2,
        'pid': os.getpid(),
        'python_version': sys.version
    }


def cpu_bound_task(iterations=100000):
    """CPU密集型任务"""
    result = 0
    for i in range(iterations):
        result += i * i
    return result


def io_bound_task(file_size_kb=100):
    """IO密集型任务"""
    temp_file = tempfile.NamedTemporaryFile(delete=False)
    try:
        # 写入数据
        data = b'x' * (file_size_kb * 1024)
        temp_file.write(data)
        temp_file.flush()
        
        # 读取数据
        temp_file.seek(0)
        read_data = temp_file.read()
        
        return len(read_data)
    finally:
        temp_file.close()
        try:
            os.unlink(temp_file.name)
        except:
            pass


# ============================================================================
# 兼容性测试函数
# ============================================================================

def test_multiprocessing_start_methods():
    """测试多进程启动方法兼容性"""
    logger = Logger(name="start_methods_test")
    
    success = True
    performance_metrics = {}
    warnings = []
    additional_info = {}
    error_message = None
    
    available_methods = multiprocessing.get_all_start_methods()
    current_method = multiprocessing.get_start_method()
    
    additional_info['available_methods'] = available_methods
    additional_info['current_method'] = current_method
    
    method_results = {}
    
    for method in available_methods:
        try:
            # 在子进程中测试启动方法
            if method != current_method:
                # 注意：在运行时更改启动方法可能有限制
                warnings.append(f"无法在运行时测试启动方法 {method}，当前方法为 {current_method}")
                continue
            
            # 测试当前启动方法
            start_time = time.time()
            
            pool = ProcessPool(max_workers=2, logger=logger)
            futures = []
            
            for i in range(5):
                future = pool.submit(simple_worker_task, i)
                futures.append(future)
            
            results = []
            for future in futures:
                try:
                    result = future.get(timeout=10)
                    results.append(result)
                except Exception as e:
                    warnings.append(f"任务执行失败: {e}")
            
            pool.shutdown()
            
            duration = time.time() - start_time
            method_results[method] = {
                'success': len(results) == 5,
                'duration': duration,
                'results_count': len(results)
            }
            
            performance_metrics[f'{method}_duration'] = duration
        
        except Exception as e:
            method_results[method] = {
                'success': False,
                'error': str(e)
            }
            warnings.append(f"启动方法 {method} 测试失败: {e}")
    
    additional_info['method_results'] = method_results
    
    # 检查是否至少有一个方法成功
    successful_methods = [m for m, r in method_results.items() if r.get('success', False)]
    if not successful_methods:
        success = False
        error_message = "所有启动方法都失败了"
    
    return {
        'success': success,
        'performance_metrics': performance_metrics,
        'warnings': warnings,
        'additional_info': additional_info,
        'error_message': error_message
    }


def test_python_version_compatibility():
    """测试Python版本兼容性"""
    logger = Logger(name="python_version_test")
    
    success = True
    performance_metrics = {}
    warnings = []
    additional_info = {}
    error_message = None
    
    # 获取Python版本信息
    version_info = {
        'version': platform.python_version(),
        'version_info': sys.version_info,
        'implementation': platform.python_implementation(),
        'compiler': platform.python_compiler()
    }
    
    additional_info['python_info'] = version_info
    
    # 检查最低版本要求
    min_version = (3, 7)  # liberprocess 最低支持 Python 3.7
    if sys.version_info < min_version:
        success = False
        error_message = f"Python版本 {platform.python_version()} 低于最低要求 {'.'.join(map(str, min_version))}"
        return {
            'success': success,
            'error_message': error_message,
            'additional_info': additional_info
        }
    
    # 测试版本特定功能
    try:
        start_time = time.time()
        
        # 测试基本功能
        manager = ProcessManager(logger=logger)
        
        process_name = "version_test_process"
        create_success = manager.create_process(
            name=process_name,
            target=simple_worker_task,
            args=(42,)
        )
        
        if create_success:
            manager.start_process(process_name)
            time.sleep(2)
            
            info = manager.get_process_info(process_name)
            if info:
                additional_info['process_info'] = info
            else:
                warnings.append("无法获取进程信息")
        else:
            warnings.append("进程创建失败")
        
        manager.cleanup()
        
        duration = time.time() - start_time
        performance_metrics['basic_test_duration'] = duration
        
        # 检查Python实现特定的警告
        if platform.python_implementation() != 'CPython':
            warnings.append(f"使用非CPython实现: {platform.python_implementation()}，某些功能可能受限")
        
        # 检查版本特定的功能
        if sys.version_info >= (3, 8):
            additional_info['supports_shared_memory'] = True
        else:
            warnings.append("Python < 3.8，不支持 multiprocessing.shared_memory")
        
        if sys.version_info >= (3, 9):
            additional_info['supports_generic_types'] = True
        
    except Exception as e:
        success = False
        error_message = f"Python版本兼容性测试失败: {e}"
    
    return {
        'success': success,
        'performance_metrics': performance_metrics,
        'warnings': warnings,
        'additional_info': additional_info,
        'error_message': error_message
    }


def test_operating_system_compatibility():
    """测试操作系统兼容性"""
    logger = Logger(name="os_compatibility_test")
    
    success = True
    performance_metrics = {}
    warnings = []
    additional_info = {}
    error_message = None
    
    # 获取操作系统信息
    os_info = {
        'system': platform.system(),
        'release': platform.release(),
        'version': platform.version(),
        'machine': platform.machine(),
        'processor': platform.processor()
    }
    
    additional_info['os_info'] = os_info
    
    try:
        start_time = time.time()
        
        # 测试进程池在当前操作系统上的工作情况
        pool = ProcessPool(max_workers=2, logger=logger)
        
        # 提交不同类型的任务
        cpu_future = pool.submit(cpu_bound_task, 50000)
        io_future = pool.submit(io_bound_task, 50)
        
        # 获取结果
        cpu_result = cpu_future.get(timeout=10)
        io_result = io_future.get(timeout=10)
        
        pool.shutdown()
        
        duration = time.time() - start_time
        performance_metrics['os_test_duration'] = duration
        
        additional_info['cpu_result'] = cpu_result
        additional_info['io_result'] = io_result
        
        # 操作系统特定的检查
        if platform.system() == 'Windows':
            # Windows特定检查
            if multiprocessing.get_start_method() != 'spawn':
                warnings.append("Windows上推荐使用spawn启动方法")
            
            # 检查Windows版本
            if platform.release() in ['XP', 'Vista']:
                warnings.append("Windows版本较旧，可能存在兼容性问题")
        
        elif platform.system() == 'Linux':
            # Linux特定检查
            try:
                with open('/proc/version', 'r') as f:
                    kernel_version = f.read().strip()
                    additional_info['kernel_version'] = kernel_version
            except:
                warnings.append("无法读取Linux内核版本")
        
        elif platform.system() == 'Darwin':
            # macOS特定检查
            macos_version = platform.mac_ver()[0]
            additional_info['macos_version'] = macos_version
            
            if macos_version and macos_version < '10.14':
                warnings.append("macOS版本较旧，可能存在兼容性问题")
        
        else:
            warnings.append(f"未知操作系统: {platform.system()}，可能存在兼容性问题")
    
    except Exception as e:
        success = False
        error_message = f"操作系统兼容性测试失败: {e}"
    
    return {
        'success': success,
        'performance_metrics': performance_metrics,
        'warnings': warnings,
        'additional_info': additional_info,
        'error_message': error_message
    }


def test_third_party_library_compatibility():
    """测试第三方库兼容性"""
    logger = Logger(name="third_party_test")
    
    success = True
    performance_metrics = {}
    warnings = []
    additional_info = {}
    error_message = None
    
    # 检查关键第三方库
    libraries_to_check = [
        ('psutil', '进程和系统监控'),
        ('numpy', '数值计算'),
        ('pandas', '数据处理'),
        ('pickle', '数据序列化'),
        ('json', 'JSON处理'),
        ('threading', '线程支持'),
        ('concurrent.futures', '并发执行')
    ]
    
    library_status = {}
    
    for lib_name, description in libraries_to_check:
        try:
            if lib_name in ['pickle', 'json', 'threading', 'concurrent.futures']:
                # 标准库
                __import__(lib_name)
                library_status[lib_name] = {
                    'available': True,
                    'version': 'stdlib',
                    'description': description
                }
            else:
                # 第三方库
                lib = __import__(lib_name)
                version = getattr(lib, '__version__', 'unknown')
                library_status[lib_name] = {
                    'available': True,
                    'version': version,
                    'description': description
                }
        except ImportError:
            library_status[lib_name] = {
                'available': False,
                'version': None,
                'description': description
            }
            if lib_name == 'psutil':
                warnings.append("psutil未安装，进程监控功能将受限")
            else:
                warnings.append(f"{lib_name}未安装，{description}功能可能受限")
    
    additional_info['library_status'] = library_status
    
    try:
        start_time = time.time()
        
        # 测试数据序列化兼容性
        serializer = DataSerializer(logger=logger)
        
        test_data = {
            'string': 'test',
            'number': 42,
            'list': [1, 2, 3],
            'dict': {'nested': 'value'}
        }
        
        # 如果numpy可用，添加numpy数组
        if library_status.get('numpy', {}).get('available'):
            import numpy as np
            test_data['numpy_array'] = np.array([1, 2, 3, 4, 5])
        
        # 如果pandas可用，添加DataFrame
        if library_status.get('pandas', {}).get('available'):
            import pandas as pd
            test_data['pandas_df'] = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})
        
        # 测试序列化
        serialized = serializer.serialize(test_data)
        deserialized = serializer.deserialize(serialized)
        
        # 验证数据完整性（排除numpy和pandas对象的直接比较）
        basic_data = {k: v for k, v in test_data.items() 
                     if not k.startswith(('numpy_', 'pandas_'))}
        basic_deserialized = {k: v for k, v in deserialized.items() 
                             if not k.startswith(('numpy_', 'pandas_'))}
        
        if basic_data == basic_deserialized:
            additional_info['serialization_test'] = 'passed'
        else:
            warnings.append("数据序列化测试部分失败")
        
        duration = time.time() - start_time
        performance_metrics['library_test_duration'] = duration
    
    except Exception as e:
        success = False
        error_message = f"第三方库兼容性测试失败: {e}"
    
    return {
        'success': success,
        'performance_metrics': performance_metrics,
        'warnings': warnings,
        'additional_info': additional_info,
        'error_message': error_message
    }


def test_memory_architecture_compatibility():
    """测试内存和CPU架构兼容性"""
    logger = Logger(name="architecture_test")
    
    success = True
    performance_metrics = {}
    warnings = []
    additional_info = {}
    error_message = None
    
    # 获取架构信息
    arch_info = {
        'machine': platform.machine(),
        'processor': platform.processor(),
        'architecture': platform.architecture(),
        'cpu_count': multiprocessing.cpu_count()
    }
    
    try:
        import psutil
        memory_info = psutil.virtual_memory()
        arch_info.update({
            'memory_total_gb': memory_info.total / (1024**3),
            'memory_available_gb': memory_info.available / (1024**3),
            'memory_percent': memory_info.percent
        })
    except ImportError:
        warnings.append("psutil不可用，无法获取详细内存信息")
    
    additional_info['architecture_info'] = arch_info
    
    try:
        start_time = time.time()
        
        # 测试不同CPU核心数的进程池
        cpu_count = multiprocessing.cpu_count()
        test_worker_counts = [1, min(2, cpu_count), min(4, cpu_count), cpu_count]
        
        worker_test_results = {}
        
        for worker_count in test_worker_counts:
            try:
                pool_start = time.time()
                pool = ProcessPool(max_workers=worker_count, logger=logger)
                
                # 提交CPU密集型任务
                futures = []
                for i in range(worker_count * 2):
                    future = pool.submit(cpu_bound_task, 20000)
                    futures.append(future)
                
                # 收集结果
                results = []
                for future in futures:
                    try:
                        result = future.get(timeout=15)
                        results.append(result)
                    except Exception as e:
                        warnings.append(f"工作进程 {worker_count} 任务失败: {e}")
                
                pool.shutdown()
                
                pool_duration = time.time() - pool_start
                worker_test_results[worker_count] = {
                    'duration': pool_duration,
                    'completed_tasks': len(results),
                    'total_tasks': len(futures)
                }
                
                performance_metrics[f'workers_{worker_count}_duration'] = pool_duration
            
            except Exception as e:
                worker_test_results[worker_count] = {
                    'error': str(e)
                }
                warnings.append(f"工作进程数 {worker_count} 测试失败: {e}")
        
        additional_info['worker_test_results'] = worker_test_results
        
        # 架构特定检查
        machine = platform.machine().lower()
        if machine in ['x86_64', 'amd64']:
            additional_info['architecture_type'] = '64-bit x86'
        elif machine in ['i386', 'i686']:
            additional_info['architecture_type'] = '32-bit x86'
            warnings.append("32位架构可能在处理大数据时受限")
        elif machine.startswith('arm'):
            additional_info['architecture_type'] = 'ARM'
            warnings.append("ARM架构，性能特性可能与x86不同")
        else:
            additional_info['architecture_type'] = 'unknown'
            warnings.append(f"未知架构: {machine}")
        
        # 内存检查
        if 'memory_total_gb' in arch_info:
            if arch_info['memory_total_gb'] < 2:
                warnings.append("系统内存较少(<2GB)，大型任务可能失败")
            elif arch_info['memory_total_gb'] < 4:
                warnings.append("系统内存有限(<4GB)，建议限制并发进程数")
        
        duration = time.time() - start_time
        performance_metrics['architecture_test_duration'] = duration
    
    except Exception as e:
        success = False
        error_message = f"架构兼容性测试失败: {e}"
    
    return {
        'success': success,
        'performance_metrics': performance_metrics,
        'warnings': warnings,
        'additional_info': additional_info,
        'error_message': error_message
    }


def test_communication_compatibility():
    """测试通信机制兼容性"""
    logger = Logger(name="communication_test")
    
    success = True
    performance_metrics = {}
    warnings = []
    additional_info = {}
    error_message = None
    
    communication_results = {}
    
    # 测试不同的通信机制
    comm_types = [
        ('QueueCommunication', QueueCommunication),
        ('PipeCommunication', PipeCommunication),
        ('ManagerCommunication', ManagerCommunication)
    ]
    
    for comm_name, comm_class in comm_types:
        try:
            start_time = time.time()
            
            comm = comm_class(logger=logger)
            comm.start()
            
            # 测试消息发送和接收
            test_messages = [
                {'type': 'string', 'data': 'hello'},
                {'type': 'number', 'data': 42},
                {'type': 'list', 'data': [1, 2, 3]},
                {'type': 'dict', 'data': {'nested': 'value'}}
            ]
            
            sent_count = 0
            received_count = 0
            
            # 发送消息
            for msg in test_messages:
                try:
                    comm.send_message(msg)
                    sent_count += 1
                except Exception as e:
                    warnings.append(f"{comm_name} 发送消息失败: {e}")
            
            # 接收消息
            for _ in range(sent_count):
                try:
                    received_msg = comm.receive_message(timeout=2.0)
                    if received_msg:
                        received_count += 1
                except Exception as e:
                    warnings.append(f"{comm_name} 接收消息失败: {e}")
            
            comm.stop()
            
            duration = time.time() - start_time
            communication_results[comm_name] = {
                'sent_messages': sent_count,
                'received_messages': received_count,
                'success_rate': (received_count / sent_count) * 100 if sent_count > 0 else 0,
                'duration': duration
            }
            
            performance_metrics[f'{comm_name}_duration'] = duration
        
        except Exception as e:
            communication_results[comm_name] = {
                'error': str(e)
            }
            warnings.append(f"{comm_name} 测试失败: {e}")
    
    additional_info['communication_results'] = communication_results
    
    # 检查是否至少有一种通信方式成功
    successful_comms = [name for name, result in communication_results.items() 
                       if 'error' not in result and result.get('success_rate', 0) > 0]
    
    if not successful_comms:
        success = False
        error_message = "所有通信机制都失败了"
    
    return {
        'success': success,
        'performance_metrics': performance_metrics,
        'warnings': warnings,
        'additional_info': additional_info,
        'error_message': error_message
    }


class TestCompatibility(unittest.TestCase):
    """兼容性测试类"""
    
    def setUp(self):
        """测试设置"""
        self.logger = Logger(name="compatibility_tests")
        self.compat_framework = CompatibilityTestFramework(self.logger)
    
    def test_all_compatibility_scenarios(self):
        """测试所有兼容性场景"""
        print("\n开始运行兼容性测试")
        print("=" * 60)
        
        # 显示系统环境信息
        env = self.compat_framework.system_env
        print(f"系统环境:")
        print(f"  操作系统: {env.operating_system} {env.architecture}")
        print(f"  Python: {env.python_version} ({env.python_implementation})")
        print(f"  CPU核心数: {env.cpu_count}")
        print(f"  内存: {env.memory_total_gb:.1f} GB")
        print(f"  多进程启动方法: {env.multiprocessing_start_method}")
        print(f"  可用启动方法: {', '.join(env.available_start_methods)}")
        
        # 运行各种兼容性测试
        test_cases = [
            ("Python版本兼容性", test_python_version_compatibility),
            ("操作系统兼容性", test_operating_system_compatibility),
            ("多进程启动方法兼容性", test_multiprocessing_start_methods),
            ("第三方库兼容性", test_third_party_library_compatibility),
            ("内存和CPU架构兼容性", test_memory_architecture_compatibility),
            ("通信机制兼容性", test_communication_compatibility),
        ]
        
        for test_name, test_func in test_cases:
            self.compat_framework.run_compatibility_test(test_name, test_func)
        
        # 生成兼容性测试报告
        report = self.compat_framework.generate_compatibility_report()
        
        print("\n" + "=" * 60)
        print("兼容性测试摘要")
        print("=" * 60)
        
        summary = report['summary']
        print(f"总测试数: {summary['total_tests']}")
        print(f"通过测试: {summary['passed_tests']}")
        print(f"失败测试: {summary['failed_tests']}")
        print(f"成功率: {summary['success_rate']:.1f}%")
        print(f"总警告数: {summary['total_warnings']}")
        print(f"平均测试时间: {summary['average_test_duration']:.3f}s")
        
        # 显示详细结果
        print("\n详细测试结果:")
        print("-" * 60)
        for result in self.compat_framework.test_results:
            status = "✓" if result.test_passed else "❌"
            duration = result.performance_metrics.get('test_duration', 0)
            print(f"{status} {result.test_name} ({duration:.3f}s)")
            
            if result.warnings:
                for warning in result.warnings:
                    print(f"   ⚠️  {warning}")
            
            if result.error_message:
                print(f"   ❌ {result.error_message}")
            print()
        
        # 保存详细报告
        import json
        report_file = "compatibility_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"✓ 详细兼容性报告已保存到: {report_file}")
        
        # 断言：至少80%的测试应该通过
        self.assertGreaterEqual(
            summary['success_rate'], 80.0,
            f"兼容性测试成功率 {summary['success_rate']:.1f}% 低于预期的80%"
        )


if __name__ == "__main__":
    # 运行兼容性测试
    unittest.main(verbosity=2)