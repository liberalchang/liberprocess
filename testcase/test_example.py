#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试示例

这个文件展示了如何使用 liberprocess 测试框架和工具，
包括基本测试、性能测试、资源监控等功能的使用方法。

这个示例可以作为编写新测试的模板和参考。
"""

import os
import sys
import time
import unittest
import multiprocessing
from typing import List, Any

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import (
    ProcessManager, ProcessPool, QueueCommunication, 
    DataSerializer, Logger
)
from test_utils import (
    TestEnvironment, PerformanceTimer, DataGenerator,
    resource_monitoring, assert_performance, assert_eventually,
    assert_process_alive, performance_test, retry_on_failure
)
from test_config import DEFAULT_CONFIG, QUICK_CONFIG


# ============================================================================
# 示例任务函数
# ============================================================================

def simple_task(x: int) -> int:
    """简单的计算任务"""
    return x * x


def io_task(data: str, delay: float = 0.1) -> str:
    """模拟IO任务"""
    time.sleep(delay)
    return f"处理完成: {data}"


def cpu_intensive_task(n: int) -> int:
    """CPU密集型任务"""
    result = 0
    for i in range(n):
        result += i * i
    return result


def memory_task(size_mb: int) -> int:
    """内存使用任务"""
    # 分配指定大小的内存
    data = [0] * (size_mb * 1024 * 256)  # 每个int约4字节
    return len(data)


def error_task(should_fail: bool = False) -> str:
    """可能出错的任务"""
    if should_fail:
        raise ValueError("故意抛出的错误")
    return "任务成功完成"


# ============================================================================
# 基础测试示例
# ============================================================================

class TestBasicExample(unittest.TestCase):
    """基础测试示例"""
    
    def setUp(self):
        """测试前设置"""
        self.logger = Logger(name="test_example")
        self.config = QUICK_CONFIG  # 使用快速配置
    
    def tearDown(self):
        """测试后清理"""
        pass
    
    def test_simple_process_creation(self):
        """测试简单的进程创建"""
        self.logger.info("开始测试进程创建")
        
        with TestEnvironment("process_creation") as env:
            # 创建进程管理器
            manager = ProcessManager()
            
            # 创建进程
            process = manager.create_process(
                target=simple_task,
                args=(10,),
                name="simple_process"
            )
            
            # 注册进程以便自动清理
            env.register_process(process)
            
            # 启动进程
            manager.start_process(process)
            
            # 验证进程启动
            assert_process_alive(process, timeout=5.0)
            
            # 等待进程完成
            result = manager.join_process(process, timeout=10.0)
            
            # 验证结果
            self.assertEqual(result, 100)
            self.logger.info("进程创建测试完成")
    
    def test_process_pool_basic(self):
        """测试进程池基本功能"""
        self.logger.info("开始测试进程池")
        
        with TestEnvironment("process_pool") as env:
            # 创建进程池
            pool = ProcessPool(max_workers=2)
            env.register_process(pool)  # 注册以便清理
            
            # 提交任务
            tasks = [1, 2, 3, 4, 5]
            futures = []
            
            for task in tasks:
                future = pool.submit(simple_task, task)
                futures.append(future)
            
            # 收集结果
            results = []
            for future in futures:
                result = future.result(timeout=10.0)
                results.append(result)
            
            # 验证结果
            expected = [x * x for x in tasks]
            self.assertEqual(results, expected)
            
            self.logger.info(f"进程池测试完成，处理了 {len(tasks)} 个任务")
    
    def test_communication_basic(self):
        """测试基本通信功能"""
        self.logger.info("开始测试进程通信")
        
        with TestEnvironment("communication") as env:
            # 创建通信对象
            comm = QueueCommunication()
            
            # 发送消息
            test_messages = ["Hello", "World", 123, [1, 2, 3], {"key": "value"}]
            
            for msg in test_messages:
                comm.send(msg)
            
            # 接收消息
            received_messages = []
            for _ in test_messages:
                msg = comm.receive(timeout=5.0)
                received_messages.append(msg)
            
            # 验证消息
            self.assertEqual(received_messages, test_messages)
            
            self.logger.info(f"通信测试完成，传输了 {len(test_messages)} 条消息")
    
    @retry_on_failure(max_attempts=3, delay=1.0)
    def test_with_retry(self):
        """带重试机制的测试示例"""
        self.logger.info("开始带重试的测试")
        
        # 模拟可能失败的操作
        import random
        if random.random() < 0.3:  # 30%概率失败
            raise RuntimeError("随机失败")
        
        self.logger.info("带重试的测试成功")


# ============================================================================
# 性能测试示例
# ============================================================================

class TestPerformanceExample(unittest.TestCase):
    """性能测试示例"""
    
    def setUp(self):
        self.logger = Logger(name="test_performance")
        self.config = DEFAULT_CONFIG
    
    @performance_test(name="进程创建性能", iterations=10)
    def test_process_creation_performance(self):
        """测试进程创建性能"""
        manager = ProcessManager()
        process = manager.create_process(target=simple_task, args=(5,))
        manager.start_process(process)
        manager.join_process(process, timeout=5.0)
        return process
    
    def test_communication_performance(self):
        """测试通信性能"""
        self.logger.info("开始通信性能测试")
        
        with TestEnvironment("comm_perf") as env:
            comm = QueueCommunication()
            
            # 测试不同大小的消息
            message_sizes = [100, 1024, 10240]  # 字节
            
            for size in message_sizes:
                # 生成测试数据
                test_data = DataGenerator.random_bytes(size)
                
                # 性能测试
                with PerformanceTimer(f"消息传输_{size}字节") as timer:
                    iterations = 100
                    
                    for i in range(iterations):
                        comm.send(test_data)
                        received = comm.receive(timeout=5.0)
                        self.assertEqual(received, test_data)
                        timer.add_operation()
                
                # 验证性能
                metrics = timer.metrics
                throughput_mbps = (size * iterations * 2) / (1024 * 1024) / metrics.duration
                
                self.logger.info(f"消息大小: {size}字节, 吞吐量: {throughput_mbps:.2f} MB/s")
                
                # 性能断言
                assert_performance(
                    metrics,
                    max_duration=10.0,  # 最大10秒
                    min_throughput=50   # 最小50操作/秒
                )
    
    def test_cpu_intensive_performance(self):
        """测试CPU密集型任务性能"""
        self.logger.info("开始CPU密集型性能测试")
        
        with TestEnvironment("cpu_perf") as env:
            # 使用资源监控
            with resource_monitoring(interval=0.5) as monitor:
                with PerformanceTimer("CPU密集型任务") as timer:
                    # 创建进程池
                    pool = ProcessPool(max_workers=2)
                    env.register_process(pool)
                    
                    # 提交CPU密集型任务
                    tasks = [100000] * 4
                    futures = []
                    
                    for task in tasks:
                        future = pool.submit(cpu_intensive_task, task)
                        futures.append(future)
                        timer.add_operation()
                    
                    # 等待完成
                    results = []
                    for future in futures:
                        result = future.result(timeout=30.0)
                        results.append(result)
            
            # 分析资源使用
            resource_summary = monitor.get_summary()
            self.logger.info(f"平均CPU使用率: {resource_summary['system_cpu']['avg']:.1f}%")
            self.logger.info(f"峰值内存使用: {resource_summary['process_memory_mb']['max']:.1f}MB")
            
            # 验证结果
            self.assertEqual(len(results), len(tasks))
            for result in results:
                self.assertIsInstance(result, int)
                self.assertGreater(result, 0)


# ============================================================================
# 数据处理测试示例
# ============================================================================

class TestDataProcessingExample(unittest.TestCase):
    """数据处理测试示例"""
    
    def setUp(self):
        self.logger = Logger(name="test_data")
        self.serializer = DataSerializer()
    
    def test_data_serialization_performance(self):
        """测试数据序列化性能"""
        self.logger.info("开始数据序列化性能测试")
        
        # 生成不同类型的测试数据
        test_datasets = {
            "简单数据": {"name": "test", "value": 123, "active": True},
            "复杂数据": DataGenerator.random_dict(depth=3, width=5),
            "大列表": DataGenerator.random_list(1000, "mixed"),
            "结构化数据": DataGenerator.generate_structured_data(100)
        }
        
        for name, data in test_datasets.items():
            with PerformanceTimer(f"序列化_{name}") as timer:
                iterations = 50
                
                for i in range(iterations):
                    # 序列化
                    serialized = self.serializer.serialize(data)
                    
                    # 反序列化
                    deserialized = self.serializer.deserialize(serialized)
                    
                    # 验证数据完整性
                    self.assertEqual(deserialized, data)
                    
                    timer.add_operation()
            
            # 计算数据大小和性能
            serialized_size = len(self.serializer.serialize(data))
            throughput = timer.metrics.throughput
            
            self.logger.info(
                f"{name}: 大小={serialized_size}字节, "
                f"性能={throughput:.1f}次/秒, "
                f"耗时={timer.metrics.duration:.3f}秒"
            )
    
    def test_large_data_handling(self):
        """测试大数据处理"""
        self.logger.info("开始大数据处理测试")
        
        with TestEnvironment("large_data") as env:
            # 创建大数据集
            large_dataset = DataGenerator.generate_structured_data(10000)
            
            with PerformanceTimer("大数据处理") as timer:
                # 序列化大数据
                serialized = self.serializer.serialize(large_dataset)
                timer.add_operation()
                
                # 通过通信传输
                comm = QueueCommunication()
                comm.send(serialized)
                received = comm.receive(timeout=30.0)
                timer.add_operation()
                
                # 反序列化
                deserialized = self.serializer.deserialize(received)
                timer.add_operation()
                
                # 验证数据完整性
                self.assertEqual(len(deserialized), len(large_dataset))
                self.assertEqual(deserialized[0], large_dataset[0])
                self.assertEqual(deserialized[-1], large_dataset[-1])
            
            # 性能分析
            data_size_mb = len(serialized) / (1024 * 1024)
            self.logger.info(f"处理数据大小: {data_size_mb:.2f}MB")
            self.logger.info(f"处理时间: {timer.metrics.duration:.2f}秒")
            self.logger.info(f"处理速度: {data_size_mb / timer.metrics.duration:.2f}MB/s")


# ============================================================================
# 错误处理测试示例
# ============================================================================

class TestErrorHandlingExample(unittest.TestCase):
    """错误处理测试示例"""
    
    def setUp(self):
        self.logger = Logger(name="test_error")
    
    def test_process_error_handling(self):
        """测试进程错误处理"""
        self.logger.info("开始进程错误处理测试")
        
        with TestEnvironment("error_handling") as env:
            manager = ProcessManager()
            
            # 创建会出错的进程
            process = manager.create_process(
                target=error_task,
                args=(True,),  # 设置为出错
                name="error_process"
            )
            
            env.register_process(process)
            
            # 启动进程
            manager.start_process(process)
            
            # 等待进程完成（应该会出错）
            with self.assertRaises(Exception):
                manager.join_process(process, timeout=10.0)
            
            # 验证进程状态
            self.assertFalse(process.is_alive())
            
            self.logger.info("进程错误处理测试完成")
    
    def test_timeout_handling(self):
        """测试超时处理"""
        self.logger.info("开始超时处理测试")
        
        def long_running_task():
            time.sleep(10)  # 长时间运行
            return "完成"
        
        with TestEnvironment("timeout_test") as env:
            manager = ProcessManager()
            
            process = manager.create_process(
                target=long_running_task,
                name="long_process"
            )
            
            env.register_process(process)
            
            # 启动进程
            manager.start_process(process)
            
            # 测试超时
            start_time = time.time()
            
            with self.assertRaises(Exception):  # 应该超时
                manager.join_process(process, timeout=2.0)  # 2秒超时
            
            elapsed = time.time() - start_time
            
            # 验证确实在超时时间附近返回
            self.assertLess(elapsed, 3.0)  # 应该在3秒内返回
            self.assertGreater(elapsed, 1.5)  # 应该至少等待1.5秒
            
            # 清理进程
            if process.is_alive():
                process.terminate()
            
            self.logger.info(f"超时处理测试完成，耗时: {elapsed:.2f}秒")


# ============================================================================
# 集成测试示例
# ============================================================================

class TestIntegrationExample(unittest.TestCase):
    """集成测试示例"""
    
    def setUp(self):
        self.logger = Logger(name="test_integration")
    
    def test_end_to_end_workflow(self):
        """测试端到端工作流"""
        self.logger.info("开始端到端工作流测试")
        
        with TestEnvironment("e2e_workflow") as env:
            # 使用资源监控
            with resource_monitoring(interval=1.0) as monitor:
                with PerformanceTimer("端到端工作流") as timer:
                    # 1. 数据准备
                    input_data = DataGenerator.generate_structured_data(100)
                    serializer = DataSerializer()
                    
                    # 2. 数据序列化
                    serialized_data = serializer.serialize(input_data)
                    timer.add_operation()
                    
                    # 3. 进程池处理
                    pool = ProcessPool(max_workers=2)
                    env.register_process(pool)
                    
                    # 4. 分批处理数据
                    batch_size = 25
                    batches = [input_data[i:i+batch_size] for i in range(0, len(input_data), batch_size)]
                    
                    futures = []
                    for batch in batches:
                        future = pool.submit(self._process_batch, batch)
                        futures.append(future)
                        timer.add_operation()
                    
                    # 5. 收集结果
                    results = []
                    for future in futures:
                        batch_result = future.result(timeout=30.0)
                        results.extend(batch_result)
                        timer.add_operation()
                    
                    # 6. 结果验证
                    self.assertEqual(len(results), len(input_data))
                    
                    # 7. 通信传输结果
                    comm = QueueCommunication()
                    final_result = serializer.serialize(results)
                    comm.send(final_result)
                    received_result = comm.receive(timeout=10.0)
                    timer.add_operation()
                    
                    # 8. 最终验证
                    final_data = serializer.deserialize(received_result)
                    self.assertEqual(len(final_data), len(input_data))
            
            # 性能和资源分析
            resource_summary = monitor.get_summary()
            
            self.logger.info(f"工作流完成: {timer.metrics.operations_count} 个操作")
            self.logger.info(f"总耗时: {timer.metrics.duration:.2f}秒")
            self.logger.info(f"平均CPU: {resource_summary['system_cpu']['avg']:.1f}%")
            self.logger.info(f"峰值内存: {resource_summary['process_memory_mb']['max']:.1f}MB")
            
            # 性能断言
            assert_performance(
                timer.metrics,
                max_duration=60.0,  # 最大1分钟
                min_throughput=5    # 最小5操作/秒
            )
    
    def _process_batch(self, batch: List[dict]) -> List[dict]:
        """处理数据批次"""
        # 模拟数据处理
        processed = []
        for item in batch:
            # 添加处理标记
            processed_item = item.copy()
            processed_item['processed'] = True
            processed_item['process_time'] = time.time()
            processed.append(processed_item)
        
        return processed


# ============================================================================
# 主函数
# ============================================================================

def main():
    """主函数"""
    print("liberprocess 测试示例")
    print("=" * 50)
    
    # 配置日志
    logger = Logger(name="test_example_main", level="INFO")
    
    # 显示系统信息
    print(f"Python版本: {sys.version}")
    print(f"CPU核心数: {multiprocessing.cpu_count()}")
    print(f"当前工作目录: {os.getcwd()}")
    print(f"测试配置: {DEFAULT_CONFIG.__class__.__name__}")
    
    # 运行测试
    try:
        # 创建测试套件
        test_classes = [
            TestBasicExample,
            TestPerformanceExample,
            TestDataProcessingExample,
            TestErrorHandlingExample,
            TestIntegrationExample
        ]
        
        total_tests = 0
        total_failures = 0
        total_errors = 0
        
        for test_class in test_classes:
            print(f"\n运行 {test_class.__name__}...")
            
            suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
            runner = unittest.TextTestRunner(verbosity=2)
            result = runner.run(suite)
            
            total_tests += result.testsRun
            total_failures += len(result.failures)
            total_errors += len(result.errors)
        
        # 显示总结
        print("\n" + "=" * 50)
        print("测试总结:")
        print(f"总测试数: {total_tests}")
        print(f"成功: {total_tests - total_failures - total_errors}")
        print(f"失败: {total_failures}")
        print(f"错误: {total_errors}")
        
        success_rate = (total_tests - total_failures - total_errors) / max(total_tests, 1) * 100
        print(f"成功率: {success_rate:.1f}%")
        
        if success_rate >= 90:
            print("🎉 测试表现优秀!")
        elif success_rate >= 75:
            print("✅ 测试表现良好!")
        else:
            print("⚠️ 测试需要改进!")
        
        return 0 if total_failures == 0 and total_errors == 0 else 1
    
    except KeyboardInterrupt:
        print("\n测试被用户中断")
        return 130
    
    except Exception as e:
        logger.error(f"运行测试时发生异常: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())