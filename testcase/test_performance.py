# -*- coding: utf-8 -*-
"""
liberprocess.testcase.test_performance - 性能测试

测试liberprocess库的性能表现，包括吞吐量、延迟、资源使用等。
"""

import os
import sys
import time
import psutil
import unittest
import statistics
import multiprocessing
from concurrent.futures import as_completed

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import liberprocess as lp
except ImportError as e:
    print(f"导入liberprocess失败: {e}")
    sys.exit(1)


def cpu_bound_task(n):
    """CPU密集型任务"""
    result = 0
    for i in range(n):
        result += i * i
    return result


def io_bound_task(duration):
    """IO密集型任务（模拟）"""
    time.sleep(duration)
    return f"Task completed after {duration}s"


def memory_intensive_task(size_mb):
    """内存密集型任务"""
    # 创建指定大小的数据
    data = [0] * (size_mb * 1024 * 256)  # 每个整数约4字节
    # 简单处理数据
    result = sum(data[:1000])
    return result


class PerformanceTestBase(unittest.TestCase):
    """性能测试基类"""
    
    def setUp(self):
        self.start_time = time.time()
        self.start_memory = psutil.Process().memory_info().rss
    
    def tearDown(self):
        end_time = time.time()
        end_memory = psutil.Process().memory_info().rss
        
        duration = end_time - self.start_time
        memory_diff = end_memory - self.start_memory
        
        print(f"\n📊 测试性能: {self._testMethodName}")
        print(f"   ⏱️  执行时间: {duration:.3f}s")
        print(f"   💾 内存变化: {memory_diff / 1024 / 1024:.2f}MB")
    
    def measure_time(self, func, *args, **kwargs):
        """测量函数执行时间"""
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        return result, end - start
    
    def measure_memory(self, func, *args, **kwargs):
        """测量函数内存使用"""
        process = psutil.Process()
        start_memory = process.memory_info().rss
        result = func(*args, **kwargs)
        end_memory = process.memory_info().rss
        return result, end_memory - start_memory


class TestProcessCreationPerformance(PerformanceTestBase):
    """进程创建性能测试"""
    
    def test_process_creation_speed(self):
        """测试进程创建速度"""
        manager = lp.ProcessManager()
        
        try:
            process_count = 50
            creation_times = []
            
            for i in range(process_count):
                start = time.time()
                manager.create_process(
                    name=f"test_process_{i}",
                    target=cpu_bound_task,
                    args=(1000,)
                )
                end = time.time()
                creation_times.append(end - start)
            
            avg_creation_time = statistics.mean(creation_times)
            max_creation_time = max(creation_times)
            min_creation_time = min(creation_times)
            
            print(f"\n📈 进程创建性能统计:")
            print(f"   进程数量: {process_count}")
            print(f"   平均创建时间: {avg_creation_time*1000:.2f}ms")
            print(f"   最大创建时间: {max_creation_time*1000:.2f}ms")
            print(f"   最小创建时间: {min_creation_time*1000:.2f}ms")
            
            # 性能断言
            self.assertLess(avg_creation_time, 0.1, "平均进程创建时间应小于100ms")
            
        finally:
            manager.cleanup()
    
    def test_process_startup_performance(self):
        """测试进程启动性能"""
        manager = lp.ProcessManager()
        
        try:
            process_count = 20
            
            # 创建进程
            for i in range(process_count):
                manager.create_process(
                    name=f"startup_test_{i}",
                    target=io_bound_task,
                    args=(0.1,)
                )
            
            # 测量启动时间
            startup_times = []
            for i in range(process_count):
                start = time.time()
                success = manager.start_process(f"startup_test_{i}")
                end = time.time()
                
                if success:
                    startup_times.append(end - start)
            
            if startup_times:
                avg_startup_time = statistics.mean(startup_times)
                print(f"\n🚀 进程启动性能:")
                print(f"   成功启动: {len(startup_times)}/{process_count}")
                print(f"   平均启动时间: {avg_startup_time*1000:.2f}ms")
                
                self.assertLess(avg_startup_time, 0.05, "平均进程启动时间应小于50ms")
            
            # 等待进程完成
            time.sleep(1.0)
            
        finally:
            manager.cleanup()


class TestCommunicationPerformance(PerformanceTestBase):
    """通信性能测试"""
    
    def test_queue_throughput(self):
        """测试队列吞吐量"""
        queue_comm = lp.QueueCommunication(maxsize=1000)
        
        try:
            message_count = 1000
            message_size = "x" * 1024  # 1KB消息
            
            # 测试发送性能
            start = time.time()
            for i in range(message_count):
                queue_comm.send(f"{message_size}_{i}")
            send_time = time.time() - start
            
            # 测试接收性能
            start = time.time()
            received_count = 0
            for i in range(message_count):
                msg = queue_comm.receive(timeout=1.0)
                if msg:
                    received_count += 1
            receive_time = time.time() - start
            
            send_throughput = message_count / send_time
            receive_throughput = received_count / receive_time
            
            print(f"\n📡 队列通信性能:")
            print(f"   消息数量: {message_count}")
            print(f"   消息大小: 1KB")
            print(f"   发送吞吐量: {send_throughput:.0f} msg/s")
            print(f"   接收吞吐量: {receive_throughput:.0f} msg/s")
            print(f"   接收成功率: {received_count/message_count*100:.1f}%")
            
            self.assertGreater(send_throughput, 100, "发送吞吐量应大于100 msg/s")
            self.assertGreater(receive_throughput, 100, "接收吞吐量应大于100 msg/s")
            
        finally:
            queue_comm.close()
    
    def test_pipe_latency(self):
        """测试管道延迟"""
        pipe_comm = lp.PipeCommunication(duplex=True)
        
        try:
            conn1, conn2 = pipe_comm.get_connections()
            test_count = 100
            latencies = []
            
            for i in range(test_count):
                message = f"test_message_{i}"
                
                start = time.time()
                pipe_comm.send(conn1, message)
                received = pipe_comm.receive(conn2, timeout=1.0)
                end = time.time()
                
                if received == message:
                    latencies.append((end - start) * 1000)  # 转换为毫秒
            
            if latencies:
                avg_latency = statistics.mean(latencies)
                min_latency = min(latencies)
                max_latency = max(latencies)
                
                print(f"\n⚡ 管道通信延迟:")
                print(f"   测试次数: {len(latencies)}/{test_count}")
                print(f"   平均延迟: {avg_latency:.2f}ms")
                print(f"   最小延迟: {min_latency:.2f}ms")
                print(f"   最大延迟: {max_latency:.2f}ms")
                
                self.assertLess(avg_latency, 10, "平均延迟应小于10ms")
            
        finally:
            pipe_comm.close()
    
    def test_serialization_performance(self):
        """测试序列化性能"""
        serializer = lp.DataSerializer()
        
        # 测试数据
        test_data = {
            "large_list": list(range(10000)),
            "nested_dict": {f"key_{i}": f"value_{i}" for i in range(1000)},
            "metadata": {
                "timestamp": time.time(),
                "version": "1.0.0",
                "description": "Performance test data" * 100
            }
        }
        
        formats = ["json", "pickle"]
        
        for fmt in formats:
            # 序列化性能
            start = time.time()
            serialized = serializer.serialize(test_data, format=fmt)
            serialize_time = time.time() - start
            
            # 反序列化性能
            start = time.time()
            deserialized = serializer.deserialize(serialized, format=fmt)
            deserialize_time = time.time() - start
            
            data_size = len(serialized) if isinstance(serialized, (str, bytes)) else 0
            
            print(f"\n🔄 {fmt.upper()}序列化性能:")
            print(f"   数据大小: {data_size/1024:.1f}KB")
            print(f"   序列化时间: {serialize_time*1000:.2f}ms")
            print(f"   反序列化时间: {deserialize_time*1000:.2f}ms")
            print(f"   序列化速度: {data_size/1024/serialize_time:.1f}KB/s")
            
            self.assertEqual(deserialized["large_list"][:10], list(range(10)))


class TestProcessPoolPerformance(PerformanceTestBase):
    """进程池性能测试"""
    
    def test_pool_scalability(self):
        """测试进程池可扩展性"""
        task_count = 100
        pool_sizes = [1, 2, 4, 8]
        
        for pool_size in pool_sizes:
            pool = lp.ProcessPool(processes=pool_size)
            
            try:
                start = time.time()
                
                # 提交任务
                futures = []
                for i in range(task_count):
                    future = pool.submit(cpu_bound_task, 10000)
                    futures.append(future)
                
                # 等待所有任务完成
                results = []
                for future in as_completed(futures, timeout=30):
                    results.append(future.result())
                
                end = time.time()
                total_time = end - start
                throughput = task_count / total_time
                
                print(f"\n⚙️  进程池性能 (进程数: {pool_size}):")
                print(f"   任务数量: {task_count}")
                print(f"   总执行时间: {total_time:.2f}s")
                print(f"   任务吞吐量: {throughput:.1f} tasks/s")
                print(f"   平均任务时间: {total_time/task_count*1000:.1f}ms")
                
                self.assertEqual(len(results), task_count)
                
            finally:
                pool.close()
    
    def test_memory_usage_under_load(self):
        """测试负载下的内存使用"""
        pool = lp.ProcessPool(processes=4)
        
        try:
            process = psutil.Process()
            initial_memory = process.memory_info().rss
            
            # 提交内存密集型任务
            futures = []
            for i in range(20):
                future = pool.submit(memory_intensive_task, 10)  # 10MB per task
                futures.append(future)
            
            # 监控内存使用
            peak_memory = initial_memory
            for future in as_completed(futures, timeout=60):
                current_memory = process.memory_info().rss
                peak_memory = max(peak_memory, current_memory)
                future.result()
            
            final_memory = process.memory_info().rss
            
            memory_increase = (peak_memory - initial_memory) / 1024 / 1024
            memory_cleanup = (peak_memory - final_memory) / 1024 / 1024
            
            print(f"\n💾 内存使用分析:")
            print(f"   初始内存: {initial_memory/1024/1024:.1f}MB")
            print(f"   峰值内存: {peak_memory/1024/1024:.1f}MB")
            print(f"   最终内存: {final_memory/1024/1024:.1f}MB")
            print(f"   内存增长: {memory_increase:.1f}MB")
            print(f"   内存回收: {memory_cleanup:.1f}MB")
            
            # 内存增长不应过大
            self.assertLess(memory_increase, 500, "内存增长应小于500MB")
            
        finally:
            pool.close()


class TestMonitoringPerformance(PerformanceTestBase):
    """监控性能测试"""
    
    def test_monitoring_overhead(self):
        """测试监控开销"""
        monitor = lp.ProcessMonitor()
        collector = lp.PerformanceCollector()
        
        # 测试进程监控开销
        current_pid = os.getpid()
        monitoring_times = []
        
        for _ in range(100):
            start = time.time()
            info = monitor.get_process_info(current_pid)
            end = time.time()
            
            if info:
                monitoring_times.append((end - start) * 1000)
        
        if monitoring_times:
            avg_monitoring_time = statistics.mean(monitoring_times)
            print(f"\n📊 进程监控开销:")
            print(f"   平均监控时间: {avg_monitoring_time:.2f}ms")
            print(f"   监控成功率: {len(monitoring_times)}/100")
            
            self.assertLess(avg_monitoring_time, 10, "监控开销应小于10ms")
        
        # 测试系统性能收集开销
        collection_times = []
        
        for _ in range(50):
            start = time.time()
            perf_data = collector.collect_system_performance()
            end = time.time()
            
            if perf_data:
                collection_times.append((end - start) * 1000)
        
        if collection_times:
            avg_collection_time = statistics.mean(collection_times)
            print(f"\n📈 性能收集开销:")
            print(f"   平均收集时间: {avg_collection_time:.2f}ms")
            print(f"   收集成功率: {len(collection_times)}/50")
            
            self.assertLess(avg_collection_time, 50, "性能收集开销应小于50ms")


class TestOverallPerformance(PerformanceTestBase):
    """整体性能测试"""
    
    def test_concurrent_operations(self):
        """测试并发操作性能"""
        # 创建多个组件
        manager = lp.ProcessManager()
        pool = lp.ProcessPool(processes=4)
        queue_comm = lp.QueueCommunication(maxsize=100)
        monitor = lp.ProcessMonitor()
        
        try:
            start_time = time.time()
            
            # 1. 创建多个进程
            for i in range(10):
                manager.create_process(
                    name=f"worker_{i}",
                    target=cpu_bound_task,
                    args=(5000,)
                )
            
            # 2. 启动进程
            for i in range(10):
                manager.start_process(f"worker_{i}")
            
            # 3. 提交池任务
            pool_futures = []
            for i in range(20):
                future = pool.submit(io_bound_task, 0.1)
                pool_futures.append(future)
            
            # 4. 发送队列消息
            for i in range(50):
                queue_comm.send(f"message_{i}")
            
            # 5. 监控系统
            collector = lp.PerformanceCollector()
            perf_data = collector.collect_system_performance()
            
            # 6. 等待所有操作完成
            for future in as_completed(pool_futures, timeout=10):
                future.result()
            
            # 接收队列消息
            received_messages = []
            for _ in range(50):
                msg = queue_comm.receive(timeout=1.0)
                if msg:
                    received_messages.append(msg)
            
            # 等待进程完成
            time.sleep(2.0)
            
            end_time = time.time()
            total_time = end_time - start_time
            
            print(f"\n🎯 并发操作性能:")
            print(f"   总执行时间: {total_time:.2f}s")
            print(f"   进程创建: 10个")
            print(f"   池任务: 20个")
            print(f"   队列消息: {len(received_messages)}/50")
            print(f"   系统监控: {'成功' if perf_data else '失败'}")
            
            self.assertLess(total_time, 15, "并发操作应在15秒内完成")
            self.assertGreater(len(received_messages), 40, "应接收到大部分队列消息")
            
        finally:
            manager.cleanup()
            pool.close()
            queue_comm.close()


def run_performance_tests():
    """运行所有性能测试"""
    print("\n" + "="*60)
    print("🚀 运行liberprocess性能测试")
    print("="*60)
    
    # 创建测试套件
    test_classes = [
        TestProcessCreationPerformance,
        TestCommunicationPerformance,
        TestProcessPoolPerformance,
        TestMonitoringPerformance,
        TestOverallPerformance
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
        print("✅ 所有性能测试通过")
    else:
        print("❌ 部分性能测试失败")
    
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
            print(f"- {test}: {traceback.split('\n')[-2].strip()}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_performance_tests()
    sys.exit(0 if success else 1)