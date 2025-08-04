#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
进程监控测试

测试liberprocess库的进程监控功能，包括：
1. 实时进程状态监控
2. CPU、内存、IO等性能指标收集
3. 进程资源使用情况分析
4. 监控数据记录和日志
5. 进程异常检测和告警
6. 系统资源监控
"""

import os
import sys
import time
import psutil
import threading
import json
from datetime import datetime
from multiprocessing import current_process

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import (
    ProcessManager,
    ProcessMonitor,
    PerformanceCollector,
    ResourceManager,
    Logger
)


# ============================================================================
# 监控目标任务函数
# ============================================================================

def cpu_stress_task(task_id, duration=30, intensity=0.8):
    """
    CPU压力测试任务
    """
    current_proc = current_process()
    print(f"[CPU压力任务 {task_id}] 开始执行，进程PID: {current_proc.pid}")
    
    start_time = time.time()
    work_time = intensity  # 工作时间比例
    rest_time = 1 - intensity  # 休息时间比例
    
    while time.time() - start_time < duration:
        # 工作阶段 - CPU密集计算
        work_start = time.time()
        while time.time() - work_start < work_time:
            # 执行一些CPU密集型计算
            result = sum(i * i for i in range(1000))
        
        # 休息阶段
        time.sleep(rest_time)
        
        elapsed = time.time() - start_time
        print(f"[CPU压力任务 {task_id}] 运行进度: {elapsed/duration*100:.1f}%")
    
    print(f"[CPU压力任务 {task_id}] 执行完成")
    return f"CPU压力任务 {task_id} 完成"


def memory_stress_task(task_id, max_memory_mb=200, duration=30):
    """
    内存压力测试任务
    """
    current_proc = current_process()
    print(f"[内存压力任务 {task_id}] 开始执行，进程PID: {current_proc.pid}")
    
    data_chunks = []
    chunk_size = 1024 * 1024  # 1MB
    allocated_mb = 0
    
    start_time = time.time()
    
    try:
        while time.time() - start_time < duration:
            # 逐步分配内存
            if allocated_mb < max_memory_mb:
                chunk = bytearray(chunk_size)
                # 写入一些数据以确保内存真正被使用
                for i in range(0, len(chunk), 4096):
                    chunk[i] = i % 256
                
                data_chunks.append(chunk)
                allocated_mb += 1
                print(f"[内存压力任务 {task_id}] 已分配内存: {allocated_mb} MB")
            
            # 随机访问已分配的内存
            if data_chunks:
                import random
                chunk_idx = random.randint(0, len(data_chunks) - 1)
                pos = random.randint(0, len(data_chunks[chunk_idx]) - 1)
                data_chunks[chunk_idx][pos] = random.randint(0, 255)
            
            time.sleep(1)
        
        print(f"[内存压力任务 {task_id}] 保持内存占用5秒...")
        time.sleep(5)
        
    finally:
        print(f"[内存压力任务 {task_id}] 释放内存")
        del data_chunks
    
    print(f"[内存压力任务 {task_id}] 执行完成")
    return f"内存压力任务 {task_id} 完成"


def io_stress_task(task_id, duration=30, file_size_mb=10):
    """
    IO压力测试任务
    """
    current_proc = current_process()
    print(f"[IO压力任务 {task_id}] 开始执行，进程PID: {current_proc.pid}")
    
    # 创建临时文件目录
    temp_dir = f"temp_io_test_{task_id}"
    os.makedirs(temp_dir, exist_ok=True)
    
    start_time = time.time()
    file_counter = 0
    
    try:
        while time.time() - start_time < duration:
            file_path = os.path.join(temp_dir, f"test_file_{file_counter}.dat")
            
            # 写入文件
            with open(file_path, 'wb') as f:
                data = os.urandom(file_size_mb * 1024 * 1024)
                f.write(data)
                f.flush()
                os.fsync(f.fileno())  # 强制写入磁盘
            
            # 读取文件
            with open(file_path, 'rb') as f:
                read_data = f.read()
            
            # 删除文件
            os.remove(file_path)
            
            file_counter += 1
            elapsed = time.time() - start_time
            print(f"[IO压力任务 {task_id}] 已处理 {file_counter} 个文件，进度: {elapsed/duration*100:.1f}%")
            
            time.sleep(0.5)
    
    finally:
        # 清理临时目录
        try:
            os.rmdir(temp_dir)
        except:
            pass
    
    print(f"[IO压力任务 {task_id}] 执行完成")
    return f"IO压力任务 {task_id} 完成"


def network_simulation_task(task_id, duration=30):
    """
    网络模拟任务
    """
    current_proc = current_process()
    print(f"[网络模拟任务 {task_id}] 开始执行，进程PID: {current_proc.pid}")
    
    import socket
    import threading
    
    start_time = time.time()
    
    def server_thread():
        """简单的服务器线程"""
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind(('localhost', 0))  # 使用随机端口
        port = server_socket.getsockname()[1]
        server_socket.listen(5)
        
        print(f"[网络模拟任务 {task_id}] 服务器监听端口: {port}")
        
        try:
            while time.time() - start_time < duration - 5:
                server_socket.settimeout(1.0)
                try:
                    client_socket, addr = server_socket.accept()
                    data = client_socket.recv(1024)
                    client_socket.send(b"Echo: " + data)
                    client_socket.close()
                except socket.timeout:
                    continue
        finally:
            server_socket.close()
    
    def client_thread():
        """客户端线程"""
        time.sleep(1)  # 等待服务器启动
        
        while time.time() - start_time < duration - 5:
            try:
                client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                client_socket.connect(('localhost', port))
                client_socket.send(f"Message from task {task_id}".encode())
                response = client_socket.recv(1024)
                client_socket.close()
                time.sleep(0.5)
            except:
                time.sleep(1)
    
    # 启动服务器线程
    server_t = threading.Thread(target=server_thread)
    server_t.daemon = True
    server_t.start()
    
    time.sleep(1)
    port = 0  # 需要从服务器线程获取实际端口
    
    # 启动客户端线程
    client_t = threading.Thread(target=client_thread)
    client_t.daemon = True
    client_t.start()
    
    # 等待完成
    while time.time() - start_time < duration:
        elapsed = time.time() - start_time
        print(f"[网络模拟任务 {task_id}] 运行进度: {elapsed/duration*100:.1f}%")
        time.sleep(2)
    
    print(f"[网络模拟任务 {task_id}] 执行完成")
    return f"网络模拟任务 {task_id} 完成"


# ============================================================================
# 监控数据记录类
# ============================================================================

class MonitoringDataRecorder:
    """
    监控数据记录器
    """
    
    def __init__(self, log_file="monitoring_data.json"):
        self.log_file = log_file
        self.data_points = []
        self.lock = threading.Lock()
    
    def record_data_point(self, timestamp, process_name, pid, data):
        """
        记录一个数据点
        """
        with self.lock:
            data_point = {
                'timestamp': timestamp,
                'process_name': process_name,
                'pid': pid,
                'data': data
            }
            self.data_points.append(data_point)
    
    def save_to_file(self):
        """
        保存数据到文件
        """
        with self.lock:
            try:
                with open(self.log_file, 'w', encoding='utf-8') as f:
                    json.dump(self.data_points, f, indent=2, ensure_ascii=False, default=str)
                print(f"✓ 监控数据已保存到: {self.log_file}")
            except Exception as e:
                print(f"❌ 保存监控数据失败: {e}")
    
    def get_statistics(self):
        """
        获取统计信息
        """
        with self.lock:
            if not self.data_points:
                return {}
            
            stats = {
                'total_data_points': len(self.data_points),
                'processes': set(),
                'time_range': {
                    'start': min(dp['timestamp'] for dp in self.data_points),
                    'end': max(dp['timestamp'] for dp in self.data_points)
                }
            }
            
            for dp in self.data_points:
                stats['processes'].add(dp['process_name'])
            
            stats['processes'] = list(stats['processes'])
            return stats


# ============================================================================
# 测试函数
# ============================================================================

def test_basic_monitoring():
    """
    测试基本监控功能
    """
    print("=" * 60)
    print("基本监控功能测试开始")
    print("=" * 60)
    
    logger = Logger(name="basic_monitoring_test")
    manager = ProcessManager(logger=logger)
    recorder = MonitoringDataRecorder("basic_monitoring.json")
    
    try:
        print("\n1. 创建监控目标进程")
        print("-" * 40)
        
        # 创建不同类型的测试进程
        test_processes = [
            ('cpu_stress', cpu_stress_task, (1, 20, 0.7)),
            ('memory_stress', memory_stress_task, (1, 150, 25)),
            ('io_stress', io_stress_task, (1, 20, 5))
        ]
        
        for name, target, args in test_processes:
            success = manager.create_process(name=name, target=target, args=args)
            if success:
                manager.start_process(name)
                print(f"✓ 启动监控目标: {name}")
            else:
                print(f"❌ 创建进程失败: {name}")
        
        print("\n2. 开始监控进程")
        print("-" * 40)
        
        monitoring_duration = 15  # 监控15秒
        start_time = time.time()
        
        while time.time() - start_time < monitoring_duration:
            current_time = datetime.now().isoformat()
            elapsed = time.time() - start_time
            
            print(f"\n--- 监控时间: {elapsed:.1f}s ---")
            
            for name, _, _ in test_processes:
                info = manager.get_process_info(name)
                if info and info['is_alive']:
                    try:
                        proc = psutil.Process(info['pid'])
                        
                        # 收集详细监控数据
                        monitoring_data = {
                            'cpu_percent': proc.cpu_percent(interval=0.1),
                            'memory_info': {
                                'rss': proc.memory_info().rss,
                                'vms': proc.memory_info().vms,
                                'percent': proc.memory_percent()
                            },
                            'io_counters': proc.io_counters()._asdict() if hasattr(proc, 'io_counters') else {},
                            'num_threads': proc.num_threads(),
                            'status': proc.status(),
                            'create_time': proc.create_time(),
                            'num_fds': proc.num_fds() if hasattr(proc, 'num_fds') else 0,
                            'connections': len(proc.connections()) if hasattr(proc, 'connections') else 0
                        }
                        
                        # 记录数据
                        recorder.record_data_point(current_time, name, info['pid'], monitoring_data)
                        
                        # 显示关键指标
                        print(f"进程 {name} (PID: {info['pid']}):")
                        print(f"  - CPU: {monitoring_data['cpu_percent']:.1f}%")
                        print(f"  - 内存: {monitoring_data['memory_info']['rss']/1024/1024:.1f} MB ({monitoring_data['memory_info']['percent']:.1f}%)")
                        print(f"  - 线程数: {monitoring_data['num_threads']}")
                        print(f"  - 状态: {monitoring_data['status']}")
                        
                        if monitoring_data['io_counters']:
                            io = monitoring_data['io_counters']
                            print(f"  - IO读取: {io.get('read_bytes', 0)/1024/1024:.1f} MB")
                            print(f"  - IO写入: {io.get('write_bytes', 0)/1024/1024:.1f} MB")
                        
                    except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                        print(f"进程 {name}: 监控失败 - {e}")
                else:
                    print(f"进程 {name}: 已停止")
            
            time.sleep(2)
        
        print("\n3. 保存监控数据")
        print("-" * 40)
        
        recorder.save_to_file()
        
        # 显示统计信息
        stats = recorder.get_statistics()
        print(f"监控统计:")
        print(f"  - 数据点总数: {stats['total_data_points']}")
        print(f"  - 监控进程: {stats['processes']}")
        print(f"  - 时间范围: {stats['time_range']['start']} 到 {stats['time_range']['end']}")
        
        print("\n=" * 60)
        print("基本监控功能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 基本监控测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


def test_performance_collector():
    """
    测试性能收集器
    """
    print("\n=" * 60)
    print("性能收集器测试开始")
    print("=" * 60)
    
    logger = Logger(name="performance_test")
    manager = ProcessManager(logger=logger)
    
    try:
        # 创建性能收集器
        collector = PerformanceCollector(logger=logger)
        
        print("\n1. 启动性能收集器")
        print("-" * 40)
        
        collector.start()
        print("✓ 性能收集器已启动")
        
        print("\n2. 创建测试进程")
        print("-" * 40)
        
        # 创建测试进程
        manager.create_process(
            name="perf_test_process",
            target=cpu_stress_task,
            args=(1, 15, 0.8)
        )
        manager.start_process("perf_test_process")
        
        process_info = manager.get_process_info("perf_test_process")
        if process_info:
            test_pid = process_info['pid']
            print(f"✓ 测试进程已启动，PID: {test_pid}")
            
            # 添加进程到性能收集器
            collector.add_process(test_pid)
            print(f"✓ 进程 {test_pid} 已添加到性能收集器")
        
        print("\n3. 收集性能数据")
        print("-" * 40)
        
        # 收集一段时间的性能数据
        collection_time = 10
        start_time = time.time()
        
        while time.time() - start_time < collection_time:
            elapsed = time.time() - start_time
            print(f"收集进度: {elapsed/collection_time*100:.1f}%")
            
            # 获取当前性能数据
            if hasattr(collector, 'get_current_data'):
                current_data = collector.get_current_data()
                if current_data:
                    print(f"当前收集的进程数: {len(current_data)}")
            
            time.sleep(2)
        
        print("\n4. 获取性能报告")
        print("-" * 40)
        
        # 获取性能报告
        if hasattr(collector, 'get_performance_report'):
            report = collector.get_performance_report()
            print("性能报告:")
            print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
        
        # 获取统计信息
        if hasattr(collector, 'get_statistics'):
            stats = collector.get_statistics()
            print("\n统计信息:")
            print(json.dumps(stats, indent=2, ensure_ascii=False, default=str))
        
        print("\n=" * 60)
        print("性能收集器测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 性能收集器测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        if 'collector' in locals():
            collector.stop()
        manager.cleanup()


def test_resource_monitoring():
    """
    测试资源监控
    """
    print("\n=" * 60)
    print("资源监控测试开始")
    print("=" * 60)
    
    logger = Logger(name="resource_test")
    manager = ProcessManager(logger=logger)
    
    try:
        # 创建资源管理器
        resource_manager = ResourceManager(logger=logger)
        
        print("\n1. 系统资源基线")
        print("-" * 40)
        
        # 获取系统基线信息
        system_info = {
            'cpu_count': psutil.cpu_count(),
            'cpu_freq': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else {},
            'memory': psutil.virtual_memory()._asdict(),
            'disk': psutil.disk_usage('/')._asdict(),
            'boot_time': psutil.boot_time()
        }
        
        print("系统基线信息:")
        print(f"  - CPU核心数: {system_info['cpu_count']}")
        print(f"  - CPU频率: {system_info['cpu_freq']}")
        print(f"  - 总内存: {system_info['memory']['total']/1024/1024/1024:.1f} GB")
        print(f"  - 可用内存: {system_info['memory']['available']/1024/1024/1024:.1f} GB")
        print(f"  - 内存使用率: {system_info['memory']['percent']:.1f}%")
        
        print("\n2. 创建资源密集型进程")
        print("-" * 40)
        
        # 创建多个资源密集型进程
        resource_processes = [
            ('cpu_heavy', cpu_stress_task, (1, 20, 0.9)),
            ('memory_heavy', memory_stress_task, (1, 200, 25)),
            ('io_heavy', io_stress_task, (1, 20, 8))
        ]
        
        for name, target, args in resource_processes:
            success = manager.create_process(name=name, target=target, args=args)
            if success:
                manager.start_process(name)
                print(f"✓ 启动资源密集型进程: {name}")
        
        print("\n3. 监控系统资源变化")
        print("-" * 40)
        
        monitoring_duration = 15
        start_time = time.time()
        
        while time.time() - start_time < monitoring_duration:
            elapsed = time.time() - start_time
            
            # 获取当前系统资源状态
            current_cpu = psutil.cpu_percent(interval=1)
            current_memory = psutil.virtual_memory()
            current_disk = psutil.disk_io_counters()
            current_network = psutil.net_io_counters()
            
            print(f"\n--- 资源监控 {elapsed:.1f}s ---")
            print(f"系统CPU使用率: {current_cpu:.1f}%")
            print(f"系统内存使用率: {current_memory.percent:.1f}% ({current_memory.used/1024/1024/1024:.1f} GB / {current_memory.total/1024/1024/1024:.1f} GB)")
            
            if current_disk:
                print(f"磁盘IO - 读取: {current_disk.read_bytes/1024/1024:.1f} MB, 写入: {current_disk.write_bytes/1024/1024:.1f} MB")
            
            if current_network:
                print(f"网络IO - 接收: {current_network.bytes_recv/1024/1024:.1f} MB, 发送: {current_network.bytes_sent/1024/1024:.1f} MB")
            
            # 监控各个进程的资源使用
            print("\n进程资源使用:")
            for name, _, _ in resource_processes:
                info = manager.get_process_info(name)
                if info and info['is_alive']:
                    try:
                        proc = psutil.Process(info['pid'])
                        cpu_percent = proc.cpu_percent()
                        memory_percent = proc.memory_percent()
                        
                        print(f"  {name}: CPU {cpu_percent:.1f}%, 内存 {memory_percent:.1f}%")
                        
                        # 检查资源使用是否超过阈值
                        if cpu_percent > 80:
                            print(f"    ⚠ 警告: {name} CPU使用率过高 ({cpu_percent:.1f}%)")
                        if memory_percent > 10:
                            print(f"    ⚠ 警告: {name} 内存使用率过高 ({memory_percent:.1f}%)")
                            
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        print(f"  {name}: 无法获取资源信息")
            
            time.sleep(2)
        
        print("\n4. 资源使用总结")
        print("-" * 40)
        
        # 最终资源状态
        final_cpu = psutil.cpu_percent(interval=1)
        final_memory = psutil.virtual_memory()
        
        print(f"测试结束时系统状态:")
        print(f"  - CPU使用率: {final_cpu:.1f}%")
        print(f"  - 内存使用率: {final_memory.percent:.1f}%")
        print(f"  - 可用内存: {final_memory.available/1024/1024/1024:.1f} GB")
        
        print("\n=" * 60)
        print("资源监控测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 资源监控测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


def test_monitoring_alerts():
    """
    测试监控告警功能
    """
    print("\n=" * 60)
    print("监控告警功能测试开始")
    print("=" * 60)
    
    logger = Logger(name="alert_test")
    manager = ProcessManager(logger=logger)
    
    # 定义告警阈值
    alert_thresholds = {
        'cpu_percent': 70.0,
        'memory_percent': 15.0,
        'io_read_mb_per_sec': 50.0,
        'io_write_mb_per_sec': 50.0
    }
    
    alerts_triggered = []
    
    def check_alerts(process_name, pid, monitoring_data):
        """检查是否触发告警"""
        alerts = []
        
        if monitoring_data['cpu_percent'] > alert_thresholds['cpu_percent']:
            alerts.append(f"CPU使用率过高: {monitoring_data['cpu_percent']:.1f}%")
        
        if monitoring_data['memory_info']['percent'] > alert_thresholds['memory_percent']:
            alerts.append(f"内存使用率过高: {monitoring_data['memory_info']['percent']:.1f}%")
        
        return alerts
    
    try:
        print("\n1. 设置告警阈值")
        print("-" * 40)
        
        print("告警阈值设置:")
        for key, value in alert_thresholds.items():
            print(f"  - {key}: {value}")
        
        print("\n2. 创建高负载进程")
        print("-" * 40)
        
        # 创建会触发告警的进程
        alert_processes = [
            ('high_cpu', cpu_stress_task, (1, 20, 0.95)),  # 高CPU使用
            ('high_memory', memory_stress_task, (1, 300, 25))  # 高内存使用
        ]
        
        for name, target, args in alert_processes:
            success = manager.create_process(name=name, target=target, args=args)
            if success:
                manager.start_process(name)
                print(f"✓ 启动高负载进程: {name}")
        
        print("\n3. 监控并检测告警")
        print("-" * 40)
        
        monitoring_duration = 15
        start_time = time.time()
        
        while time.time() - start_time < monitoring_duration:
            elapsed = time.time() - start_time
            print(f"\n--- 告警监控 {elapsed:.1f}s ---")
            
            for name, _, _ in alert_processes:
                info = manager.get_process_info(name)
                if info and info['is_alive']:
                    try:
                        proc = psutil.Process(info['pid'])
                        
                        monitoring_data = {
                            'cpu_percent': proc.cpu_percent(interval=0.1),
                            'memory_info': {
                                'percent': proc.memory_percent(),
                                'rss': proc.memory_info().rss
                            }
                        }
                        
                        # 检查告警
                        alerts = check_alerts(name, info['pid'], monitoring_data)
                        
                        print(f"进程 {name}:")
                        print(f"  - CPU: {monitoring_data['cpu_percent']:.1f}%")
                        print(f"  - 内存: {monitoring_data['memory_info']['percent']:.1f}%")
                        
                        if alerts:
                            for alert in alerts:
                                alert_msg = f"[告警] {name} (PID: {info['pid']}): {alert}"
                                print(f"  🚨 {alert_msg}")
                                alerts_triggered.append({
                                    'timestamp': datetime.now().isoformat(),
                                    'process': name,
                                    'pid': info['pid'],
                                    'alert': alert
                                })
                        else:
                            print(f"  ✓ 正常")
                            
                    except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                        print(f"进程 {name}: 监控失败 - {e}")
            
            time.sleep(2)
        
        print("\n4. 告警总结")
        print("-" * 40)
        
        if alerts_triggered:
            print(f"共触发 {len(alerts_triggered)} 次告警:")
            for i, alert in enumerate(alerts_triggered, 1):
                print(f"  {i}. [{alert['timestamp']}] {alert['process']} (PID: {alert['pid']}): {alert['alert']}")
            
            # 保存告警记录
            with open("monitoring_alerts.json", 'w', encoding='utf-8') as f:
                json.dump(alerts_triggered, f, indent=2, ensure_ascii=False)
            print(f"\n✓ 告警记录已保存到: monitoring_alerts.json")
        else:
            print("未触发任何告警")
        
        print("\n=" * 60)
        print("监控告警功能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 监控告警测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        manager.cleanup()


if __name__ == "__main__":
    # 运行所有测试
    test_basic_monitoring()
    test_performance_collector()
    test_resource_monitoring()
    test_monitoring_alerts()
    
    print("\n" + "=" * 60)
    print("所有进程监控测试完成!")
    print("=" * 60)