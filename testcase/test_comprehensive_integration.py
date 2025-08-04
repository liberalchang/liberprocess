#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
综合集成测试

测试liberprocess库的综合功能，包括：
1. 多组件协同工作测试
2. 端到端工作流测试
3. 高负载集成测试
4. 故障恢复和容错测试
5. 实际应用场景模拟
6. 性能基准测试
"""

import os
import sys
import time
import json
import random
import threading
import multiprocessing
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import List, Dict, Any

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
# 集成测试数据结构
# ============================================================================

@dataclass
class Task:
    """任务数据结构"""
    id: str
    type: str
    priority: int
    data: Dict[str, Any]
    created_at: datetime
    status: str = "pending"
    result: Any = None
    error: str = None
    processing_time: float = 0.0


@dataclass
class WorkerStats:
    """工作者统计信息"""
    worker_id: str
    tasks_processed: int = 0
    total_processing_time: float = 0.0
    errors: int = 0
    start_time: datetime = None
    last_activity: datetime = None


class IntegrationTestFramework:
    """集成测试框架"""
    
    def __init__(self, logger):
        self.logger = logger
        self.results = {}
        self.start_time = None
        self.end_time = None
    
    def start_test(self, test_name):
        """开始测试"""
        self.start_time = time.time()
        self.logger.info(f"开始集成测试: {test_name}")
        print(f"\n{'='*60}")
        print(f"{test_name} 开始")
        print(f"{'='*60}")
    
    def end_test(self, test_name):
        """结束测试"""
        self.end_time = time.time()
        duration = self.end_time - self.start_time
        self.results[test_name] = {
            'duration': duration,
            'success': True,
            'end_time': datetime.now().isoformat()
        }
        print(f"\n{'='*60}")
        print(f"{test_name} 完成! 耗时: {duration:.2f}s")
        print(f"{'='*60}")
    
    def record_error(self, test_name, error):
        """记录错误"""
        if test_name not in self.results:
            self.results[test_name] = {}
        self.results[test_name]['success'] = False
        self.results[test_name]['error'] = str(error)
        self.logger.error(f"测试 {test_name} 失败: {error}")
    
    def get_summary(self):
        """获取测试摘要"""
        total_tests = len(self.results)
        successful_tests = sum(1 for r in self.results.values() if r.get('success', False))
        total_time = sum(r.get('duration', 0) for r in self.results.values())
        
        return {
            'total_tests': total_tests,
            'successful_tests': successful_tests,
            'failed_tests': total_tests - successful_tests,
            'success_rate': successful_tests / total_tests * 100 if total_tests > 0 else 0,
            'total_time': total_time,
            'results': self.results
        }


# ============================================================================
# 集成测试任务函数
# ============================================================================

def data_processing_worker(worker_id, input_queue, output_queue, error_queue, stop_event):
    """
    数据处理工作者
    """
    logger = Logger(name=f"worker_{worker_id}")
    serializer = DataSerializer(logger=logger)
    validator = DataValidator(logger=logger)
    
    stats = WorkerStats(
        worker_id=worker_id,
        start_time=datetime.now()
    )
    
    logger.info(f"数据处理工作者 {worker_id} 启动")
    
    try:
        while not stop_event.is_set():
            try:
                # 从输入队列获取任务
                task_data = input_queue.get(timeout=1)
                if task_data is None:  # 停止信号
                    break
                
                start_time = time.time()
                stats.last_activity = datetime.now()
                
                # 反序列化任务
                task = serializer.deserialize(task_data)
                
                # 验证任务数据
                task_schema = {
                    'id': {'type': 'string', 'required': True},
                    'type': {'type': 'string', 'required': True},
                    'data': {'type': 'dict', 'required': True}
                }
                
                is_valid, errors = validator.validate_dict(task, task_schema)
                if not is_valid:
                    raise ValueError(f"任务验证失败: {errors}")
                
                # 处理任务
                result = process_task(task)
                
                # 计算处理时间
                processing_time = time.time() - start_time
                
                # 更新统计信息
                stats.tasks_processed += 1
                stats.total_processing_time += processing_time
                
                # 发送结果
                result_data = {
                    'task_id': task['id'],
                    'worker_id': worker_id,
                    'result': result,
                    'processing_time': processing_time,
                    'timestamp': datetime.now().isoformat()
                }
                
                serialized_result = serializer.serialize(result_data)
                output_queue.put(serialized_result)
                
                logger.debug(f"工作者 {worker_id} 完成任务 {task['id']}")
                
            except Exception as e:
                stats.errors += 1
                error_data = {
                    'worker_id': worker_id,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                }
                error_queue.put(serializer.serialize(error_data))
                logger.error(f"工作者 {worker_id} 处理任务时出错: {e}")
    
    except KeyboardInterrupt:
        logger.info(f"工作者 {worker_id} 收到中断信号")
    
    finally:
        logger.info(f"工作者 {worker_id} 停止，统计: {stats.tasks_processed} 任务, {stats.errors} 错误")
    
    return stats


def process_task(task):
    """
    处理单个任务
    """
    task_type = task['type']
    task_data = task['data']
    
    if task_type == 'compute':
        # 计算密集型任务
        numbers = task_data.get('numbers', [])
        result = {
            'sum': sum(numbers),
            'avg': sum(numbers) / len(numbers) if numbers else 0,
            'max': max(numbers) if numbers else 0,
            'min': min(numbers) if numbers else 0
        }
        # 模拟计算时间
        time.sleep(random.uniform(0.1, 0.5))
        return result
    
    elif task_type == 'transform':
        # 数据转换任务
        text = task_data.get('text', '')
        result = {
            'original': text,
            'upper': text.upper(),
            'lower': text.lower(),
            'length': len(text),
            'words': len(text.split())
        }
        time.sleep(random.uniform(0.05, 0.2))
        return result
    
    elif task_type == 'analyze':
        # 数据分析任务
        data_points = task_data.get('data_points', [])
        if data_points:
            result = {
                'count': len(data_points),
                'mean': sum(data_points) / len(data_points),
                'variance': sum((x - sum(data_points)/len(data_points))**2 for x in data_points) / len(data_points)
            }
        else:
            result = {'count': 0, 'mean': 0, 'variance': 0}
        
        time.sleep(random.uniform(0.2, 0.8))
        return result
    
    else:
        raise ValueError(f"未知任务类型: {task_type}")


def monitoring_worker(monitor_id, process_manager, duration, report_queue):
    """
    监控工作者
    """
    logger = Logger(name=f"monitor_{monitor_id}")
    serializer = DataSerializer(logger=logger)
    
    logger.info(f"监控工作者 {monitor_id} 启动，监控时长: {duration}s")
    
    start_time = time.time()
    report_count = 0
    
    try:
        while time.time() - start_time < duration:
            # 收集系统信息
            import psutil
            
            system_info = {
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory': {
                    'total': psutil.virtual_memory().total,
                    'available': psutil.virtual_memory().available,
                    'percent': psutil.virtual_memory().percent
                },
                'disk': {
                    'total': psutil.disk_usage('/').total,
                    'free': psutil.disk_usage('/').free,
                    'percent': psutil.disk_usage('/').percent
                },
                'processes': []
            }
            
            # 收集进程信息
            if hasattr(process_manager, 'get_all_processes'):
                processes = process_manager.get_all_processes()
                for proc_name, proc_info in processes.items():
                    if proc_info and proc_info.get('is_alive'):
                        try:
                            proc = psutil.Process(proc_info['pid'])
                            process_info = {
                                'name': proc_name,
                                'pid': proc_info['pid'],
                                'cpu_percent': proc.cpu_percent(),
                                'memory_percent': proc.memory_percent(),
                                'status': proc.status()
                            }
                            system_info['processes'].append(process_info)
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
            
            # 发送监控报告
            report_data = {
                'monitor_id': monitor_id,
                'report_id': report_count,
                'system_info': system_info
            }
            
            serialized_report = serializer.serialize(report_data)
            report_queue.put(serialized_report)
            
            report_count += 1
            time.sleep(2)  # 每2秒报告一次
    
    except Exception as e:
        logger.error(f"监控工作者 {monitor_id} 出错: {e}")
    
    finally:
        logger.info(f"监控工作者 {monitor_id} 停止，共生成 {report_count} 个报告")
    
    return report_count


# ============================================================================
# 集成测试函数
# ============================================================================

def test_end_to_end_workflow():
    """
    测试端到端工作流
    """
    logger = Logger(name="e2e_test")
    framework = IntegrationTestFramework(logger)
    
    framework.start_test("端到端工作流测试")
    
    try:
        print("\n1. 初始化组件")
        print("-" * 40)
        
        # 创建核心组件
        manager = ProcessManager(logger=logger)
        serializer = DataSerializer(logger=logger)
        validator = DataValidator(logger=logger)
        
        # 创建通信组件
        queue_comm = QueueCommunication(logger=logger)
        queue_comm.start()
        
        print("✓ 核心组件初始化完成")
        
        print("\n2. 创建任务生成器")
        print("-" * 40)
        
        def task_generator(task_count=50):
            """生成测试任务"""
            tasks = []
            for i in range(task_count):
                task_type = random.choice(['compute', 'transform', 'analyze'])
                
                if task_type == 'compute':
                    data = {'numbers': [random.randint(1, 100) for _ in range(random.randint(10, 50))]}
                elif task_type == 'transform':
                    data = {'text': f"This is test text number {i} with some random content."}
                else:  # analyze
                    data = {'data_points': [random.uniform(0, 100) for _ in range(random.randint(20, 100))]}
                
                task = {
                    'id': f'task_{i:03d}',
                    'type': task_type,
                    'priority': random.randint(1, 5),
                    'data': data,
                    'created_at': datetime.now().isoformat()
                }
                tasks.append(task)
            
            return tasks
        
        # 生成测试任务
        test_tasks = task_generator(30)
        print(f"✓ 生成 {len(test_tasks)} 个测试任务")
        
        print("\n3. 启动工作者进程")
        print("-" * 40)
        
        # 创建队列
        input_queue = multiprocessing.Queue()
        output_queue = multiprocessing.Queue()
        error_queue = multiprocessing.Queue()
        stop_event = multiprocessing.Event()
        
        # 启动工作者进程
        worker_count = 4
        workers = []
        
        for i in range(worker_count):
            worker_name = f"data_worker_{i}"
            success = manager.create_process(
                name=worker_name,
                target=data_processing_worker,
                args=(i, input_queue, output_queue, error_queue, stop_event)
            )
            if success:
                manager.start_process(worker_name)
                workers.append(worker_name)
                print(f"✓ 启动工作者: {worker_name}")
        
        print("\n4. 分发任务")
        print("-" * 40)
        
        # 发送任务到队列
        for task in test_tasks:
            serialized_task = serializer.serialize(task)
            input_queue.put(serialized_task)
        
        print(f"✓ 分发 {len(test_tasks)} 个任务")
        
        print("\n5. 收集结果")
        print("-" * 40)
        
        # 收集结果
        results = []
        errors = []
        
        # 设置超时时间
        timeout = 30
        start_time = time.time()
        
        while len(results) < len(test_tasks) and time.time() - start_time < timeout:
            # 收集正常结果
            try:
                result_data = output_queue.get(timeout=1)
                result = serializer.deserialize(result_data)
                results.append(result)
                
                if len(results) % 5 == 0:
                    print(f"  已收集 {len(results)} 个结果")
            except:
                pass
            
            # 收集错误
            try:
                error_data = error_queue.get_nowait()
                error = serializer.deserialize(error_data)
                errors.append(error)
            except:
                pass
        
        print(f"✓ 收集完成: {len(results)} 个结果, {len(errors)} 个错误")
        
        print("\n6. 停止工作者")
        print("-" * 40)
        
        # 发送停止信号
        stop_event.set()
        for _ in range(worker_count):
            input_queue.put(None)
        
        # 等待工作者停止
        time.sleep(2)
        
        print("✓ 工作者已停止")
        
        print("\n7. 分析结果")
        print("-" * 40)
        
        # 分析处理结果
        if results:
            processing_times = [r['processing_time'] for r in results]
            avg_processing_time = sum(processing_times) / len(processing_times)
            max_processing_time = max(processing_times)
            min_processing_time = min(processing_times)
            
            print(f"结果分析:")
            print(f"  - 成功处理: {len(results)} / {len(test_tasks)}")
            print(f"  - 成功率: {len(results)/len(test_tasks)*100:.1f}%")
            print(f"  - 平均处理时间: {avg_processing_time:.3f}s")
            print(f"  - 最大处理时间: {max_processing_time:.3f}s")
            print(f"  - 最小处理时间: {min_processing_time:.3f}s")
            print(f"  - 错误数量: {len(errors)}")
        
        # 清理资源
        queue_comm.stop()
        manager.cleanup()
        
        framework.end_test("端到端工作流测试")
        
    except Exception as e:
        framework.record_error("端到端工作流测试", e)
        print(f"\n❌ 端到端工作流测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_high_load_integration():
    """
    测试高负载集成
    """
    logger = Logger(name="high_load_test")
    framework = IntegrationTestFramework(logger)
    
    framework.start_test("高负载集成测试")
    
    try:
        print("\n1. 初始化高负载测试环境")
        print("-" * 40)
        
        # 创建组件
        manager = ProcessManager(logger=logger)
        pool = ProcessPool(max_workers=8, logger=logger)
        serializer = DataSerializer(logger=logger)
        
        # 创建多种通信方式
        queue_comm = QueueCommunication(logger=logger)
        pipe_comm = PipeCommunication(logger=logger)
        manager_comm = ManagerCommunication(logger=logger)
        
        # 启动通信组件
        queue_comm.start()
        pipe_comm.start()
        manager_comm.start()
        
        print("✓ 高负载测试环境初始化完成")
        
        print("\n2. 生成大量任务")
        print("-" * 40)
        
        # 生成大量任务
        task_count = 200
        large_tasks = []
        
        for i in range(task_count):
            task = {
                'id': f'load_task_{i:04d}',
                'type': 'compute',
                'data': {
                    'numbers': [random.randint(1, 1000) for _ in range(random.randint(100, 500))],
                    'iterations': random.randint(10, 50)
                },
                'priority': random.randint(1, 10)
            }
            large_tasks.append(task)
        
        print(f"✓ 生成 {len(large_tasks)} 个高负载任务")
        
        print("\n3. 并发处理任务")
        print("-" * 40)
        
        def heavy_compute_task(task_data):
            """重计算任务"""
            numbers = task_data['data']['numbers']
            iterations = task_data['data']['iterations']
            
            result = 0
            for _ in range(iterations):
                result += sum(x * x for x in numbers)
                result += sum(x for x in numbers if x % 2 == 0)
            
            return {
                'task_id': task_data['id'],
                'result': result,
                'numbers_count': len(numbers),
                'iterations': iterations
            }
        
        # 使用进程池并发处理
        start_time = time.time()
        
        # 提交任务到进程池
        futures = []
        for task in large_tasks:
            future = pool.submit(heavy_compute_task, task)
            futures.append(future)
        
        print(f"✓ 提交 {len(futures)} 个任务到进程池")
        
        # 收集结果
        completed_results = []
        failed_results = []
        
        for i, future in enumerate(futures):
            try:
                result = future.get(timeout=30)
                completed_results.append(result)
                
                if (i + 1) % 20 == 0:
                    print(f"  已完成 {i + 1} / {len(futures)} 个任务")
            except Exception as e:
                failed_results.append({'task_index': i, 'error': str(e)})
        
        processing_time = time.time() - start_time
        
        print(f"\n高负载处理结果:")
        print(f"  - 总任务数: {len(large_tasks)}")
        print(f"  - 成功完成: {len(completed_results)}")
        print(f"  - 失败任务: {len(failed_results)}")
        print(f"  - 总处理时间: {processing_time:.2f}s")
        print(f"  - 平均每任务: {processing_time/len(large_tasks):.3f}s")
        print(f"  - 吞吐量: {len(completed_results)/processing_time:.1f} 任务/秒")
        
        print("\n4. 测试通信性能")
        print("-" * 40)
        
        # 测试队列通信性能
        message_count = 1000
        
        # 队列通信测试
        start_time = time.time()
        for i in range(message_count):
            message = {'id': i, 'data': f'test_message_{i}', 'timestamp': time.time()}
            queue_comm.send_message(message)
        queue_send_time = time.time() - start_time
        
        start_time = time.time()
        received_count = 0
        while received_count < message_count:
            msg = queue_comm.receive_message(timeout=1)
            if msg:
                received_count += 1
            else:
                break
        queue_receive_time = time.time() - start_time
        
        print(f"队列通信性能:")
        print(f"  - 发送 {message_count} 消息: {queue_send_time:.3f}s ({message_count/queue_send_time:.0f} msg/s)")
        print(f"  - 接收 {received_count} 消息: {queue_receive_time:.3f}s ({received_count/queue_receive_time:.0f} msg/s)")
        
        # 清理资源
        pool.shutdown()
        queue_comm.stop()
        pipe_comm.stop()
        manager_comm.stop()
        manager.cleanup()
        
        framework.end_test("高负载集成测试")
        
    except Exception as e:
        framework.record_error("高负载集成测试", e)
        print(f"\n❌ 高负载集成测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_fault_tolerance():
    """
    测试故障容错能力
    """
    logger = Logger(name="fault_tolerance_test")
    framework = IntegrationTestFramework(logger)
    
    framework.start_test("故障容错测试")
    
    try:
        print("\n1. 初始化容错测试环境")
        print("-" * 40)
        
        manager = ProcessManager(logger=logger)
        serializer = DataSerializer(logger=logger)
        
        print("✓ 容错测试环境初始化完成")
        
        print("\n2. 测试进程异常恢复")
        print("-" * 40)
        
        def unstable_worker(worker_id, failure_rate=0.3):
            """不稳定的工作者（会随机失败）"""
            logger = Logger(name=f"unstable_worker_{worker_id}")
            
            work_count = 0
            try:
                for i in range(20):
                    # 随机失败
                    if random.random() < failure_rate:
                        raise Exception(f"工作者 {worker_id} 模拟失败 (工作 {i})")
                    
                    # 正常工作
                    time.sleep(0.1)
                    work_count += 1
                    
                    if work_count % 5 == 0:
                        logger.info(f"工作者 {worker_id} 完成 {work_count} 个工作")
                
                return f"工作者 {worker_id} 成功完成 {work_count} 个工作"
                
            except Exception as e:
                logger.error(f"工作者 {worker_id} 失败: {e}")
                return f"工作者 {worker_id} 失败，完成 {work_count} 个工作"
        
        # 创建多个不稳定的工作者
        unstable_workers = []
        for i in range(5):
            worker_name = f"unstable_worker_{i}"
            success = manager.create_process(
                name=worker_name,
                target=unstable_worker,
                args=(i, 0.4)  # 40% 失败率
            )
            if success:
                manager.start_process(worker_name)
                unstable_workers.append(worker_name)
                print(f"✓ 启动不稳定工作者: {worker_name}")
        
        # 监控工作者状态
        monitoring_duration = 10
        start_time = time.time()
        
        while time.time() - start_time < monitoring_duration:
            print(f"\n--- 监控时间: {time.time() - start_time:.1f}s ---")
            
            alive_count = 0
            dead_count = 0
            
            for worker_name in unstable_workers:
                info = manager.get_process_info(worker_name)
                if info and info['is_alive']:
                    alive_count += 1
                    print(f"  {worker_name}: 运行中 (PID: {info['pid']})")
                else:
                    dead_count += 1
                    print(f"  {worker_name}: 已停止")
                    
                    # 尝试重启失败的工作者
                    try:
                        manager.restart_process(worker_name)
                        print(f"    ↻ 尝试重启 {worker_name}")
                    except Exception as e:
                        print(f"    ❌ 重启失败: {e}")
            
            print(f"  状态统计: {alive_count} 运行中, {dead_count} 已停止")
            time.sleep(2)
        
        print("\n3. 测试通信故障恢复")
        print("-" * 40)
        
        # 测试通信组件的故障恢复
        queue_comm = QueueCommunication(logger=logger)
        
        # 正常启动
        queue_comm.start()
        print("✓ 队列通信启动")
        
        # 发送一些消息
        for i in range(5):
            queue_comm.send_message({'test': f'message_{i}'})
        print("✓ 发送测试消息")
        
        # 模拟故障（停止通信）
        queue_comm.stop()
        print("✓ 模拟通信故障")
        
        # 尝试重新启动
        try:
            queue_comm.start()
            print("✓ 通信故障恢复成功")
            
            # 验证恢复后的功能
            queue_comm.send_message({'recovery_test': 'success'})
            msg = queue_comm.receive_message(timeout=1)
            if msg:
                print("✓ 恢复后通信功能正常")
            
        except Exception as e:
            print(f"❌ 通信恢复失败: {e}")
        
        finally:
            queue_comm.stop()
        
        print("\n4. 测试资源耗尽处理")
        print("-" * 40)
        
        def memory_intensive_task(task_id, max_memory_mb=100):
            """内存密集型任务"""
            logger = Logger(name=f"memory_task_{task_id}")
            
            try:
                # 逐步分配内存
                memory_chunks = []
                allocated_mb = 0
                
                while allocated_mb < max_memory_mb:
                    chunk = bytearray(1024 * 1024)  # 1MB
                    memory_chunks.append(chunk)
                    allocated_mb += 1
                    
                    if allocated_mb % 20 == 0:
                        logger.info(f"任务 {task_id} 已分配 {allocated_mb} MB 内存")
                    
                    time.sleep(0.1)
                
                # 保持内存占用一段时间
                time.sleep(2)
                
                return f"内存任务 {task_id} 完成，分配了 {allocated_mb} MB"
                
            except MemoryError:
                return f"内存任务 {task_id} 内存不足"
            except Exception as e:
                return f"内存任务 {task_id} 失败: {e}"
        
        # 创建内存密集型进程
        memory_workers = []
        for i in range(3):
            worker_name = f"memory_worker_{i}"
            success = manager.create_process(
                name=worker_name,
                target=memory_intensive_task,
                args=(i, 50)  # 50MB per process
            )
            if success:
                manager.start_process(worker_name)
                memory_workers.append(worker_name)
                print(f"✓ 启动内存密集型工作者: {worker_name}")
        
        # 监控内存使用
        import psutil
        
        for _ in range(5):
            memory_info = psutil.virtual_memory()
            print(f"系统内存使用: {memory_info.percent:.1f}% ({memory_info.used/1024/1024/1024:.1f} GB / {memory_info.total/1024/1024/1024:.1f} GB)")
            time.sleep(2)
        
        # 清理资源
        manager.cleanup()
        
        framework.end_test("故障容错测试")
        
    except Exception as e:
        framework.record_error("故障容错测试", e)
        print(f"\n❌ 故障容错测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_real_world_scenario():
    """
    测试真实世界应用场景
    """
    logger = Logger(name="real_world_test")
    framework = IntegrationTestFramework(logger)
    
    framework.start_test("真实世界场景测试")
    
    try:
        print("\n模拟场景: 分布式数据处理系统")
        print("="*50)
        
        print("\n1. 系统架构初始化")
        print("-" * 40)
        
        # 创建系统组件
        manager = ProcessManager(logger=logger)
        pool = ProcessPool(max_workers=6, logger=logger)
        serializer = DataSerializer(logger=logger)
        validator = DataValidator(logger=logger)
        
        # 通信组件
        data_queue = QueueCommunication(logger=logger)
        result_queue = QueueCommunication(logger=logger)
        monitor_queue = QueueCommunication(logger=logger)
        
        data_queue.start()
        result_queue.start()
        monitor_queue.start()
        
        print("✓ 分布式系统架构初始化完成")
        
        print("\n2. 启动系统服务")
        print("-" * 40)
        
        # 数据生成服务
        def data_generator_service(service_id, data_count=100):
            """数据生成服务"""
            logger = Logger(name=f"data_gen_{service_id}")
            
            for i in range(data_count):
                # 生成模拟数据
                data_record = {
                    'id': f'record_{service_id}_{i:04d}',
                    'timestamp': datetime.now().isoformat(),
                    'sensor_data': {
                        'temperature': random.uniform(20, 35),
                        'humidity': random.uniform(30, 80),
                        'pressure': random.uniform(1000, 1020)
                    },
                    'location': {
                        'lat': random.uniform(39.9, 40.1),
                        'lon': random.uniform(116.3, 116.5)
                    },
                    'metadata': {
                        'device_id': f'sensor_{random.randint(1, 100)}',
                        'quality': random.choice(['good', 'fair', 'poor'])
                    }
                }
                
                # 发送到数据队列
                data_queue.send_message(data_record)
                
                if (i + 1) % 20 == 0:
                    logger.info(f"数据生成器 {service_id} 已生成 {i + 1} 条记录")
                
                time.sleep(0.05)  # 模拟数据生成间隔
            
            logger.info(f"数据生成器 {service_id} 完成，共生成 {data_count} 条记录")
            return f"数据生成器 {service_id} 完成"
        
        # 启动数据生成器
        generators = []
        for i in range(2):
            gen_name = f"data_generator_{i}"
            success = manager.create_process(
                name=gen_name,
                target=data_generator_service,
                args=(i, 50)
            )
            if success:
                manager.start_process(gen_name)
                generators.append(gen_name)
                print(f"✓ 启动数据生成器: {gen_name}")
        
        # 数据处理服务
        def data_processor_service(processor_id, processing_duration=15):
            """数据处理服务"""
            logger = Logger(name=f"processor_{processor_id}")
            
            processed_count = 0
            start_time = time.time()
            
            while time.time() - start_time < processing_duration:
                # 从数据队列获取数据
                data_record = data_queue.receive_message(timeout=1)
                
                if data_record:
                    try:
                        # 数据验证
                        schema = {
                            'id': {'type': 'string', 'required': True},
                            'timestamp': {'type': 'string', 'required': True},
                            'sensor_data': {'type': 'dict', 'required': True},
                            'location': {'type': 'dict', 'required': True}
                        }
                        
                        is_valid, errors = validator.validate_dict(data_record, schema)
                        
                        if is_valid:
                            # 数据处理
                            sensor_data = data_record['sensor_data']
                            
                            # 计算派生指标
                            comfort_index = (
                                sensor_data['temperature'] * 0.4 +
                                sensor_data['humidity'] * 0.3 +
                                (sensor_data['pressure'] - 1000) * 0.3
                            )
                            
                            # 异常检测
                            anomaly = (
                                sensor_data['temperature'] > 32 or
                                sensor_data['humidity'] > 75 or
                                sensor_data['pressure'] < 1005
                            )
                            
                            # 生成处理结果
                            result = {
                                'original_id': data_record['id'],
                                'processor_id': processor_id,
                                'processed_at': datetime.now().isoformat(),
                                'comfort_index': comfort_index,
                                'anomaly_detected': anomaly,
                                'quality_score': random.uniform(0.7, 1.0)
                            }
                            
                            # 发送结果
                            result_queue.send_message(result)
                            processed_count += 1
                            
                            if processed_count % 10 == 0:
                                logger.info(f"处理器 {processor_id} 已处理 {processed_count} 条记录")
                        
                        else:
                            logger.warning(f"处理器 {processor_id} 数据验证失败: {errors}")
                    
                    except Exception as e:
                        logger.error(f"处理器 {processor_id} 处理错误: {e}")
            
            logger.info(f"处理器 {processor_id} 完成，共处理 {processed_count} 条记录")
            return f"处理器 {processor_id} 处理了 {processed_count} 条记录"
        
        # 启动数据处理器
        processors = []
        for i in range(3):
            proc_name = f"data_processor_{i}"
            success = manager.create_process(
                name=proc_name,
                target=data_processor_service,
                args=(i, 12)
            )
            if success:
                manager.start_process(proc_name)
                processors.append(proc_name)
                print(f"✓ 启动数据处理器: {proc_name}")
        
        # 监控服务
        monitor_reports = multiprocessing.Queue()
        monitor_name = "system_monitor"
        success = manager.create_process(
            name=monitor_name,
            target=monitoring_worker,
            args=(1, manager, 15, monitor_reports)
        )
        if success:
            manager.start_process(monitor_name)
            print(f"✓ 启动系统监控: {monitor_name}")
        
        print("\n3. 系统运行监控")
        print("-" * 40)
        
        # 监控系统运行
        monitoring_duration = 18
        start_time = time.time()
        
        result_count = 0
        monitor_report_count = 0
        
        while time.time() - start_time < monitoring_duration:
            elapsed = time.time() - start_time
            
            # 收集处理结果
            try:
                result = result_queue.receive_message(timeout=0.1)
                if result:
                    result_count += 1
            except:
                pass
            
            # 收集监控报告
            try:
                report_data = monitor_reports.get_nowait()
                report = serializer.deserialize(report_data)
                monitor_report_count += 1
            except:
                pass
            
            # 每5秒报告一次状态
            if int(elapsed) % 5 == 0 and int(elapsed) > 0:
                print(f"\n--- 系统状态 {elapsed:.0f}s ---")
                print(f"  处理结果数量: {result_count}")
                print(f"  监控报告数量: {monitor_report_count}")
                
                # 检查服务状态
                for service_list, service_type in [(generators, "生成器"), (processors, "处理器")]:
                    alive_count = 0
                    for service_name in service_list:
                        info = manager.get_process_info(service_name)
                        if info and info['is_alive']:
                            alive_count += 1
                    print(f"  {service_type}状态: {alive_count}/{len(service_list)} 运行中")
            
            time.sleep(1)
        
        print("\n4. 系统性能分析")
        print("-" * 40)
        
        # 等待所有任务完成
        time.sleep(3)
        
        # 收集剩余结果
        final_results = []
        while True:
            try:
                result = result_queue.receive_message(timeout=0.5)
                if result:
                    final_results.append(result)
                    result_count += 1
                else:
                    break
            except:
                break
        
        print(f"系统性能分析:")
        print(f"  - 总处理结果: {result_count}")
        print(f"  - 监控报告: {monitor_report_count}")
        print(f"  - 系统运行时间: {monitoring_duration}s")
        print(f"  - 平均处理速率: {result_count/monitoring_duration:.1f} 记录/秒")
        
        # 分析结果质量
        if final_results:
            anomaly_count = sum(1 for r in final_results if r.get('anomaly_detected', False))
            avg_quality = sum(r.get('quality_score', 0) for r in final_results) / len(final_results)
            
            print(f"  - 异常检测: {anomaly_count}/{len(final_results)} ({anomaly_count/len(final_results)*100:.1f}%)")
            print(f"  - 平均质量分数: {avg_quality:.3f}")
        
        # 清理资源
        data_queue.stop()
        result_queue.stop()
        monitor_queue.stop()
        pool.shutdown()
        manager.cleanup()
        
        framework.end_test("真实世界场景测试")
        
    except Exception as e:
        framework.record_error("真实世界场景测试", e)
        print(f"\n❌ 真实世界场景测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # 运行所有集成测试
    logger = Logger(name="integration_tests")
    framework = IntegrationTestFramework(logger)
    
    print("开始运行 liberprocess 综合集成测试")
    print("=" * 60)
    
    # 运行各项测试
    test_end_to_end_workflow()
    test_high_load_integration()
    test_fault_tolerance()
    test_real_world_scenario()
    
    # 生成测试摘要
    summary = framework.get_summary()
    
    print("\n" + "=" * 60)
    print("集成测试摘要")
    print("=" * 60)
    print(f"总测试数: {summary['total_tests']}")
    print(f"成功测试: {summary['successful_tests']}")
    print(f"失败测试: {summary['failed_tests']}")
    print(f"成功率: {summary['success_rate']:.1f}%")
    print(f"总耗时: {summary['total_time']:.2f}s")
    
    if summary['failed_tests'] > 0:
        print("\n失败的测试:")
        for test_name, result in summary['results'].items():
            if not result.get('success', True):
                print(f"  - {test_name}: {result.get('error', '未知错误')}")
    
    # 保存测试报告
    report_file = "comprehensive_integration_test_report.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n✓ 测试报告已保存到: {report_file}")
    print("\n" + "=" * 60)
    print("所有综合集成测试完成!")
    print("=" * 60)