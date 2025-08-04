#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
错误处理和异常测试

测试liberprocess库在各种异常情况下的处理能力，包括：
1. 进程异常处理
2. 通信异常处理
3. 资源不足异常
4. 超时异常处理
5. 数据异常处理
6. 系统级异常处理
7. 恢复机制测试
"""

import os
import sys
import time
import signal
import random
import threading
import multiprocessing
import unittest
from unittest.mock import patch, MagicMock
from concurrent.futures import TimeoutError
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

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
# 异常测试数据结构
# ============================================================================

@dataclass
class ErrorTestResult:
    """错误测试结果"""
    test_name: str
    expected_error: str
    actual_error: Optional[str]
    error_handled: bool
    recovery_successful: bool
    additional_info: Dict[str, Any] = None


class ErrorTestFramework:
    """错误测试框架"""
    
    def __init__(self, logger):
        self.logger = logger
        self.test_results = []
    
    def run_error_test(self, test_name, test_func, expected_error_type, *args, **kwargs):
        """运行错误测试"""
        self.logger.info(f"运行错误测试: {test_name}")
        print(f"\n{'='*50}")
        print(f"错误测试: {test_name}")
        print(f"预期错误类型: {expected_error_type.__name__}")
        print(f"{'='*50}")
        
        actual_error = None
        error_handled = False
        recovery_successful = False
        additional_info = {}
        
        try:
            result = test_func(*args, **kwargs)
            
            # 如果函数正常返回，检查是否是预期的恢复
            if isinstance(result, dict):
                error_handled = result.get('error_handled', False)
                recovery_successful = result.get('recovery_successful', False)
                additional_info = result.get('additional_info', {})
            
            if not error_handled:
                print(f"❌ 测试失败: 预期 {expected_error_type.__name__} 但没有发生错误")
            else:
                print(f"✓ 错误被正确处理")
                if recovery_successful:
                    print(f"✓ 恢复机制成功")
        
        except expected_error_type as e:
            actual_error = str(e)
            error_handled = True
            print(f"✓ 捕获到预期错误: {e}")
        
        except Exception as e:
            actual_error = str(e)
            print(f"❌ 捕获到意外错误: {type(e).__name__}: {e}")
        
        # 记录测试结果
        test_result = ErrorTestResult(
            test_name=test_name,
            expected_error=expected_error_type.__name__,
            actual_error=actual_error,
            error_handled=error_handled,
            recovery_successful=recovery_successful,
            additional_info=additional_info
        )
        
        self.test_results.append(test_result)
        self.logger.info(f"错误测试 {test_name} 完成: 错误处理={error_handled}, 恢复={recovery_successful}")
    
    def generate_error_report(self):
        """生成错误测试报告"""
        if not self.test_results:
            return {}
        
        total_tests = len(self.test_results)
        handled_errors = sum(1 for r in self.test_results if r.error_handled)
        successful_recoveries = sum(1 for r in self.test_results if r.recovery_successful)
        
        return {
            'summary': {
                'total_tests': total_tests,
                'handled_errors': handled_errors,
                'successful_recoveries': successful_recoveries,
                'error_handling_rate': (handled_errors / total_tests) * 100,
                'recovery_rate': (successful_recoveries / total_tests) * 100
            },
            'test_results': [
                {
                    'test_name': r.test_name,
                    'expected_error': r.expected_error,
                    'actual_error': r.actual_error,
                    'error_handled': r.error_handled,
                    'recovery_successful': r.recovery_successful,
                    'additional_info': r.additional_info
                }
                for r in self.test_results
            ]
        }


# ============================================================================
# 异常任务函数
# ============================================================================

def task_that_raises_exception(exception_type="ValueError", delay=0):
    """抛出指定异常的任务"""
    if delay > 0:
        time.sleep(delay)
    
    if exception_type == "ValueError":
        raise ValueError("这是一个测试用的 ValueError")
    elif exception_type == "RuntimeError":
        raise RuntimeError("这是一个测试用的 RuntimeError")
    elif exception_type == "MemoryError":
        raise MemoryError("这是一个测试用的 MemoryError")
    elif exception_type == "KeyboardInterrupt":
        raise KeyboardInterrupt("这是一个测试用的 KeyboardInterrupt")
    elif exception_type == "SystemExit":
        sys.exit(1)
    else:
        raise Exception(f"未知异常类型: {exception_type}")


def task_that_hangs(duration=60):
    """挂起指定时间的任务"""
    time.sleep(duration)
    return "任务完成"


def task_that_consumes_memory(size_mb=100):
    """消耗大量内存的任务"""
    try:
        # 尝试分配大量内存
        data = bytearray(size_mb * 1024 * 1024)
        time.sleep(1)
        return len(data)
    except MemoryError:
        raise MemoryError(f"无法分配 {size_mb} MB 内存")


def task_that_creates_many_processes(count=50):
    """创建大量子进程的任务"""
    processes = []
    try:
        for i in range(count):
            p = multiprocessing.Process(target=time.sleep, args=(0.1,))
            p.start()
            processes.append(p)
        
        # 等待所有进程完成
        for p in processes:
            p.join()
        
        return count
    
    except Exception as e:
        # 清理进程
        for p in processes:
            if p.is_alive():
                p.terminate()
        raise e


def task_with_invalid_data():
    """处理无效数据的任务"""
    # 尝试处理各种无效数据
    invalid_data = [
        None,
        float('inf'),
        float('nan'),
        object(),
        lambda x: x,
        {"circular": None}
    ]
    
    # 创建循环引用
    invalid_data[-1]["circular"] = invalid_data[-1]
    
    results = []
    for data in invalid_data:
        try:
            # 尝试序列化无效数据
            import pickle
            serialized = pickle.dumps(data)
            results.append("成功")
        except Exception as e:
            results.append(f"失败: {type(e).__name__}")
    
    return results


# ============================================================================
# 错误处理测试函数
# ============================================================================

def test_process_exception_handling():
    """测试进程异常处理"""
    logger = Logger(name="process_exception_test")
    manager = ProcessManager(logger=logger)
    
    error_handled = False
    recovery_successful = False
    additional_info = {}
    
    try:
        # 创建会抛出异常的进程
        process_name = "exception_process"
        success = manager.create_process(
            name=process_name,
            target=task_that_raises_exception,
            args=("ValueError",)
        )
        
        if success:
            manager.start_process(process_name)
            time.sleep(2)  # 等待进程执行
            
            # 检查进程状态
            info = manager.get_process_info(process_name)
            if info:
                additional_info['process_status'] = info
                
                # 如果进程已经结束（由于异常），说明异常被处理了
                if not info['is_alive']:
                    error_handled = True
                    
                    # 尝试重启进程作为恢复机制
                    restart_success = manager.restart_process(process_name)
                    if restart_success:
                        recovery_successful = True
                        additional_info['restart_attempted'] = True
        
        return {
            'error_handled': error_handled,
            'recovery_successful': recovery_successful,
            'additional_info': additional_info
        }
    
    finally:
        manager.cleanup()


def test_communication_timeout_handling():
    """测试通信超时处理"""
    logger = Logger(name="comm_timeout_test")
    queue_comm = QueueCommunication(logger=logger)
    
    error_handled = False
    recovery_successful = False
    additional_info = {}
    
    try:
        queue_comm.start()
        
        # 尝试接收消息但设置很短的超时
        start_time = time.time()
        try:
            message = queue_comm.receive_message(timeout=0.1)
            if message is None:
                error_handled = True  # 超时被正确处理
                additional_info['timeout_handled'] = True
        except Exception as e:
            additional_info['exception'] = str(e)
        
        duration = time.time() - start_time
        additional_info['actual_duration'] = duration
        
        # 测试恢复：发送一条消息然后接收
        try:
            queue_comm.send_message({"test": "recovery"})
            recovery_message = queue_comm.receive_message(timeout=1.0)
            if recovery_message:
                recovery_successful = True
                additional_info['recovery_message'] = recovery_message
        except Exception as e:
            additional_info['recovery_error'] = str(e)
        
        return {
            'error_handled': error_handled,
            'recovery_successful': recovery_successful,
            'additional_info': additional_info
        }
    
    finally:
        queue_comm.stop()


def test_resource_exhaustion_handling():
    """测试资源耗尽处理"""
    logger = Logger(name="resource_exhaustion_test")
    pool = ProcessPool(max_workers=2, logger=logger)  # 限制工作进程数
    
    error_handled = False
    recovery_successful = False
    additional_info = {}
    
    try:
        # 提交大量任务，超过进程池容量
        futures = []
        task_count = 10
        
        for i in range(task_count):
            try:
                future = pool.submit(task_that_hangs, 2)  # 每个任务挂起2秒
                futures.append(future)
            except Exception as e:
                additional_info['submission_error'] = str(e)
                error_handled = True
                break
        
        # 尝试获取结果，测试超时处理
        completed_tasks = 0
        timeout_errors = 0
        
        for future in futures:
            try:
                result = future.get(timeout=1)  # 设置较短超时
                completed_tasks += 1
            except TimeoutError:
                timeout_errors += 1
                error_handled = True
            except Exception as e:
                additional_info['task_error'] = str(e)
        
        additional_info.update({
            'submitted_tasks': len(futures),
            'completed_tasks': completed_tasks,
            'timeout_errors': timeout_errors
        })
        
        # 测试恢复：等待任务完成
        if timeout_errors > 0:
            time.sleep(3)  # 等待任务自然完成
            
            # 重新检查任务状态
            final_completed = 0
            for future in futures:
                try:
                    result = future.get(timeout=0.1)
                    final_completed += 1
                except:
                    pass
            
            if final_completed > completed_tasks:
                recovery_successful = True
                additional_info['final_completed_tasks'] = final_completed
        
        return {
            'error_handled': error_handled,
            'recovery_successful': recovery_successful,
            'additional_info': additional_info
        }
    
    finally:
        pool.shutdown()


def test_data_validation_error_handling():
    """测试数据验证错误处理"""
    logger = Logger(name="data_validation_test")
    validator = DataValidator(logger=logger)
    
    error_handled = False
    recovery_successful = False
    additional_info = {}
    
    # 定义验证规则
    schema = {
        'name': {'type': 'string', 'required': True},
        'age': {'type': 'integer', 'min': 0, 'max': 150},
        'email': {'type': 'string', 'pattern': r'^[\w\.-]+@[\w\.-]+\.\w+$'}
    }
    
    # 测试无效数据
    invalid_data_sets = [
        {},  # 缺少必需字段
        {'name': 123, 'age': 25, 'email': 'test@example.com'},  # 错误类型
        {'name': 'John', 'age': -5, 'email': 'test@example.com'},  # 超出范围
        {'name': 'John', 'age': 25, 'email': 'invalid-email'},  # 格式错误
        {'name': 'John', 'age': 'twenty-five', 'email': 'test@example.com'},  # 类型错误
    ]
    
    validation_results = []
    
    for i, data in enumerate(invalid_data_sets):
        try:
            is_valid = validator.validate(data, schema)
            validation_results.append({
                'data_index': i,
                'is_valid': is_valid,
                'data': data
            })
            
            if not is_valid:
                error_handled = True
        
        except Exception as e:
            validation_results.append({
                'data_index': i,
                'error': str(e),
                'data': data
            })
            error_handled = True
    
    additional_info['validation_results'] = validation_results
    
    # 测试恢复：使用有效数据
    valid_data = {
        'name': 'John Doe',
        'age': 30,
        'email': 'john.doe@example.com'
    }
    
    try:
        is_valid = validator.validate(valid_data, schema)
        if is_valid:
            recovery_successful = True
            additional_info['valid_data_test'] = 'passed'
    except Exception as e:
        additional_info['recovery_error'] = str(e)
    
    return {
        'error_handled': error_handled,
        'recovery_successful': recovery_successful,
        'additional_info': additional_info
    }


def test_serialization_error_handling():
    """测试序列化错误处理"""
    logger = Logger(name="serialization_test")
    serializer = DataSerializer(logger=logger)
    
    error_handled = False
    recovery_successful = False
    additional_info = {}
    
    # 测试无法序列化的数据
    unserializable_data = [
        lambda x: x,  # 函数
        open(__file__, 'r'),  # 文件对象
        threading.Lock(),  # 锁对象
        type('TestClass', (), {}),  # 类对象
    ]
    
    serialization_results = []
    
    for i, data in enumerate(unserializable_data):
        try:
            serialized = serializer.serialize(data)
            serialization_results.append({
                'data_index': i,
                'success': True,
                'data_type': type(data).__name__
            })
        except Exception as e:
            serialization_results.append({
                'data_index': i,
                'error': str(e),
                'error_type': type(e).__name__,
                'data_type': type(data).__name__
            })
            error_handled = True
    
    additional_info['serialization_results'] = serialization_results
    
    # 关闭文件对象
    try:
        unserializable_data[1].close()
    except:
        pass
    
    # 测试恢复：使用可序列化的数据
    serializable_data = {
        'string': 'test',
        'number': 42,
        'list': [1, 2, 3],
        'dict': {'nested': 'value'}
    }
    
    try:
        serialized = serializer.serialize(serializable_data)
        deserialized = serializer.deserialize(serialized)
        
        if deserialized == serializable_data:
            recovery_successful = True
            additional_info['recovery_test'] = 'passed'
    except Exception as e:
        additional_info['recovery_error'] = str(e)
    
    return {
        'error_handled': error_handled,
        'recovery_successful': recovery_successful,
        'additional_info': additional_info
    }


def test_process_termination_handling():
    """测试进程终止处理"""
    logger = Logger(name="termination_test")
    manager = ProcessManager(logger=logger)
    
    error_handled = False
    recovery_successful = False
    additional_info = {}
    
    try:
        # 创建长时间运行的进程
        process_name = "long_running_process"
        success = manager.create_process(
            name=process_name,
            target=task_that_hangs,
            args=(30,)  # 挂起30秒
        )
        
        if success:
            manager.start_process(process_name)
            time.sleep(1)  # 让进程开始运行
            
            # 检查进程是否在运行
            info = manager.get_process_info(process_name)
            if info and info['is_alive']:
                additional_info['process_started'] = True
                
                # 强制终止进程
                try:
                    terminate_success = manager.terminate_process(process_name)
                    if terminate_success:
                        error_handled = True
                        additional_info['termination_success'] = True
                        
                        # 等待进程终止
                        time.sleep(2)
                        
                        # 检查进程是否已终止
                        final_info = manager.get_process_info(process_name)
                        if final_info and not final_info['is_alive']:
                            recovery_successful = True
                            additional_info['process_terminated'] = True
                
                except Exception as e:
                    additional_info['termination_error'] = str(e)
        
        return {
            'error_handled': error_handled,
            'recovery_successful': recovery_successful,
            'additional_info': additional_info
        }
    
    finally:
        manager.cleanup()


def test_memory_error_handling():
    """测试内存错误处理"""
    logger = Logger(name="memory_error_test")
    pool = ProcessPool(max_workers=2, logger=logger)
    
    error_handled = False
    recovery_successful = False
    additional_info = {}
    
    try:
        # 尝试分配大量内存（可能导致MemoryError）
        large_memory_size = 1000  # 1GB
        
        future = pool.submit(task_that_consumes_memory, large_memory_size)
        
        try:
            result = future.get(timeout=10)
            additional_info['memory_allocation_success'] = True
            additional_info['allocated_bytes'] = result
        
        except MemoryError as e:
            error_handled = True
            additional_info['memory_error'] = str(e)
        
        except Exception as e:
            additional_info['other_error'] = str(e)
        
        # 测试恢复：使用较小的内存分配
        small_memory_size = 10  # 10MB
        
        try:
            recovery_future = pool.submit(task_that_consumes_memory, small_memory_size)
            recovery_result = recovery_future.get(timeout=5)
            
            if recovery_result:
                recovery_successful = True
                additional_info['recovery_allocation'] = recovery_result
        
        except Exception as e:
            additional_info['recovery_error'] = str(e)
        
        return {
            'error_handled': error_handled,
            'recovery_successful': recovery_successful,
            'additional_info': additional_info
        }
    
    finally:
        pool.shutdown()


def test_deadlock_detection_and_recovery():
    """测试死锁检测和恢复"""
    logger = Logger(name="deadlock_test")
    
    error_handled = False
    recovery_successful = False
    additional_info = {}
    
    # 创建可能导致死锁的场景
    lock1 = multiprocessing.Lock()
    lock2 = multiprocessing.Lock()
    
    def deadlock_task_1():
        """可能导致死锁的任务1"""
        with lock1:
            time.sleep(0.5)
            with lock2:
                return "Task 1 completed"
    
    def deadlock_task_2():
        """可能导致死锁的任务2"""
        with lock2:
            time.sleep(0.5)
            with lock1:
                return "Task 2 completed"
    
    pool = ProcessPool(max_workers=2, logger=logger)
    
    try:
        # 同时启动两个可能死锁的任务
        future1 = pool.submit(deadlock_task_1)
        future2 = pool.submit(deadlock_task_2)
        
        # 设置较短的超时来检测死锁
        timeout = 3
        
        try:
            result1 = future1.get(timeout=timeout)
            result2 = future2.get(timeout=timeout)
            
            additional_info['both_tasks_completed'] = True
            additional_info['results'] = [result1, result2]
        
        except TimeoutError:
            error_handled = True
            additional_info['deadlock_detected'] = True
            
            # 尝试恢复：取消任务并重新启动
            try:
                # 注意：在实际实现中，可能需要更复杂的死锁恢复机制
                pool.shutdown(wait=False)
                
                # 创建新的进程池
                new_pool = ProcessPool(max_workers=2, logger=logger)
                
                # 重新执行任务，但使用不同的策略避免死锁
                def safe_task():
                    return "Safe task completed"
                
                recovery_future = new_pool.submit(safe_task)
                recovery_result = recovery_future.get(timeout=5)
                
                if recovery_result:
                    recovery_successful = True
                    additional_info['recovery_result'] = recovery_result
                
                new_pool.shutdown()
            
            except Exception as e:
                additional_info['recovery_error'] = str(e)
        
        except Exception as e:
            additional_info['other_error'] = str(e)
        
        return {
            'error_handled': error_handled,
            'recovery_successful': recovery_successful,
            'additional_info': additional_info
        }
    
    finally:
        pool.shutdown()


class TestErrorHandling(unittest.TestCase):
    """错误处理测试类"""
    
    def setUp(self):
        """测试设置"""
        self.logger = Logger(name="error_handling_tests")
        self.error_framework = ErrorTestFramework(self.logger)
    
    def test_all_error_scenarios(self):
        """测试所有错误场景"""
        print("\n开始运行错误处理和异常测试")
        print("=" * 60)
        
        # 运行各种错误测试
        test_cases = [
            ("进程异常处理", test_process_exception_handling, Exception),
            ("通信超时处理", test_communication_timeout_handling, Exception),
            ("资源耗尽处理", test_resource_exhaustion_handling, Exception),
            ("数据验证错误处理", test_data_validation_error_handling, Exception),
            ("序列化错误处理", test_serialization_error_handling, Exception),
            ("进程终止处理", test_process_termination_handling, Exception),
            ("内存错误处理", test_memory_error_handling, Exception),
            ("死锁检测和恢复", test_deadlock_detection_and_recovery, Exception),
        ]
        
        for test_name, test_func, expected_error in test_cases:
            self.error_framework.run_error_test(
                test_name, test_func, expected_error
            )
        
        # 生成错误测试报告
        report = self.error_framework.generate_error_report()
        
        print("\n" + "=" * 60)
        print("错误处理测试摘要")
        print("=" * 60)
        
        summary = report['summary']
        print(f"总测试数: {summary['total_tests']}")
        print(f"错误处理成功: {summary['handled_errors']}")
        print(f"恢复成功: {summary['successful_recoveries']}")
        print(f"错误处理率: {summary['error_handling_rate']:.1f}%")
        print(f"恢复成功率: {summary['recovery_rate']:.1f}%")
        
        # 显示详细结果
        print("\n详细测试结果:")
        print("-" * 60)
        for result in self.error_framework.test_results:
            status = "✓" if result.error_handled else "❌"
            recovery = "✓" if result.recovery_successful else "❌"
            print(f"{status} {result.test_name}")
            print(f"   错误处理: {result.error_handled} | 恢复: {result.recovery_successful}")
            if result.actual_error:
                print(f"   实际错误: {result.actual_error}")
            print()
        
        # 保存详细报告
        import json
        report_file = "error_handling_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"✓ 详细错误处理报告已保存到: {report_file}")
        
        # 断言：至少80%的错误应该被正确处理
        self.assertGreaterEqual(
            summary['error_handling_rate'], 80.0,
            f"错误处理率 {summary['error_handling_rate']:.1f}% 低于预期的80%"
        )


if __name__ == "__main__":
    # 运行错误处理测试
    unittest.main(verbosity=2)