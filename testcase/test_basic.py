#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
liberprocess库基本功能测试

这个文件包含了liberprocess库的基本功能测试。
"""

import os
import sys
import time
import unittest
from datetime import datetime

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import liberprocess as lp
except ImportError as e:
    print(f"导入liberprocess失败: {e}")
    print("请确保所有依赖模块都已正确创建")
    sys.exit(1)


class TestBasicFunctionality(unittest.TestCase):
    """
    基本功能测试类
    """
    
    def setUp(self):
        """测试前的设置"""
        self.test_data = {
            "name": "test",
            "value": 123,
            "timestamp": datetime.now()
        }
    
    def tearDown(self):
        """测试后的清理"""
        pass
    
    def test_import_modules(self):
        """测试模块导入"""
        # 测试核心模块
        self.assertTrue(hasattr(lp, 'ProcessManager'))
        self.assertTrue(hasattr(lp, 'ProcessCreator'))
        self.assertTrue(hasattr(lp, 'ProcessPool'))
        
        # 测试通信模块
        self.assertTrue(hasattr(lp, 'QueueCommunication'))
        self.assertTrue(hasattr(lp, 'PipeCommunication'))
        self.assertTrue(hasattr(lp, 'ManagerCommunication'))
        
        # 测试监控模块
        self.assertTrue(hasattr(lp, 'ProcessMonitor'))
        self.assertTrue(hasattr(lp, 'PerformanceCollector'))
        self.assertTrue(hasattr(lp, 'ResourceManager'))
        
        # 测试工具模块
        self.assertTrue(hasattr(lp, 'Logger'))
        self.assertTrue(hasattr(lp, 'DataValidator'))
        self.assertTrue(hasattr(lp, 'DataSerializer'))
    
    def test_convenience_functions(self):
        """测试便捷函数"""
        # 测试便捷函数存在
        self.assertTrue(hasattr(lp, 'create_process'))
        self.assertTrue(hasattr(lp, 'create_process_pool'))
        self.assertTrue(hasattr(lp, 'create_queue_comm'))
        self.assertTrue(hasattr(lp, 'create_pipe_comm'))
        self.assertTrue(hasattr(lp, 'create_manager_comm'))
        self.assertTrue(hasattr(lp, 'create_monitor'))
        self.assertTrue(hasattr(lp, 'create_logger'))
        self.assertTrue(hasattr(lp, 'get_system_info'))
        self.assertTrue(hasattr(lp, 'get_process_info'))
    
    def test_version_info(self):
        """测试版本信息"""
        self.assertTrue(hasattr(lp, '__version__'))
        self.assertTrue(hasattr(lp, '__author__'))
        self.assertTrue(hasattr(lp, '__license__'))
        
        self.assertEqual(lp.__version__, '1.0.0')
        self.assertEqual(lp.__author__, 'liberprocess开发团队')
        self.assertEqual(lp.__license__, 'MIT')
    
    def test_config_class(self):
        """测试配置类"""
        self.assertTrue(hasattr(lp, 'Config'))
        
        # 测试配置方法
        config = lp.Config.get_config()
        self.assertIsInstance(config, dict)
        
        # 测试设置方法
        lp.Config.set_debug_mode(True)
        lp.Config.set_default_log_level('DEBUG')
        
        updated_config = lp.Config.get_config()
        self.assertTrue(updated_config['debug_mode'])
        self.assertEqual(updated_config['default_log_level'], 'DEBUG')
    
    def test_system_info(self):
        """测试系统信息获取"""
        system_info = lp.get_system_info()
        self.assertIsInstance(system_info, dict)
        
        # 检查基本字段
        if 'error' not in system_info:
            self.assertIn('platform', system_info)
            self.assertIn('cpu', system_info)
            self.assertIn('memory', system_info)
    
    def test_process_info(self):
        """测试进程信息获取"""
        process_info = lp.get_process_info()
        self.assertIsInstance(process_info, dict)
        
        # 检查基本字段
        if 'error' not in process_info:
            self.assertIn('pid', process_info)
            self.assertIn('name', process_info)
            self.assertEqual(process_info['pid'], os.getpid())
    
    def test_logger_creation(self):
        """测试日志记录器创建"""
        logger = lp.create_logger(name='test_logger', level='INFO')
        self.assertIsInstance(logger, lp.Logger)
        
        # 测试日志记录
        logger.info("测试日志消息")
        logger.warning("测试警告消息")
        logger.error("测试错误消息")
    
    def test_data_validator(self):
        """测试数据验证器"""
        validator = lp.DataValidator()
        
        # 定义验证规则
        schema = {
            "name": {"required": True, "type": str},
            "age": {"required": True, "type": int, "min_value": 0}
        }
        
        # 测试有效数据
        valid_data = {"name": "test", "age": 25}
        is_valid = validator.validate(valid_data, schema)
        self.assertTrue(is_valid)
        
        # 测试无效数据
        invalid_data = {"name": "test", "age": -5}
        is_valid = validator.validate(invalid_data, schema)
        self.assertFalse(is_valid)
    
    def test_data_serializer(self):
        """测试数据序列化器"""
        serializer = lp.DataSerializer()
        
        # 测试JSON序列化
        test_data = {"name": "test", "value": 123}
        serialized = serializer.serialize(test_data, format="json")
        self.assertIsInstance(serialized, (str, bytes))
        
        # 测试反序列化
        deserialized = serializer.deserialize(serialized, format="json")
        self.assertEqual(deserialized["name"], "test")
        self.assertEqual(deserialized["value"], 123)
    
    def test_queue_communication(self):
        """测试队列通信"""
        queue_comm = lp.create_queue_comm(maxsize=10)
        self.assertIsInstance(queue_comm, lp.QueueCommunication)
        
        # 测试消息发送和接收
        test_message = "Hello, liberprocess!"
        queue_comm.send(test_message)
        
        received_message = queue_comm.receive()
        self.assertEqual(received_message, test_message)
    
    def test_pipe_communication(self):
        """测试管道通信"""
        pipe_comm = lp.create_pipe_comm(duplex=True)
        self.assertIsInstance(pipe_comm, lp.PipeCommunication)
        
        # 测试数据发送和接收
        test_data = {"message": "Hello, pipe!"}
        conn1, conn2 = pipe_comm.get_connections()
        pipe_comm.send(conn1, test_data)
        
        received_data = pipe_comm.receive(conn2)
        self.assertEqual(received_data["message"], "Hello, pipe!")
        
        pipe_comm.close()
    
    def test_manager_communication(self):
        """测试管理器通信"""
        manager_comm = lp.create_manager_comm()
        self.assertIsInstance(manager_comm, lp.ManagerCommunication)
        
        # 测试共享字典
        shared_dict = manager_comm.create_shared_dict("test_dict")
        shared_dict["key"] = "value"
        self.assertEqual(shared_dict["key"], "value")
        
        manager_comm.close()


def simple_worker(name, count):
    """简单的工作函数"""
    for i in range(count):
        print(f"Worker {name}: task {i+1}")
        time.sleep(0.1)
    return f"Worker {name} completed"


class TestProcessManagement(unittest.TestCase):
    """
    进程管理测试类
    """
    
    def test_process_manager_creation(self):
        """测试进程管理器创建"""
        manager = lp.ProcessManager()
        self.assertIsInstance(manager, lp.ProcessManager)
    
    def test_process_creator(self):
        """测试进程创建器"""
        creator = lp.ProcessCreator()
        self.assertIsInstance(creator, lp.ProcessCreator)
    
    def test_process_pool_creation(self):
        """测试进程池创建"""
        pool = lp.create_process_pool(processes=2)
        self.assertIsInstance(pool, lp.ProcessPool)
        
        # 关闭进程池
        pool.close()
        pool.join()


class TestMonitoring(unittest.TestCase):
    """
    监控功能测试类
    """
    
    def test_process_monitor_creation(self):
        """测试进程监控器创建"""
        monitor = lp.create_monitor(monitoring_interval=1.0)
        self.assertIsInstance(monitor, lp.ProcessMonitor)
    
    def test_performance_collector_creation(self):
        """测试性能收集器创建"""
        collector = lp.PerformanceCollector()
        self.assertIsInstance(collector, lp.PerformanceCollector)
    
    def test_resource_manager_creation(self):
        """测试资源管理器创建"""
        resource_manager = lp.ResourceManager()
        self.assertIsInstance(resource_manager, lp.ResourceManager)


def run_tests():
    """
    运行所有测试
    """
    print("开始运行liberprocess库基本功能测试...")
    print("=" * 60)
    
    # 创建测试套件
    test_suite = unittest.TestSuite()
    
    # 添加测试类
    test_classes = [
        TestBasicFunctionality,
        TestProcessManagement,
        TestMonitoring
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # 输出结果
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print("✅ 所有测试通过！")
        print(f"运行了 {result.testsRun} 个测试")
    else:
        print("❌ 部分测试失败")
        print(f"运行了 {result.testsRun} 个测试")
        print(f"失败: {len(result.failures)}")
        print(f"错误: {len(result.errors)}")
        
        if result.failures:
            print("\n失败的测试:")
            for test, traceback in result.failures:
                print(f"- {test}: {traceback}")
        
        if result.errors:
            print("\n错误的测试:")
            for test, traceback in result.errors:
                print(f"- {test}: {traceback}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)