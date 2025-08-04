#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高级功能测试

测试liberprocess库的高级功能，包括：
1. 守护进程创建和管理
2. 进程锁机制
3. 共享内存操作
4. 进程间信号处理
5. 进程组管理
6. 高级IPC机制
7. 进程安全和权限控制
"""

import os
import sys
import time
import signal
import threading
import multiprocessing
from multiprocessing import current_process, Lock, RLock, Semaphore, Event
from multiprocessing import shared_memory, Array, Value
from datetime import datetime
import json

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import (
    ProcessManager,
    ProcessCreator,
    QueueCommunication,
    PipeCommunication,
    ManagerCommunication,
    Logger
)


# ============================================================================
# 守护进程任务函数
# ============================================================================

def daemon_worker_task(worker_id, shared_counter, lock, stop_event):
    """
    守护进程工作任务
    """
    current_proc = current_process()
    print(f"[守护进程 {worker_id}] 启动，PID: {current_proc.pid}")
    
    work_count = 0
    
    try:
        while not stop_event.is_set():
            # 模拟工作
            time.sleep(1)
            
            # 使用锁更新共享计数器
            with lock:
                shared_counter.value += 1
                work_count += 1
            
            if work_count % 5 == 0:
                print(f"[守护进程 {worker_id}] 已完成 {work_count} 次工作，共享计数器: {shared_counter.value}")
            
            # 检查停止信号
            if stop_event.wait(0.1):
                break
    
    except KeyboardInterrupt:
        print(f"[守护进程 {worker_id}] 收到中断信号")
    
    finally:
        print(f"[守护进程 {worker_id}] 停止，总共完成 {work_count} 次工作")
    
    return f"守护进程 {worker_id} 完成"


def daemon_monitor_task(monitor_id, shared_data, stop_event):
    """
    守护进程监控任务
    """
    current_proc = current_process()
    print(f"[守护监控 {monitor_id}] 启动，PID: {current_proc.pid}")
    
    monitor_count = 0
    
    try:
        while not stop_event.is_set():
            # 监控系统状态
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=1)
            memory_percent = psutil.virtual_memory().percent
            
            # 更新共享数据
            shared_data['cpu'] = cpu_percent
            shared_data['memory'] = memory_percent
            shared_data['last_update'] = time.time()
            
            monitor_count += 1
            
            if monitor_count % 3 == 0:
                print(f"[守护监控 {monitor_id}] CPU: {cpu_percent:.1f}%, 内存: {memory_percent:.1f}%")
            
            if stop_event.wait(2):
                break
    
    except Exception as e:
        print(f"[守护监控 {monitor_id}] 错误: {e}")
    
    finally:
        print(f"[守护监控 {monitor_id}] 停止，监控次数: {monitor_count}")
    
    return f"守护监控 {monitor_id} 完成"


# ============================================================================
# 锁机制任务函数
# ============================================================================

def lock_worker_task(worker_id, shared_resource, lock, work_duration=10):
    """
    使用锁的工作任务
    """
    current_proc = current_process()
    print(f"[锁工作者 {worker_id}] 启动，PID: {current_proc.pid}")
    
    start_time = time.time()
    operations = 0
    
    while time.time() - start_time < work_duration:
        # 尝试获取锁
        print(f"[锁工作者 {worker_id}] 尝试获取锁...")
        
        with lock:
            print(f"[锁工作者 {worker_id}] 获得锁，开始工作")
            
            # 读取共享资源
            current_value = shared_resource.value
            
            # 模拟一些工作
            time.sleep(0.5)
            
            # 修改共享资源
            shared_resource.value = current_value + worker_id
            operations += 1
            
            print(f"[锁工作者 {worker_id}] 完成操作 {operations}，共享资源值: {shared_resource.value}")
        
        print(f"[锁工作者 {worker_id}] 释放锁")
        
        # 短暂休息
        time.sleep(0.2)
    
    print(f"[锁工作者 {worker_id}] 完成，总操作数: {operations}")
    return f"锁工作者 {worker_id} 完成 {operations} 次操作"


def rlock_recursive_task(worker_id, shared_data, rlock, recursion_depth=3):
    """
    递归锁测试任务
    """
    current_proc = current_process()
    print(f"[递归锁工作者 {worker_id}] 启动，PID: {current_proc.pid}")
    
    def recursive_work(depth):
        if depth <= 0:
            return
        
        with rlock:
            print(f"[递归锁工作者 {worker_id}] 递归深度 {depth}，获得锁")
            
            # 修改共享数据
            if 'counter' not in shared_data:
                shared_data['counter'] = 0
            shared_data['counter'] += 1
            
            # 递归调用
            time.sleep(0.1)
            recursive_work(depth - 1)
            
            print(f"[递归锁工作者 {worker_id}] 递归深度 {depth}，释放锁")
    
    try:
        recursive_work(recursion_depth)
        print(f"[递归锁工作者 {worker_id}] 完成递归工作")
    except Exception as e:
        print(f"[递归锁工作者 {worker_id}] 错误: {e}")
    
    return f"递归锁工作者 {worker_id} 完成"


def semaphore_worker_task(worker_id, semaphore, shared_pool, work_duration=8):
    """
    信号量控制的工作任务
    """
    current_proc = current_process()
    print(f"[信号量工作者 {worker_id}] 启动，PID: {current_proc.pid}")
    
    start_time = time.time()
    access_count = 0
    
    while time.time() - start_time < work_duration:
        print(f"[信号量工作者 {worker_id}] 等待资源...")
        
        # 获取信号量
        semaphore.acquire()
        
        try:
            print(f"[信号量工作者 {worker_id}] 获得资源访问权限")
            access_count += 1
            
            # 使用共享资源池
            shared_pool.append(f"worker_{worker_id}_access_{access_count}")
            
            # 模拟资源使用
            time.sleep(1)
            
            print(f"[信号量工作者 {worker_id}] 完成资源使用 {access_count}")
            
        finally:
            # 释放信号量
            semaphore.release()
            print(f"[信号量工作者 {worker_id}] 释放资源")
        
        # 休息一下
        time.sleep(0.5)
    
    print(f"[信号量工作者 {worker_id}] 完成，总访问次数: {access_count}")
    return f"信号量工作者 {worker_id} 访问 {access_count} 次"


# ============================================================================
# 共享内存任务函数
# ============================================================================

def shared_memory_writer_task(writer_id, shm_name, data_size, write_duration=10):
    """
    共享内存写入任务
    """
    current_proc = current_process()
    print(f"[共享内存写入者 {writer_id}] 启动，PID: {current_proc.pid}")
    
    try:
        # 连接到共享内存
        shm = shared_memory.SharedMemory(name=shm_name)
        print(f"[共享内存写入者 {writer_id}] 连接到共享内存: {shm_name}")
        
        start_time = time.time()
        write_count = 0
        
        while time.time() - start_time < write_duration:
            # 生成数据
            data = f"Writer_{writer_id}_Count_{write_count}_Time_{time.time():.2f}".encode('utf-8')
            
            # 确保数据不超过共享内存大小
            if len(data) < data_size:
                # 写入共享内存
                shm.buf[:len(data)] = data
                shm.buf[len(data):len(data)+1] = b'\0'  # 添加结束符
                
                write_count += 1
                print(f"[共享内存写入者 {writer_id}] 写入数据 {write_count}: {data.decode('utf-8')[:50]}...")
            
            time.sleep(1)
        
        print(f"[共享内存写入者 {writer_id}] 完成，总写入次数: {write_count}")
        
    except Exception as e:
        print(f"[共享内存写入者 {writer_id}] 错误: {e}")
    
    finally:
        if 'shm' in locals():
            shm.close()
    
    return f"共享内存写入者 {writer_id} 完成 {write_count} 次写入"


def shared_memory_reader_task(reader_id, shm_name, read_duration=10):
    """
    共享内存读取任务
    """
    current_proc = current_process()
    print(f"[共享内存读取者 {reader_id}] 启动，PID: {current_proc.pid}")
    
    try:
        # 连接到共享内存
        shm = shared_memory.SharedMemory(name=shm_name)
        print(f"[共享内存读取者 {reader_id}] 连接到共享内存: {shm_name}")
        
        start_time = time.time()
        read_count = 0
        
        while time.time() - start_time < read_duration:
            try:
                # 读取共享内存
                data_bytes = bytes(shm.buf)
                
                # 找到字符串结束位置
                end_pos = data_bytes.find(b'\0')
                if end_pos > 0:
                    data_str = data_bytes[:end_pos].decode('utf-8')
                    read_count += 1
                    print(f"[共享内存读取者 {reader_id}] 读取数据 {read_count}: {data_str[:50]}...")
                else:
                    print(f"[共享内存读取者 {reader_id}] 未找到有效数据")
                
            except UnicodeDecodeError:
                print(f"[共享内存读取者 {reader_id}] 数据解码失败")
            
            time.sleep(1.5)
        
        print(f"[共享内存读取者 {reader_id}] 完成，总读取次数: {read_count}")
        
    except Exception as e:
        print(f"[共享内存读取者 {reader_id}] 错误: {e}")
    
    finally:
        if 'shm' in locals():
            shm.close()
    
    return f"共享内存读取者 {reader_id} 完成 {read_count} 次读取"


def shared_array_worker_task(worker_id, shared_array, array_lock, work_duration=8):
    """
    共享数组工作任务
    """
    current_proc = current_process()
    print(f"[共享数组工作者 {worker_id}] 启动，PID: {current_proc.pid}")
    
    start_time = time.time()
    operations = 0
    
    while time.time() - start_time < work_duration:
        with array_lock:
            # 读取当前数组状态
            current_sum = sum(shared_array[:])
            
            # 修改数组
            index = operations % len(shared_array)
            old_value = shared_array[index]
            shared_array[index] = worker_id * 10 + operations
            
            operations += 1
            
            print(f"[共享数组工作者 {worker_id}] 操作 {operations}: 索引 {index}, {old_value} -> {shared_array[index]}, 数组和: {current_sum}")
        
        time.sleep(0.5)
    
    print(f"[共享数组工作者 {worker_id}] 完成，总操作数: {operations}")
    return f"共享数组工作者 {worker_id} 完成 {operations} 次操作"


# ============================================================================
# 信号处理任务函数
# ============================================================================

def signal_handler_task(task_id, duration=15):
    """
    信号处理测试任务
    """
    current_proc = current_process()
    print(f"[信号处理任务 {task_id}] 启动，PID: {current_proc.pid}")
    
    # 信号处理状态
    signal_received = {'count': 0, 'last_signal': None}
    
    def signal_handler(signum, frame):
        signal_received['count'] += 1
        signal_received['last_signal'] = signum
        print(f"[信号处理任务 {task_id}] 收到信号 {signum}，总计 {signal_received['count']} 次")
    
    # 注册信号处理器
    if hasattr(signal, 'SIGUSR1'):
        signal.signal(signal.SIGUSR1, signal_handler)
        print(f"[信号处理任务 {task_id}] 注册 SIGUSR1 信号处理器")
    
    if hasattr(signal, 'SIGUSR2'):
        signal.signal(signal.SIGUSR2, signal_handler)
        print(f"[信号处理任务 {task_id}] 注册 SIGUSR2 信号处理器")
    
    start_time = time.time()
    work_count = 0
    
    try:
        while time.time() - start_time < duration:
            # 模拟工作
            work_count += 1
            print(f"[信号处理任务 {task_id}] 工作循环 {work_count}，等待信号...")
            
            time.sleep(2)
            
            # 检查是否收到信号
            if signal_received['count'] > 0:
                print(f"[信号处理任务 {task_id}] 已收到 {signal_received['count']} 个信号")
    
    except KeyboardInterrupt:
        print(f"[信号处理任务 {task_id}] 收到键盘中断")
    
    finally:
        print(f"[信号处理任务 {task_id}] 完成，工作循环: {work_count}，信号次数: {signal_received['count']}")
    
    return f"信号处理任务 {task_id} 完成"


# ============================================================================
# 测试函数
# ============================================================================

def test_daemon_processes():
    """
    测试守护进程功能
    """
    print("=" * 60)
    print("守护进程功能测试开始")
    print("=" * 60)
    
    logger = Logger(name="daemon_test")
    manager = ProcessManager(logger=logger)
    
    try:
        print("\n1. 创建共享资源")
        print("-" * 40)
        
        # 创建共享资源
        shared_counter = Value('i', 0)
        shared_lock = Lock()
        stop_event = Event()
        
        # 使用Manager创建共享字典
        with multiprocessing.Manager() as mgr:
            shared_data = mgr.dict()
            shared_data['cpu'] = 0.0
            shared_data['memory'] = 0.0
            shared_data['last_update'] = 0.0
            
            print("✓ 共享资源创建完成")
            
            print("\n2. 创建守护进程")
            print("-" * 40)
            
            # 创建守护工作进程
            daemon_workers = []
            for i in range(3):
                name = f"daemon_worker_{i}"
                success = manager.create_process(
                    name=name,
                    target=daemon_worker_task,
                    args=(i, shared_counter, shared_lock, stop_event),
                    daemon=True
                )
                if success:
                    manager.start_process(name)
                    daemon_workers.append(name)
                    print(f"✓ 启动守护工作进程: {name}")
            
            # 创建守护监控进程
            monitor_name = "daemon_monitor"
            success = manager.create_process(
                name=monitor_name,
                target=daemon_monitor_task,
                args=(1, shared_data, stop_event),
                daemon=True
            )
            if success:
                manager.start_process(monitor_name)
                print(f"✓ 启动守护监控进程: {monitor_name}")
            
            print("\n3. 监控守护进程运行")
            print("-" * 40)
            
            # 让守护进程运行一段时间
            monitoring_duration = 10
            start_time = time.time()
            
            while time.time() - start_time < monitoring_duration:
                elapsed = time.time() - start_time
                
                print(f"\n--- 守护进程监控 {elapsed:.1f}s ---")
                print(f"共享计数器值: {shared_counter.value}")
                print(f"监控数据: CPU {shared_data.get('cpu', 0):.1f}%, 内存 {shared_data.get('memory', 0):.1f}%")
                
                # 检查守护进程状态
                for name in daemon_workers + [monitor_name]:
                    info = manager.get_process_info(name)
                    if info:
                        status = "运行中" if info['is_alive'] else "已停止"
                        print(f"  {name}: {status} (PID: {info.get('pid', 'N/A')})")
                
                time.sleep(2)
            
            print("\n4. 停止守护进程")
            print("-" * 40)
            
            # 发送停止信号
            stop_event.set()
            print("✓ 发送停止信号")
            
            # 等待进程结束
            time.sleep(3)
            
            # 检查最终状态
            print(f"最终共享计数器值: {shared_counter.value}")
            print(f"最终监控数据: {dict(shared_data)}")
        
        print("\n=" * 60)
        print("守护进程功能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 守护进程测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


def test_lock_mechanisms():
    """
    测试锁机制
    """
    print("\n=" * 60)
    print("锁机制测试开始")
    print("=" * 60)
    
    logger = Logger(name="lock_test")
    manager = ProcessManager(logger=logger)
    
    try:
        print("\n1. 测试普通锁 (Lock)")
        print("-" * 40)
        
        # 创建共享资源和锁
        shared_resource = Value('i', 0)
        normal_lock = Lock()
        
        # 创建多个工作进程使用同一个锁
        lock_workers = []
        for i in range(3):
            name = f"lock_worker_{i}"
            success = manager.create_process(
                name=name,
                target=lock_worker_task,
                args=(i+1, shared_resource, normal_lock, 8)
            )
            if success:
                manager.start_process(name)
                lock_workers.append(name)
                print(f"✓ 启动锁工作者: {name}")
        
        # 等待锁测试完成
        time.sleep(10)
        
        print(f"普通锁测试结果 - 共享资源最终值: {shared_resource.value}")
        
        print("\n2. 测试递归锁 (RLock)")
        print("-" * 40)
        
        # 创建递归锁和共享数据
        recursive_lock = RLock()
        
        with multiprocessing.Manager() as mgr:
            shared_dict = mgr.dict()
            
            # 创建递归锁工作进程
            rlock_workers = []
            for i in range(2):
                name = f"rlock_worker_{i}"
                success = manager.create_process(
                    name=name,
                    target=rlock_recursive_task,
                    args=(i+1, shared_dict, recursive_lock, 4)
                )
                if success:
                    manager.start_process(name)
                    rlock_workers.append(name)
                    print(f"✓ 启动递归锁工作者: {name}")
            
            # 等待递归锁测试完成
            time.sleep(8)
            
            print(f"递归锁测试结果 - 共享字典: {dict(shared_dict)}")
        
        print("\n3. 测试信号量 (Semaphore)")
        print("-" * 40)
        
        # 创建信号量（限制同时访问资源的进程数）
        semaphore = Semaphore(2)  # 最多2个进程同时访问
        
        with multiprocessing.Manager() as mgr:
            shared_pool = mgr.list()
            
            # 创建信号量工作进程
            sem_workers = []
            for i in range(4):
                name = f"sem_worker_{i}"
                success = manager.create_process(
                    name=name,
                    target=semaphore_worker_task,
                    args=(i+1, semaphore, shared_pool, 6)
                )
                if success:
                    manager.start_process(name)
                    sem_workers.append(name)
                    print(f"✓ 启动信号量工作者: {name}")
            
            # 等待信号量测试完成
            time.sleep(8)
            
            print(f"信号量测试结果 - 共享池大小: {len(shared_pool)}")
            print(f"共享池内容: {list(shared_pool)[:10]}...")  # 只显示前10个
        
        print("\n=" * 60)
        print("锁机制测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 锁机制测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


def test_shared_memory():
    """
    测试共享内存功能
    """
    print("\n=" * 60)
    print("共享内存测试开始")
    print("=" * 60)
    
    logger = Logger(name="shared_memory_test")
    manager = ProcessManager(logger=logger)
    
    try:
        print("\n1. 测试共享内存块")
        print("-" * 40)
        
        # 创建共享内存
        data_size = 1024  # 1KB
        shm = shared_memory.SharedMemory(create=True, size=data_size)
        shm_name = shm.name
        
        print(f"✓ 创建共享内存: {shm_name}, 大小: {data_size} 字节")
        
        try:
            # 创建写入进程
            writer_name = "shm_writer"
            success = manager.create_process(
                name=writer_name,
                target=shared_memory_writer_task,
                args=(1, shm_name, data_size, 8)
            )
            if success:
                manager.start_process(writer_name)
                print(f"✓ 启动共享内存写入者: {writer_name}")
            
            # 创建读取进程
            reader_processes = []
            for i in range(2):
                reader_name = f"shm_reader_{i}"
                success = manager.create_process(
                    name=reader_name,
                    target=shared_memory_reader_task,
                    args=(i+1, shm_name, 8)
                )
                if success:
                    manager.start_process(reader_name)
                    reader_processes.append(reader_name)
                    print(f"✓ 启动共享内存读取者: {reader_name}")
            
            # 等待共享内存测试完成
            time.sleep(10)
            
        finally:
            # 清理共享内存
            shm.close()
            shm.unlink()
            print("✓ 清理共享内存")
        
        print("\n2. 测试共享数组")
        print("-" * 40)
        
        # 创建共享数组
        shared_array = Array('i', [0] * 10)  # 10个整数的数组
        array_lock = Lock()
        
        print(f"✓ 创建共享数组，长度: {len(shared_array)}")
        
        # 创建数组工作进程
        array_workers = []
        for i in range(3):
            name = f"array_worker_{i}"
            success = manager.create_process(
                name=name,
                target=shared_array_worker_task,
                args=(i+1, shared_array, array_lock, 6)
            )
            if success:
                manager.start_process(name)
                array_workers.append(name)
                print(f"✓ 启动共享数组工作者: {name}")
        
        # 等待数组测试完成
        time.sleep(8)
        
        print(f"共享数组最终状态: {shared_array[:]}")
        print(f"数组元素和: {sum(shared_array[:])}")
        
        print("\n=" * 60)
        print("共享内存测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 共享内存测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


def test_signal_handling():
    """
    测试信号处理功能
    """
    print("\n=" * 60)
    print("信号处理测试开始")
    print("=" * 60)
    
    logger = Logger(name="signal_test")
    manager = ProcessManager(logger=logger)
    
    try:
        print("\n1. 创建信号处理进程")
        print("-" * 40)
        
        # 创建信号处理进程
        signal_processes = []
        for i in range(2):
            name = f"signal_handler_{i}"
            success = manager.create_process(
                name=name,
                target=signal_handler_task,
                args=(i+1, 12)
            )
            if success:
                manager.start_process(name)
                signal_processes.append(name)
                print(f"✓ 启动信号处理进程: {name}")
        
        # 等待进程启动
        time.sleep(2)
        
        print("\n2. 发送信号到进程")
        print("-" * 40)
        
        # 发送信号到进程
        for i, name in enumerate(signal_processes):
            info = manager.get_process_info(name)
            if info and info['is_alive']:
                pid = info['pid']
                
                try:
                    # 在Windows上，信号支持有限
                    if hasattr(signal, 'SIGUSR1') and hasattr(os, 'kill'):
                        os.kill(pid, signal.SIGUSR1)
                        print(f"✓ 发送 SIGUSR1 信号到进程 {name} (PID: {pid})")
                    else:
                        print(f"⚠ 当前系统不支持 SIGUSR1 信号")
                        
                except OSError as e:
                    print(f"❌ 发送信号失败: {e}")
        
        print("\n3. 监控信号处理")
        print("-" * 40)
        
        # 监控信号处理过程
        monitoring_time = 8
        start_time = time.time()
        
        while time.time() - start_time < monitoring_time:
            elapsed = time.time() - start_time
            print(f"\n--- 信号监控 {elapsed:.1f}s ---")
            
            for name in signal_processes:
                info = manager.get_process_info(name)
                if info:
                    status = "运行中" if info['is_alive'] else "已停止"
                    print(f"  {name}: {status} (PID: {info.get('pid', 'N/A')})")
            
            time.sleep(2)
        
        print("\n=" * 60)
        print("信号处理测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 信号处理测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


def test_advanced_ipc():
    """
    测试高级IPC机制
    """
    print("\n=" * 60)
    print("高级IPC机制测试开始")
    print("=" * 60)
    
    logger = Logger(name="advanced_ipc_test")
    
    try:
        print("\n1. 测试Manager通信")
        print("-" * 40)
        
        # 使用ManagerCommunication
        manager_comm = ManagerCommunication(logger=logger)
        manager_comm.start()
        
        # 创建共享对象
        shared_dict = manager_comm.create_dict()
        shared_list = manager_comm.create_list()
        
        print("✓ Manager通信已启动")
        print("✓ 创建共享字典和列表")
        
        # 测试共享对象操作
        shared_dict['test_key'] = 'test_value'
        shared_dict['timestamp'] = time.time()
        shared_list.extend([1, 2, 3, 'hello', 'world'])
        
        print(f"共享字典: {dict(shared_dict)}")
        print(f"共享列表: {list(shared_list)}")
        
        manager_comm.stop()
        
        print("\n2. 测试队列通信性能")
        print("-" * 40)
        
        # 测试队列通信性能
        queue_comm = QueueCommunication(logger=logger)
        queue_comm.start()
        
        # 性能测试
        message_count = 1000
        start_time = time.time()
        
        # 发送消息
        for i in range(message_count):
            message = {
                'id': i,
                'data': f'performance_test_message_{i}',
                'timestamp': time.time()
            }
            queue_comm.send_message(message)
        
        send_time = time.time() - start_time
        
        # 接收消息
        start_time = time.time()
        received_count = 0
        
        while received_count < message_count:
            message = queue_comm.receive_message(timeout=1)
            if message:
                received_count += 1
            else:
                break
        
        receive_time = time.time() - start_time
        
        print(f"队列性能测试结果:")
        print(f"  - 发送 {message_count} 消息耗时: {send_time:.3f}s")
        print(f"  - 接收 {received_count} 消息耗时: {receive_time:.3f}s")
        print(f"  - 发送速率: {message_count/send_time:.1f} 消息/秒")
        print(f"  - 接收速率: {received_count/receive_time:.1f} 消息/秒")
        
        queue_comm.stop()
        
        print("\n3. 测试管道通信")
        print("-" * 40)
        
        # 测试管道通信
        pipe_comm = PipeCommunication(logger=logger)
        pipe_comm.start()
        
        # 测试双向通信
        test_messages = [
            {'type': 'command', 'action': 'start', 'params': {'mode': 'test'}},
            {'type': 'data', 'payload': list(range(100))},
            {'type': 'status', 'code': 200, 'message': 'success'}
        ]
        
        for msg in test_messages:
            pipe_comm.send_message(msg)
            print(f"发送管道消息: {msg['type']}")
            
            # 尝试接收回应
            response = pipe_comm.receive_message(timeout=1)
            if response:
                print(f"收到管道回应: {response}")
        
        pipe_comm.stop()
        
        print("\n=" * 60)
        print("高级IPC机制测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 高级IPC测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # 运行所有高级功能测试
    test_daemon_processes()
    test_lock_mechanisms()
    test_shared_memory()
    test_signal_handling()
    test_advanced_ipc()
    
    print("\n" + "=" * 60)
    print("所有高级功能测试完成!")
    print("=" * 60)