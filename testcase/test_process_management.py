#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
进程管理测试

测试liberprocess库的进程管理功能，包括：
1. 进程生命周期管理（创建、启动、停止、重启）
2. 进程状态查询和监控
3. 进程树结构分析
4. 进程方法行为验证（join、terminate、kill、is_alive等）
5. 进程信息获取和管理
"""

import os
import sys
import time
import psutil
import threading
from multiprocessing import current_process

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import (
    ProcessManager,
    ProcessCreator,
    Logger
)


# ============================================================================
# 测试任务函数
# ============================================================================

def long_running_task(task_id, duration=10):
    """
    长时间运行的任务
    """
    current_proc = current_process()
    print(f"[任务 {task_id}] 开始执行，进程PID: {current_proc.pid}")
    
    start_time = time.time()
    while time.time() - start_time < duration:
        print(f"[任务 {task_id}] 运行中... 已运行 {time.time() - start_time:.1f} 秒")
        time.sleep(1)
    
    print(f"[任务 {task_id}] 执行完成")
    return f"任务 {task_id} 完成"


def cpu_intensive_task(task_id, iterations=1000000):
    """
    CPU密集型任务
    """
    current_proc = current_process()
    print(f"[CPU任务 {task_id}] 开始执行，进程PID: {current_proc.pid}")
    
    # 执行CPU密集型计算
    result = 0
    for i in range(iterations):
        result += i * i
        if i % 100000 == 0:
            print(f"[CPU任务 {task_id}] 进度: {i/iterations*100:.1f}%")
    
    print(f"[CPU任务 {task_id}] 计算完成，结果: {result}")
    return result


def memory_intensive_task(task_id, size_mb=100):
    """
    内存密集型任务
    """
    current_proc = current_process()
    print(f"[内存任务 {task_id}] 开始执行，进程PID: {current_proc.pid}")
    
    # 分配大量内存
    data = []
    chunk_size = 1024 * 1024  # 1MB
    
    for i in range(size_mb):
        chunk = bytearray(chunk_size)
        data.append(chunk)
        print(f"[内存任务 {task_id}] 已分配 {i+1} MB 内存")
        time.sleep(0.1)
    
    print(f"[内存任务 {task_id}] 内存分配完成，总计 {size_mb} MB")
    
    # 保持内存占用一段时间
    time.sleep(5)
    
    print(f"[内存任务 {task_id}] 释放内存")
    del data
    return f"内存任务 {task_id} 完成"


def error_task(task_id):
    """
    会产生错误的任务
    """
    current_proc = current_process()
    print(f"[错误任务 {task_id}] 开始执行，进程PID: {current_proc.pid}")
    
    time.sleep(2)
    raise ValueError(f"任务 {task_id} 故意产生的错误")


def infinite_loop_task(task_id):
    """
    无限循环任务（用于测试终止功能）
    """
    current_proc = current_process()
    print(f"[无限循环任务 {task_id}] 开始执行，进程PID: {current_proc.pid}")
    
    counter = 0
    while True:
        counter += 1
        print(f"[无限循环任务 {task_id}] 循环次数: {counter}")
        time.sleep(1)


# ============================================================================
# 进程树分析函数
# ============================================================================

def print_process_tree(pid=None, level=0):
    """
    打印进程树结构
    """
    if pid is None:
        pid = os.getpid()
    
    try:
        process = psutil.Process(pid)
        indent = "  " * level
        
        # 获取进程信息
        info = {
            'pid': process.pid,
            'name': process.name(),
            'status': process.status(),
            'cpu_percent': process.cpu_percent(),
            'memory_percent': process.memory_percent(),
            'create_time': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(process.create_time()))
        }
        
        print(f"{indent}├─ PID: {info['pid']} | 名称: {info['name']} | 状态: {info['status']}")
        print(f"{indent}   CPU: {info['cpu_percent']:.1f}% | 内存: {info['memory_percent']:.1f}% | 创建时间: {info['create_time']}")
        
        # 递归打印子进程
        children = process.children(recursive=False)
        for child in children:
            print_process_tree(child.pid, level + 1)
            
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as e:
        print(f"{indent}├─ PID: {pid} | 错误: {e}")


def analyze_process_tree():
    """
    分析当前进程树
    """
    print("\n" + "=" * 60)
    print("当前进程树分析")
    print("=" * 60)
    
    current_pid = os.getpid()
    print(f"当前进程PID: {current_pid}")
    
    try:
        current_process_obj = psutil.Process(current_pid)
        parent = current_process_obj.parent()
        
        if parent:
            print(f"父进程PID: {parent.pid} | 名称: {parent.name()}")
            print("\n从父进程开始的进程树:")
            print_process_tree(parent.pid)
        else:
            print("\n从当前进程开始的进程树:")
            print_process_tree(current_pid)
            
    except Exception as e:
        print(f"分析进程树时出错: {e}")
        print("\n从当前进程开始的进程树:")
        print_process_tree(current_pid)


# ============================================================================
# 测试函数
# ============================================================================

def test_process_lifecycle():
    """
    测试进程生命周期管理
    """
    print("=" * 60)
    print("进程生命周期管理测试开始")
    print("=" * 60)
    
    logger = Logger(name="lifecycle_test")
    manager = ProcessManager(logger=logger)
    
    try:
        print("\n1. 测试进程创建和启动")
        print("-" * 40)
        
        # 创建多个不同类型的进程
        processes = [
            ('long_task', long_running_task, (1, 8)),
            ('cpu_task', cpu_intensive_task, (1, 500000)),
            ('memory_task', memory_intensive_task, (1, 50))
        ]
        
        for name, target, args in processes:
            success = manager.create_process(
                name=name,
                target=target,
                args=args
            )
            print(f"✓ 创建进程 '{name}': {'成功' if success else '失败'}")
            
            if success:
                start_success = manager.start_process(name)
                print(f"✓ 启动进程 '{name}': {'成功' if start_success else '失败'}")
                
                # 获取进程信息
                info = manager.get_process_info(name)
                if info:
                    status_info = info.get('status', '未知')
                    print(f"  - PID: {info['pid']} | 状态: {status_info} | 存活: {info['is_alive']}")
        
        print("\n2. 测试进程状态查询")
        print("-" * 40)
        
        time.sleep(2)  # 让进程运行一段时间
        
        # 查询所有进程状态
        all_processes = manager.list_processes()
        for proc_info in all_processes:
            print(f"进程 '{proc_info['name']}':")
            print(f"  - PID: {proc_info['pid']}")
            print(f"  - 守护进程: {proc_info['daemon']}")
            print(f"  - 存活: {proc_info['is_alive']}")
            print(f"  - 退出码: {proc_info['exitcode']}")
        
        print("\n3. 测试进程方法行为")
        print("-" * 40)
        
        # 测试 is_alive() 方法
        for name, _, _ in processes:
            is_alive = manager.is_alive(name)
            pid = manager.get_pid(name)
            exitcode = manager.get_exitcode(name)
            
            print(f"进程 '{name}':")
            print(f"  - is_alive(): {is_alive}")
            print(f"  - PID: {pid}")
            print(f"  - 退出码: {exitcode}")
        
        print("\n4. 测试进程停止")
        print("-" * 40)
        
        # 停止部分进程
        for name in ['long_task', 'memory_task']:
            print(f"正在停止进程 '{name}'...")
            stop_success = manager.stop_process(name, timeout=3.0)
            print(f"✓ 停止进程 '{name}': {'成功' if stop_success else '失败'}")
            
            # 检查停止后的状态
            time.sleep(1)
            is_alive = manager.is_alive(name)
            exitcode = manager.get_exitcode(name)
            print(f"  - 停止后存活状态: {is_alive}")
            print(f"  - 停止后退出码: {exitcode}")
        
        print("\n5. 测试进程重启")
        print("-" * 40)
        
        # 重启一个进程
        restart_name = 'long_task'
        print(f"正在重启进程 '{restart_name}'...")
        restart_success = manager.restart_process(restart_name)
        print(f"✓ 重启进程 '{restart_name}': {'成功' if restart_success else '失败'}")
        
        if restart_success:
            time.sleep(1)
            info = manager.get_process_info(restart_name)
            if info:
                status_info = info.get('status', '未知')
                print(f"  - 重启后PID: {info['pid']} | 状态: {status_info}")
        
        print("\n6. 等待进程完成")
        print("-" * 40)
        
        # 等待剩余进程完成
        running_processes = manager.get_running_processes()
        print(f"当前运行的进程: {running_processes}")
        
        for name in running_processes:
            print(f"等待进程 '{name}' 完成...")
            join_success = manager.join_process(name, timeout=10.0)
            print(f"✓ 进程 '{name}' join: {'成功' if join_success else '超时'}")
        
        print("=" * 60)
        print("进程生命周期管理测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 进程生命周期测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


def test_process_termination():
    """
    测试进程终止功能
    """
    print("=" * 60)
    print("进程终止功能测试开始")
    print("=" * 60)
    
    logger = Logger(name="termination_test")
    manager = ProcessManager(logger=logger)
    
    try:
        print("\n1. 测试正常终止")
        print("-" * 40)
        
        # 创建无限循环进程
        manager.create_process(
            name="infinite_loop",
            target=infinite_loop_task,
            args=(1,)
        )
        manager.start_process("infinite_loop")
        
        time.sleep(3)  # 让进程运行一段时间
        
        print("正在终止无限循环进程...")
        stop_success = manager.stop_process("infinite_loop", timeout=2.0)
        print(f"✓ 正常终止: {'成功' if stop_success else '失败'}")
        
        print("\n2. 测试强制终止")
        print("-" * 40)
        
        # 创建另一个无限循环进程
        manager.create_process(
            name="infinite_loop2",
            target=infinite_loop_task,
            args=(2,)
        )
        manager.start_process("infinite_loop2")
        
        time.sleep(2)
        
        print("正在强制终止无限循环进程...")
        force_stop_success = manager.stop_process("infinite_loop2", timeout=1.0, force=True)
        print(f"✓ 强制终止: {'成功' if force_stop_success else '失败'}")
        
        print("\n3. 测试错误进程处理")
        print("-" * 40)
        
        # 创建会产生错误的进程
        manager.create_process(
            name="error_process",
            target=error_task,
            args=(1,)
        )
        manager.start_process("error_process")
        
        # 等待错误进程完成
        time.sleep(4)
        
        error_info = manager.get_process_info("error_process")
        if error_info:
            status_info = error_info.get('status', '未知')
            print(f"错误进程状态: {status_info}")
            print(f"错误进程退出码: {error_info['exitcode']}")
            print(f"错误进程存活: {error_info['is_alive']}")
        
        print("=" * 60)
        print("进程终止功能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 进程终止测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


def test_process_monitoring():
    """
    测试进程监控功能
    """
    print("=" * 60)
    print("进程监控功能测试开始")
    print("=" * 60)
    
    logger = Logger(name="monitoring_test")
    manager = ProcessManager(logger=logger)
    
    try:
        print("\n1. 创建监控目标进程")
        print("-" * 40)
        
        # 创建不同类型的进程用于监控
        test_processes = [
            ('monitor_cpu', cpu_intensive_task, (1, 2000000)),
            ('monitor_memory', memory_intensive_task, (1, 80)),
            ('monitor_long', long_running_task, (1, 15))
        ]
        
        for name, target, args in test_processes:
            manager.create_process(name=name, target=target, args=args)
            manager.start_process(name)
            print(f"✓ 启动监控目标进程: {name}")
        
        print("\n2. 实时监控进程状态")
        print("-" * 40)
        
        # 监控进程状态
        monitoring_duration = 10  # 监控10秒
        start_time = time.time()
        
        while time.time() - start_time < monitoring_duration:
            print(f"\n--- 监控时间: {time.time() - start_time:.1f}s ---")
            
            for name, _, _ in test_processes:
                info = manager.get_process_info(name)
                if info and info['is_alive']:
                    try:
                        # 使用psutil获取详细信息
                        proc = psutil.Process(info['pid'])
                        
                        cpu_percent = proc.cpu_percent()
                        memory_info = proc.memory_info()
                        memory_percent = proc.memory_percent()
                        
                        print(f"进程 {name} (PID: {info['pid']}):")
                        print(f"  - CPU使用率: {cpu_percent:.1f}%")
                        print(f"  - 内存使用: {memory_info.rss / 1024 / 1024:.1f} MB ({memory_percent:.1f}%)")
                        print(f"  - 状态: {proc.status()}")
                        
                        # 获取线程信息
                        threads = proc.threads()
                        print(f"  - 线程数: {len(threads)}")
                        
                        # 获取子进程信息
                        children = proc.children()
                        print(f"  - 子进程数: {len(children)}")
                        
                    except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                        print(f"进程 {name}: 无法获取详细信息 - {e}")
                else:
                    print(f"进程 {name}: 已停止或不存在")
            
            time.sleep(2)
        
        print("\n3. 进程树分析")
        print("-" * 40)
        
        analyze_process_tree()
        
        print("\n4. 管理器信息")
        print("-" * 40)
        
        manager_info = manager.get_manager_info()
        print(f"管理器PID: {manager_info['manager_pid']}")
        print(f"父进程PID: {manager_info['parent_pid']}")
        print(f"管理的进程数: {manager_info['managed_processes_count']}")
        print(f"运行中的进程数: {manager_info['running_processes_count']}")
        
        # 获取进程树信息
        tree_info = manager.get_process_tree()
        print(f"\n进程树信息:")
        print(f"  - 管理器进程: {tree_info['manager']}")
        print(f"  - 子进程列表: {tree_info['children']}")
        
        print("=" * 60)
        print("进程监控功能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 进程监控测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


def test_batch_operations():
    """
    测试批量操作功能
    """
    print("=" * 60)
    print("批量操作功能测试开始")
    print("=" * 60)
    
    logger = Logger(name="batch_test")
    manager = ProcessManager(logger=logger)
    
    try:
        print("\n1. 批量创建进程")
        print("-" * 40)
        
        # 批量创建多个进程
        batch_processes = []
        for i in range(5):
            name = f"batch_process_{i}"
            success = manager.create_process(
                name=name,
                target=long_running_task,
                args=(i, 6)
            )
            batch_processes.append(name)
            print(f"✓ 创建进程 {name}: {'成功' if success else '失败'}")
        
        print("\n2. 批量启动进程")
        print("-" * 40)
        
        for name in batch_processes:
            success = manager.start_process(name)
            print(f"✓ 启动进程 {name}: {'成功' if success else '失败'}")
        
        print("\n3. 批量状态查询")
        print("-" * 40)
        
        time.sleep(2)
        
        running_processes = manager.get_running_processes()
        stopped_processes = manager.get_stopped_processes()
        
        print(f"运行中的进程 ({len(running_processes)}): {running_processes}")
        print(f"已停止的进程 ({len(stopped_processes)}): {stopped_processes}")
        
        # 详细状态
        all_processes = manager.list_processes()
        print("\n详细进程状态:")
        for proc_info in all_processes:
            print(f"  {proc_info['name']}: PID={proc_info['pid']}, 存活={proc_info['is_alive']}, 守护进程={proc_info['daemon']}")
        
        print("\n4. 批量停止进程")
        print("-" * 40)
        
        # 停止所有进程
        stop_results = manager.stop_all_processes(timeout=3.0)
        
        print("批量停止结果:")
        for name, success in stop_results.items():
            print(f"  {name}: {'成功' if success else '失败'}")
        
        # 验证停止结果
        time.sleep(1)
        final_running = manager.get_running_processes()
        print(f"\n停止后仍在运行的进程: {final_running}")
        
        print("=" * 60)
        print("批量操作功能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 批量操作测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


if __name__ == "__main__":
    # 运行所有测试
    test_process_lifecycle()
    test_process_termination()
    test_process_monitoring()
    test_batch_operations()
    
    print("\n" + "=" * 60)
    print("所有进程管理测试完成!")
    print("=" * 60)