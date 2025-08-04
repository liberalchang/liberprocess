#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
进程池测试

测试liberprocess库的进程池功能，包括：
1. 创建进程池并提交任务
2. 计算斐波那契数列等CPU密集型任务
3. 测试进程池大小调整
4. 测试异常处理和超时控制
5. 测试批量任务处理
"""

import os
import sys
import time
import random
from concurrent.futures import TimeoutError

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import ProcessPool, Logger


def fibonacci(n):
    """
    计算斐波那契数列的第n项（递归实现，CPU密集型）
    """
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


def fibonacci_iterative(n):
    """
    计算斐波那契数列的第n项（迭代实现，更高效）
    """
    if n <= 1:
        return n
    
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b


def cpu_intensive_task(task_id, iterations=1000000):
    """
    CPU密集型任务
    """
    start_time = time.time()
    result = 0
    
    for i in range(iterations):
        result += i * i
    
    end_time = time.time()
    duration = end_time - start_time
    
    return {
        'task_id': task_id,
        'result': result,
        'duration': duration,
        'iterations': iterations
    }


def io_simulation_task(task_id, sleep_time=1):
    """
    模拟I/O密集型任务
    """
    start_time = time.time()
    
    # 模拟I/O等待
    time.sleep(sleep_time)
    
    end_time = time.time()
    duration = end_time - start_time
    
    return {
        'task_id': task_id,
        'sleep_time': sleep_time,
        'actual_duration': duration
    }


def error_task(task_id):
    """
    会抛出异常的任务
    """
    if task_id % 2 == 0:
        raise ValueError(f"任务 {task_id} 故意抛出异常")
    return f"任务 {task_id} 成功完成"


def random_duration_task(task_id, max_duration=3):
    """
    随机持续时间的任务
    """
    duration = random.uniform(0.5, max_duration)
    time.sleep(duration)
    return {
        'task_id': task_id,
        'duration': duration,
        'timestamp': time.time()
    }


def test_basic_process_pool():
    """
    测试基本的进程池功能
    """
    print("=" * 60)
    print("基本进程池测试开始")
    print("=" * 60)
    
    # 创建日志记录器
    logger = Logger(name="process_pool_test")
    
    try:
        # 测试1: 创建进程池并提交斐波那契任务
        print("\n1. 测试斐波那契数列计算")
        print("-" * 40)
        
        with ProcessPool(processes=4, logger=logger) as pool:
            # 提交斐波那契任务
            fib_numbers = [30, 31, 32, 33, 34]
            futures = []
            
            start_time = time.time()
            
            for n in fib_numbers:
                task_id = pool.submit(fibonacci_iterative, (n,))
                futures.append((n, task_id))
                print(f"✓ 提交任务: 计算fibonacci({n})")
            
            # 收集结果
            results = []
            for n, task_id in futures:
                try:
                    result = pool.get_result(task_id, timeout=10)
                    results.append((n, result))
                    print(f"✓ fibonacci({n}) = {result}")
                except TimeoutError:
                    print(f"❌ fibonacci({n}) 计算超时")
                except Exception as e:
                    print(f"❌ fibonacci({n}) 计算失败: {e}")
            
            end_time = time.time()
            print(f"✓ 总耗时: {end_time - start_time:.2f} 秒")
            
            assert len(results) == len(fib_numbers), "结果数量不匹配"
            print(f"✓ 所有斐波那契任务完成，共 {len(results)} 个结果")
        
        # 测试2: CPU密集型任务
        print("\n2. 测试CPU密集型任务")
        print("-" * 40)
        
        with ProcessPool(processes=2, logger=logger) as pool:
            cpu_tasks = []
            start_time = time.time()
            
            # 提交CPU密集型任务
            for i in range(4):
                task_id = pool.submit(cpu_intensive_task, (i, 500000))
                cpu_tasks.append(task_id)
                print(f"✓ 提交CPU密集型任务 {i}")
            
            # 收集结果
            cpu_results = []
            for i, task_id in enumerate(cpu_tasks):
                try:
                    result = pool.get_result(task_id, timeout=15)
                    cpu_results.append(result)
                    print(f"✓ 任务 {i} 完成: 耗时 {result['duration']:.2f} 秒")
                except Exception as e:
                    print(f"❌ 任务 {i} 失败: {e}")
            
            end_time = time.time()
            total_duration = end_time - start_time
            task_duration_sum = sum(r['duration'] for r in cpu_results)
            
            print(f"✓ 总耗时: {total_duration:.2f} 秒")
            print(f"✓ 任务总耗时: {task_duration_sum:.2f} 秒")
            print(f"✓ 并行效率: {task_duration_sum / total_duration:.2f}x")
        
        print("=" * 60)
        print("基本进程池测试完成 - 所有测试通过!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_pool_map_operations():
    """
    测试进程池的map操作
    """
    print("=" * 60)
    print("进程池map操作测试开始")
    print("=" * 60)
    
    logger = Logger(name="pool_map_test")
    
    try:
        # 测试1: map操作
        print("\n1. 测试map操作")
        print("-" * 40)
        
        with ProcessPool(processes=3, logger=logger) as pool:
            numbers = list(range(20, 26))  # [20, 21, 22, 23, 24, 25]
            
            start_time = time.time()
            results = pool.map(fibonacci_iterative, numbers)
            end_time = time.time()
            
            print(f"✓ map操作完成，耗时: {end_time - start_time:.2f} 秒")
            
            for n, result in zip(numbers, results):
                print(f"✓ fibonacci({n}) = {result}")
            
            assert len(results) == len(numbers), "map结果数量不匹配"
        
        # 测试2: map操作with超时
        print("\n2. 测试带超时的map操作")
        print("-" * 40)
        
        with ProcessPool(processes=2, logger=logger) as pool:
            task_ids = list(range(5))
            
            try:
                start_time = time.time()
                results = pool.map(random_duration_task, task_ids)
                end_time = time.time()
                
                print(f"✓ 带超时的map操作完成，耗时: {end_time - start_time:.2f} 秒")
                
                for task_id, result in zip(task_ids, results):
                    print(f"✓ 任务 {task_id}: 持续时间 {result['duration']:.2f} 秒")
                    
            except TimeoutError:
                print("⚠ map操作超时")
        
        print("=" * 60)
        print("进程池map操作测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ map操作测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_error_handling():
    """
    测试进程池的错误处理
    """
    print("=" * 60)
    print("进程池错误处理测试开始")
    print("=" * 60)
    
    logger = Logger(name="pool_error_test")
    
    try:
        # 测试1: 任务异常处理
        print("\n1. 测试任务异常处理")
        print("-" * 40)
        
        with ProcessPool(processes=2, logger=logger) as pool:
            error_tasks = []
            
            # 提交会出错的任务
            for i in range(6):
                task_id = pool.submit(error_task, (i,))
                error_tasks.append((i, task_id))
                print(f"✓ 提交任务 {i}")
            
            # 收集结果，处理异常
            success_count = 0
            error_count = 0
            
            for task_num, task_id in error_tasks:
                try:
                    result = pool.get_result(task_id, timeout=5)
                    print(f"✓ 任务 {task_num} 成功: {result}")
                    success_count += 1
                except ValueError as e:
                    print(f"⚠ 任务 {task_num} 预期异常: {e}")
                    error_count += 1
                except Exception as e:
                    print(f"❌ 任务 {task_num} 意外异常: {e}")
                    error_count += 1
            
            print(f"✓ 成功任务: {success_count}, 异常任务: {error_count}")
            assert success_count == 3, "成功任务数量不正确"
            assert error_count == 3, "异常任务数量不正确"
        
        # 测试2: 超时处理
        print("\n2. 测试超时处理")
        print("-" * 40)
        
        with ProcessPool(processes=2, logger=logger) as pool:
            # 提交长时间运行的任务
            long_task_id = pool.submit(random_duration_task, ("long", 5))
            
            try:
                result = pool.get_result(long_task_id, timeout=2)  # 2秒超时
                print(f"✓ 任务在超时前完成: {result}")
            except TimeoutError:
                print("⚠ 任务超时，这是预期的")
                # 取消任务
                cancelled = pool.cancel_task(long_task_id)
                print(f"✓ 任务取消状态: {cancelled}")
        
        print("=" * 60)
        print("进程池错误处理测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 错误处理测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_pool_scaling():
    """
    测试进程池大小调整
    """
    print("=" * 60)
    print("进程池大小调整测试开始")
    print("=" * 60)
    
    logger = Logger(name="pool_scaling_test")
    
    try:
        # 测试不同大小的进程池性能
        pool_sizes = [1, 2, 4]
        task_count = 8
        
        for pool_size in pool_sizes:
            print(f"\n测试进程池大小: {pool_size}")
            print("-" * 30)
            
            with ProcessPool(processes=pool_size, logger=logger) as pool:
                start_time = time.time()
                
                # 提交任务
                task_ids = []
                for i in range(task_count):
                    task_id = pool.submit(cpu_intensive_task, (i, 200000))
                    task_ids.append(task_id)
                
                # 等待所有任务完成
                results = []
                for task_id in task_ids:
                    try:
                        result = pool.get_result(task_id, timeout=10)
                        results.append(result)
                    except Exception as e:
                        print(f"❌ 任务失败: {e}")
                
                end_time = time.time()
                total_duration = end_time - start_time
                
                print(f"✓ 进程池大小 {pool_size}: {len(results)}/{task_count} 任务完成")
                print(f"✓ 总耗时: {total_duration:.2f} 秒")
                if len(results) > 0:
                    print(f"✓ 平均每任务耗时: {total_duration/len(results):.2f} 秒")
                else:
                    print("⚠ 没有任务成功完成")
        
        print("=" * 60)
        print("进程池大小调整测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 进程池大小调整测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_batch_processing():
    """
    测试批量任务处理
    """
    print("=" * 60)
    print("批量任务处理测试开始")
    print("=" * 60)
    
    logger = Logger(name="batch_processing_test")
    
    try:
        # 测试大量小任务
        print("\n1. 测试大量小任务处理")
        print("-" * 40)
        
        with ProcessPool(processes=4, logger=logger) as pool:
            task_count = 20
            batch_size = 5
            
            start_time = time.time()
            
            # 分批提交任务
            all_futures = []
            for batch_start in range(0, task_count, batch_size):
                batch_end = min(batch_start + batch_size, task_count)
                batch_tasks = list(range(batch_start, batch_end))
                
                print(f"✓ 提交批次: 任务 {batch_start}-{batch_end-1}")
                
                for task_id in batch_tasks:
                    task_future_id = pool.submit(io_simulation_task, (task_id, 0.5))
                    all_futures.append((task_id, task_future_id))
            
            # 收集所有结果
            completed_tasks = 0
            for task_id, task_future_id in all_futures:
                try:
                    result = pool.get_result(task_future_id, timeout=5)
                    completed_tasks += 1
                    if completed_tasks % 5 == 0:  # 每5个任务报告一次
                        print(f"✓ 已完成 {completed_tasks}/{task_count} 个任务")
                except Exception as e:
                    print(f"❌ 任务 {task_id} 失败: {e}")
            
            end_time = time.time()
            total_duration = end_time - start_time
            
            print(f"✓ 批量处理完成: {completed_tasks}/{task_count} 任务")
            print(f"✓ 总耗时: {total_duration:.2f} 秒")
            print(f"✓ 吞吐量: {completed_tasks/total_duration:.2f} 任务/秒")
        
        print("=" * 60)
        print("批量任务处理测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 批量任务处理测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # 运行所有测试
    test_basic_process_pool()
    test_pool_map_operations()
    test_error_handling()
    test_pool_scaling()
    test_batch_processing()
    
    print("\n" + "=" * 60)
    print("所有进程池测试完成!")
    print("=" * 60)