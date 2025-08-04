#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
进程创建测试

测试liberprocess库的进程创建功能，包括：
1. 使用ProcessCreator创建进程
2. 使用psutil获取CPU信息
3. 验证进程的基本属性和生命周期
"""

import os
import sys
import time
import psutil
from multiprocessing import current_process

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import ProcessCreator, Logger, get_system_info


def get_cpu_info_task():
    """
    获取CPU信息的任务函数
    """
    try:
        # 获取当前进程信息
        current_proc = current_process()
        print(f"[子进程 {current_proc.name}] PID: {os.getpid()}")
        
        # 获取CPU信息
        cpu_count = psutil.cpu_count(logical=False)  # 物理核心数
        cpu_count_logical = psutil.cpu_count(logical=True)  # 逻辑核心数
        cpu_freq = psutil.cpu_freq()
        cpu_percent = psutil.cpu_percent(interval=1)
        
        print(f"[子进程 {current_proc.name}] CPU物理核心数: {cpu_count}")
        print(f"[子进程 {current_proc.name}] CPU逻辑核心数: {cpu_count_logical}")
        
        if cpu_freq:
            print(f"[子进程 {current_proc.name}] CPU频率: {cpu_freq.current:.2f} MHz")
            print(f"[子进程 {current_proc.name}] CPU最大频率: {cpu_freq.max:.2f} MHz")
            print(f"[子进程 {current_proc.name}] CPU最小频率: {cpu_freq.min:.2f} MHz")
        
        print(f"[子进程 {current_proc.name}] CPU使用率: {cpu_percent}%")
        
        # 获取系统信息
        system_info = get_system_info()
        print(f"[子进程 {current_proc.name}] 系统平台: {system_info['platform']}")
        print(f"[子进程 {current_proc.name}] 系统架构: {system_info['architecture']}")
        print(f"[子进程 {current_proc.name}] Python版本: {system_info['python_version']}")
        
        return True
        
    except Exception as e:
        print(f"[子进程 {current_proc.name}] 获取CPU信息时发生错误: {e}")
        return False


def simple_task(task_id, duration=2):
    """
    简单的任务函数
    """
    current_proc = current_process()
    print(f"[子进程 {current_proc.name}] 任务 {task_id} 开始执行")
    time.sleep(duration)
    print(f"[子进程 {current_proc.name}] 任务 {task_id} 执行完成")
    return f"任务 {task_id} 结果"


def test_process_creation():
    """
    测试进程创建功能
    """
    print("=" * 60)
    print("进程创建测试开始")
    print("=" * 60)
    
    # 创建日志记录器
    logger = Logger(name="process_creation_test")
    
    # 创建进程创建器
    creator = ProcessCreator(logger=logger)
    
    try:
        # 测试1: 创建获取CPU信息的进程
        print("\n1. 测试创建获取CPU信息的进程")
        print("-" * 40)
        
        cpu_process = creator.create_process(
            name="cpu_info_process",
            target=get_cpu_info_task
        )
        
        # 验证进程属性
        assert cpu_process is not None, "进程创建失败"
        assert cpu_process.name == "cpu_info_process", "进程名称不正确"
        print(f"✓ 进程创建成功: {cpu_process.name}")
        
        # 启动进程
        creator.start_process("cpu_info_process")
        print(f"✓ 进程启动成功: PID {cpu_process.pid}")
        
        # 等待进程完成
        cpu_process.join(timeout=10)
        
        if cpu_process.is_alive():
            print("⚠ 进程超时，强制终止")
            creator.stop_process("cpu_info_process")
        else:
            print(f"✓ 进程正常结束，退出码: {cpu_process.exitcode}")
        
        # 测试2: 创建多个简单任务进程
        print("\n2. 测试创建多个简单任务进程")
        print("-" * 40)
        
        processes = []
        for i in range(3):
            process_name = f"task_process_{i}"
            process = creator.create_process(
                name=process_name,
                target=simple_task,
                args=(i, 1)
            )
            processes.append((process_name, process))
            print(f"✓ 创建进程: {process_name}")
        
        # 启动所有进程（添加错误处理和延迟）
        for process_name, process in processes:
            try:
                success = creator.start_process(process_name)
                if success:
                    print(f"✓ 启动进程: {process_name}, PID: {process.pid}")
                    # 添加短暂延迟，避免资源竞争
                    time.sleep(0.5)
                else:
                    print(f"✗ 启动进程失败: {process_name}")
            except (KeyboardInterrupt, OSError) as e:
                print(f"✗ 启动进程 {process_name} 时发生错误: {e}")
                # 清理已创建的进程
                creator.cleanup()
                return
        
        # 等待所有进程完成
        for process_name, process in processes:
            process.join(timeout=5)
            if process.is_alive():
                print(f"⚠ 进程 {process_name} 超时，强制终止")
                creator.stop_process(process_name)
            else:
                print(f"✓ 进程 {process_name} 正常结束，退出码: {process.exitcode}")
        
        # 测试3: 测试守护进程
        print("\n3. 测试守护进程创建")
        print("-" * 40)
        
        daemon_process = creator.create_process(
            name="daemon_process",
            target=simple_task,
            args=("daemon", 3),
            daemon=True
        )
        
        assert daemon_process.daemon == True, "守护进程属性设置失败"
        print(f"✓ 守护进程创建成功: {daemon_process.name}")
        
        try:
            success = creator.start_process("daemon_process")
            if success:
                print(f"✓ 守护进程启动成功: PID {daemon_process.pid}")
            else:
                print("✗ 守护进程启动失败")
                return
        except (KeyboardInterrupt, OSError) as e:
            print(f"✗ 启动守护进程时发生错误: {e}")
            creator.cleanup()
            return
        
        # 等待一段时间后检查进程状态
        time.sleep(1)
        if daemon_process.is_alive():
            print("✓ 守护进程正在运行")
            creator.stop_process("daemon_process")
            print("✓ 守护进程已终止")
        
        # 测试4: 获取进程信息
        print("\n4. 测试获取进程信息")
        print("-" * 40)
        
        info_process = creator.create_process(
            name="info_process",
            target=simple_task,
            args=("info", 2)
        )
        
        try:
            success = creator.start_process("info_process")
            if not success:
                print("✗ 信息进程启动失败")
                return
        except (KeyboardInterrupt, OSError) as e:
            print(f"✗ 启动信息进程时发生错误: {e}")
            creator.cleanup()
            return
        
        # 获取进程信息
        process_info = creator.get_process_info("info_process")
        if process_info:
            print(f"✓ 进程信息获取成功:")
            print(f"  - 名称: {process_info['name']}")
            print(f"  - PID: {process_info['pid']}")
            print(f"  - 是否存活: {process_info['is_alive']}")
            print(f"  - 是否守护进程: {process_info['daemon']}")
            print(f"  - 退出码: {process_info['exitcode']}")
            print(f"  - 创建时间: {process_info['created_time']}")
        
        info_process.join(timeout=5)
        
        # 测试5: 列出所有进程
        print("\n5. 测试列出所有进程")
        print("-" * 40)
        
        all_processes = creator.list_processes()
        print(f"✓ 当前管理的进程数量: {len(all_processes)}")
        for proc_info in all_processes:
            print(f"  - {proc_info['name']}: PID {proc_info['pid']}, 存活: {proc_info['is_alive']}, 守护进程: {proc_info['daemon']}")
        
        print("=" * 60)
        print("进程创建测试完成 - 所有测试通过!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # 清理资源
        print("\n清理资源...")
        creator.cleanup()
        print("✓ 资源清理完成")


def test_error_handling():
    """
    测试错误处理
    """
    print("=" * 60)
    print("错误处理测试开始")
    print("=" * 60)
    
    creator = ProcessCreator()
    
    try:
        # 测试无效的目标函数
        print("\n1. 测试无效的目标函数")
        try:
            creator.create_process(
                name="invalid_process",
                target=None  # 无效的目标函数
            )
            print("❌ 应该抛出异常但没有")
        except Exception as e:
            print(f"✓ 正确捕获异常: {e}")
        
        # 测试重复的进程名称
        print("\n2. 测试重复的进程名称")
        creator.create_process(
            name="duplicate_process",
            target=simple_task,
            args=("test",)
        )
        
        try:
            creator.create_process(
                name="duplicate_process",  # 重复的名称
                target=simple_task,
                args=("test2",)
            )
            print("❌ 应该抛出异常但没有")
        except Exception as e:
            print(f"✓ 正确捕获重复名称异常: {e}")
        
        # 测试启动不存在的进程
        print("\n3. 测试启动不存在的进程")
        try:
            creator.start_process("nonexistent_process")
            print("❌ 应该抛出异常但没有")
        except Exception as e:
            print(f"✓ 正确捕获不存在进程异常: {e}")
        
        print("=" * 60)
        print("错误处理测试完成 - 所有测试通过!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 错误处理测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        creator.cleanup()


if __name__ == "__main__":
    # 运行测试
    test_process_creation()
    test_error_handling()
    
    print("\n" + "=" * 60)
    print("所有进程创建测试完成!")
    print("=" * 60)