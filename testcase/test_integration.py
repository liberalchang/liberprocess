# -*- coding: utf-8 -*-
"""
liberprocess.testcase.test_integration - 集成测试

测试liberprocess库各模块之间的集成和协作功能。
"""

import os
import sys
import time
import unittest
import multiprocessing
from concurrent.futures import as_completed

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import liberprocess as lp
except ImportError as e:
    print(f"导入liberprocess失败: {e}")
    sys.exit(1)


def worker_function(name, duration, queue_comm=None):
    """工作进程函数"""
    start_time = time.time()
    
    # 模拟工作
    time.sleep(duration)
    
    result = {
        "worker_name": name,
        "duration": duration,
        "actual_time": time.time() - start_time,
        "pid": os.getpid()
    }
    
    # 如果提供了队列，发送结果
    if queue_comm:
        queue_comm.send(result)
    
    return result


def cpu_intensive_task(n):
    """CPU密集型任务"""
    result = 0
    for i in range(n):
        result += i * i
    return result


class TestProcessManagerIntegration(unittest.TestCase):
    """进程管理器集成测试"""
    
    def setUp(self):
        self.manager = lp.ProcessManager()
        self.queue_comm = lp.QueueCommunication(maxsize=20)
    
    def tearDown(self):
        self.manager.cleanup()
        self.queue_comm.close()
    
    def test_multiple_processes_with_communication(self):
        """测试多进程与通信的集成"""
        process_count = 3
        
        # 创建多个进程
        for i in range(process_count):
            self.manager.create_process(
                name=f"worker_{i}",
                target=worker_function,
                args=(f"worker_{i}", 0.2, self.queue_comm)
            )
        
        # 启动所有进程
        for i in range(process_count):
            self.assertTrue(self.manager.start_process(f"worker_{i}"))
        
        # 等待所有进程完成
        time.sleep(1.0)
        
        # 收集结果
        results = []
        for _ in range(process_count):
            result = self.queue_comm.receive(timeout=1.0)
            if result:
                results.append(result)
        
        self.assertEqual(len(results), process_count)
        
        # 验证每个进程都有不同的PID
        pids = [result["pid"] for result in results]
        self.assertEqual(len(set(pids)), process_count)
    
    def test_process_monitoring_integration(self):
        """测试进程监控集成"""
        # 创建一个长时间运行的进程
        self.manager.create_process(
            name="long_runner",
            target=worker_function,
            args=("long_runner", 2.0)
        )
        
        self.manager.start_process("long_runner")
        
        # 创建进程监控器
        monitor = lp.ProcessMonitor()
        
        # 获取进程信息
        process_info = self.manager.get_process_info("long_runner")
        self.assertIsNotNone(process_info)
        
        if process_info and "pid" in process_info:
            pid = process_info["pid"]
            
            # 监控进程
            monitor_info = monitor.get_process_info(pid)
            self.assertIsNotNone(monitor_info)
            
            # 验证监控信息
            self.assertIn("cpu_percent", monitor_info)
            self.assertIn("memory_info", monitor_info)
        
        # 等待进程完成
        time.sleep(2.5)


class TestProcessPoolIntegration(unittest.TestCase):
    """进程池集成测试"""
    
    def setUp(self):
        self.pool = lp.ProcessPool(processes=2)
    
    def tearDown(self):
        self.pool.close()
    
    def test_pool_with_monitoring(self):
        """测试进程池与监控的集成"""
        # 提交任务
        tasks = [1000, 2000, 3000, 4000]
        futures = []
        
        for task in tasks:
            future = self.pool.submit(cpu_intensive_task, task)
            futures.append(future)
        
        # 创建性能收集器
        collector = lp.PerformanceCollector()
        
        # 等待任务完成并收集性能数据
        results = []
        for future in as_completed(futures, timeout=10):
            result = future.result()
            results.append(result)
            
            # 收集性能数据
            perf_data = collector.collect_system_performance()
            self.assertIsNotNone(perf_data)
            self.assertIn("cpu_percent", perf_data)
            self.assertIn("memory_percent", perf_data)
        
        self.assertEqual(len(results), len(tasks))
    
    def test_pool_with_communication(self):
        """测试进程池与通信的集成"""
        # 创建管理器通信
        manager_comm = lp.ManagerCommunication()
        shared_dict = manager_comm.create_shared_dict("results")
        
        def task_with_shared_data(task_id, value):
            """使用共享数据的任务"""
            result = value * value
            shared_dict[f"task_{task_id}"] = result
            return result
        
        # 提交任务
        tasks = [(i, i * 10) for i in range(4)]
        futures = []
        
        for task_id, value in tasks:
            future = self.pool.submit(task_with_shared_data, task_id, value)
            futures.append(future)
        
        # 等待所有任务完成
        for future in as_completed(futures, timeout=10):
            future.result()
        
        # 验证共享数据
        self.assertEqual(len(shared_dict), len(tasks))
        for task_id, value in tasks:
            expected_result = value * value
            self.assertEqual(shared_dict[f"task_{task_id}"], expected_result)
        
        manager_comm.close()


class TestCommunicationIntegration(unittest.TestCase):
    """通信模块集成测试"""
    
    def test_multi_communication_channels(self):
        """测试多种通信方式的集成"""
        # 创建不同的通信方式
        queue_comm = lp.QueueCommunication(maxsize=10)
        pipe_comm = lp.PipeCommunication(duplex=True)
        manager_comm = lp.ManagerCommunication()
        
        try:
            # 测试数据
            test_data = {"message": "Hello", "value": 123, "items": [1, 2, 3]}
            
            # 队列通信
            queue_comm.send(test_data)
            queue_result = queue_comm.receive()
            self.assertEqual(queue_result, test_data)
            
            # 管道通信
            conn1, conn2 = pipe_comm.get_connections()
            pipe_comm.send(conn1, test_data)
            pipe_result = pipe_comm.receive(conn2)
            self.assertEqual(pipe_result, test_data)
            
            # 管理器通信
            shared_dict = manager_comm.create_shared_dict("test_dict")
            shared_dict.update(test_data)
            self.assertEqual(dict(shared_dict), test_data)
            
        finally:
            queue_comm.close()
            pipe_comm.close()
            manager_comm.close()
    
    def test_serialization_with_communication(self):
        """测试序列化与通信的集成"""
        serializer = lp.DataSerializer()
        queue_comm = lp.QueueCommunication(maxsize=10)
        
        try:
            # 复杂数据结构
            complex_data = {
                "nested": {
                    "list": [1, 2, {"inner": "value"}],
                    "tuple": (1, 2, 3)
                },
                "timestamp": time.time()
            }
            
            # 序列化后发送
            serialized = serializer.serialize(complex_data, format="pickle")
            queue_comm.send(serialized, serialize=False)
            
            # 接收后反序列化
            received = queue_comm.receive(deserialize=False)
            deserialized = serializer.deserialize(received, format="pickle")
            
            self.assertEqual(deserialized["nested"]["list"], complex_data["nested"]["list"])
            self.assertEqual(deserialized["nested"]["tuple"], complex_data["nested"]["tuple"])
            
        finally:
            queue_comm.close()


class TestMonitoringIntegration(unittest.TestCase):
    """监控模块集成测试"""
    
    def test_comprehensive_monitoring(self):
        """测试综合监控功能"""
        # 创建监控组件
        process_monitor = lp.ProcessMonitor()
        performance_collector = lp.PerformanceCollector()
        resource_manager = lp.ResourceManager()
        
        # 创建进程管理器
        manager = lp.ProcessManager()
        
        try:
            # 创建一个CPU密集型进程
            manager.create_process(
                name="cpu_worker",
                target=cpu_intensive_task,
                args=(100000,)
            )
            
            manager.start_process("cpu_worker")
            time.sleep(0.5)  # 让进程运行一段时间
            
            # 收集系统性能数据
            system_perf = performance_collector.collect_system_performance()
            self.assertIsNotNone(system_perf)
            self.assertIn("cpu_percent", system_perf)
            self.assertIn("memory_percent", system_perf)
            
            # 获取进程信息
            process_info = manager.get_process_info("cpu_worker")
            if process_info and "pid" in process_info:
                pid = process_info["pid"]
                
                # 监控特定进程
                proc_info = process_monitor.get_process_info(pid)
                if proc_info:  # 进程可能已经结束
                    self.assertIn("cpu_percent", proc_info)
                    self.assertIn("memory_info", proc_info)
            
            # 检查资源限制
            resource_status = resource_manager.check_all_limits()
            self.assertIsInstance(resource_status, dict)
            
            # 等待进程完成
            time.sleep(2.0)
            
        finally:
            manager.cleanup()


class TestFullWorkflow(unittest.TestCase):
    """完整工作流程测试"""
    
    def test_complete_workflow(self):
        """测试完整的工作流程"""
        # 创建所有必要的组件
        manager = lp.ProcessManager()
        pool = lp.ProcessPool(processes=2)
        queue_comm = lp.QueueCommunication(maxsize=20)
        monitor = lp.ProcessMonitor()
        validator = lp.DataValidator()
        serializer = lp.DataSerializer()
        
        try:
            # 1. 数据验证
            task_data = {
                "task_id": 1,
                "duration": 0.5,
                "data": [1, 2, 3, 4, 5]
            }
            
            schema = {
                "task_id": "required|type:int",
                "duration": "required|type:float|range:0,10",
                "data": "required|type:list"
            }
            
            self.assertTrue(validator.validate_dict(task_data, schema))
            
            # 2. 数据序列化
            serialized_data = serializer.serialize(task_data, format="json")
            self.assertIsNotNone(serialized_data)
            
            # 3. 进程池任务提交
            def validated_task(serialized_input):
                """经过验证的任务"""
                data = serializer.deserialize(serialized_input, format="json")
                time.sleep(data["duration"])
                return {
                    "task_id": data["task_id"],
                    "result": sum(data["data"]),
                    "pid": os.getpid()
                }
            
            future = pool.submit(validated_task, serialized_data)
            
            # 4. 监控系统性能
            collector = lp.PerformanceCollector()
            perf_data = collector.collect_system_performance()
            self.assertIsNotNone(perf_data)
            
            # 5. 获取任务结果
            result = future.result(timeout=5)
            self.assertEqual(result["task_id"], task_data["task_id"])
            self.assertEqual(result["result"], sum(task_data["data"]))
            
            # 6. 通过队列发送结果
            queue_comm.send(result)
            received_result = queue_comm.receive()
            self.assertEqual(received_result, result)
            
        finally:
            manager.cleanup()
            pool.close()
            queue_comm.close()


def run_integration_tests():
    """运行所有集成测试"""
    print("\n" + "="*60)
    print("🔗 运行liberprocess集成测试")
    print("="*60)
    
    # 创建测试套件
    test_classes = [
        TestProcessManagerIntegration,
        TestProcessPoolIntegration,
        TestCommunicationIntegration,
        TestMonitoringIntegration,
        TestFullWorkflow
    ]
    
    suite = unittest.TestSuite()
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        suite.addTests(tests)
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出结果
    print("\n" + "="*60)
    if result.wasSuccessful():
        print("✅ 所有集成测试通过")
    else:
        print("❌ 部分集成测试失败")
    
    print(f"运行了 {result.testsRun} 个测试")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    
    if result.failures:
        print("\n失败的测试:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback.split('AssertionError: ')[-1].strip()}")
    
    if result.errors:
        print("\n错误的测试:")
        for test, traceback in result.errors:
            error_lines = traceback.split('\n')
            print(f"- {test}: {error_lines[-2].strip()}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_integration_tests()
    sys.exit(0 if success else 1)