# -*- coding: utf-8 -*-
"""
liberprocess.testcase.test_unit - 单元测试

对liberprocess库的各个模块进行详细的单元测试。
"""

import os
import sys
import time
import unittest
import tempfile
import multiprocessing
from unittest.mock import Mock, patch, MagicMock

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import liberprocess as lp
except ImportError as e:
    print(f"导入liberprocess失败: {e}")
    sys.exit(1)


# 全局函数，用于测试进程创建（避免pickle问题）
def dummy_target():
    """测试用的虚拟目标函数"""
    time.sleep(0.1)


def long_running_target():
    """长时间运行的测试函数"""
    time.sleep(1.0)


class TestProcessCreator(unittest.TestCase):
    """进程创建器单元测试"""
    
    def setUp(self):
        self.creator = lp.ProcessCreator()
    
    def tearDown(self):
        self.creator.cleanup()
    
    def test_create_process(self):
        """测试进程创建"""
        process = self.creator.create_process(
            name="test_process",
            target=dummy_target
        )
        
        self.assertIsInstance(process, multiprocessing.Process)
        self.assertEqual(process.name, "test_process")
    
    def test_start_process(self):
        """测试进程启动"""
        self.creator.create_process(
            name="test_process",
            target=dummy_target
        )
        
        result = self.creator.start_process("test_process")
        self.assertTrue(result)
        
        # 等待进程完成
        time.sleep(0.2)
    
    def test_stop_process(self):
        """测试进程停止"""
        self.creator.create_process(
            name="test_process",
            target=long_running_target
        )
        
        self.creator.start_process("test_process")
        time.sleep(0.1)  # 让进程启动
        
        result = self.creator.stop_process("test_process")
        self.assertTrue(result)


class TestProcessManager(unittest.TestCase):
    """进程管理器单元测试"""
    
    def setUp(self):
        self.manager = lp.ProcessManager()
    
    def tearDown(self):
        self.manager.cleanup()
    
    def test_create_process(self):
        """测试进程创建"""
        result = self.manager.create_process(
            name="test_process",
            target=dummy_target
        )
        
        self.assertTrue(result)
        process_names = [p['name'] for p in self.manager.list_processes()]
        self.assertIn("test_process", process_names)
    
    def test_process_lifecycle(self):
        """测试进程生命周期"""
        # 创建进程
        self.manager.create_process(
            name="test_process",
            target=dummy_target
        )
        
        # 启动进程
        self.assertTrue(self.manager.start_process("test_process"))
        self.assertTrue(self.manager.is_alive("test_process"))
        
        # 等待进程完成
        time.sleep(0.3)
        self.assertFalse(self.manager.is_alive("test_process"))


class TestQueueCommunication(unittest.TestCase):
    """队列通信单元测试"""
    
    def setUp(self):
        self.queue_comm = lp.QueueCommunication(maxsize=10)
    
    def tearDown(self):
        self.queue_comm.close()
    
    def test_send_receive(self):
        """测试消息发送和接收"""
        test_message = "Hello, Queue!"
        
        # 发送消息
        result = self.queue_comm.send(test_message)
        self.assertTrue(result)
        
        # 接收消息
        received = self.queue_comm.receive()
        self.assertEqual(received, test_message)
    
    def test_batch_operations(self):
        """测试批量操作"""
        messages = ["msg1", "msg2", "msg3"]
        
        # 批量发送
        sent_count = self.queue_comm.send_batch(messages)
        self.assertEqual(sent_count, 3)
        
        # 批量接收
        received = self.queue_comm.receive_batch(3)
        self.assertEqual(received, messages)


class TestPipeCommunication(unittest.TestCase):
    """管道通信单元测试"""
    
    def setUp(self):
        self.pipe_comm = lp.PipeCommunication(duplex=True)
    
    def tearDown(self):
        self.pipe_comm.close()
    
    def test_send_receive(self):
        """测试消息发送和接收"""
        test_data = {"message": "Hello, Pipe!"}
        
        conn1, conn2 = self.pipe_comm.get_connections()
        
        # 发送消息
        result = self.pipe_comm.send(conn1, test_data)
        self.assertTrue(result)
        
        # 接收消息
        received = self.pipe_comm.receive(conn2)
        self.assertEqual(received, test_data)
    
    def test_poll(self):
        """测试轮询功能"""
        conn1, conn2 = self.pipe_comm.get_connections()
        
        # 初始状态下应该没有数据
        self.assertFalse(self.pipe_comm.poll(conn2, timeout=0.1))
        
        # 发送数据后应该能检测到
        self.pipe_comm.send(conn1, "test")
        self.assertTrue(self.pipe_comm.poll(conn2, timeout=0.1))


class TestDataValidator(unittest.TestCase):
    """数据验证器单元测试"""
    
    def setUp(self):
        self.validator = lp.DataValidator()
    
    def test_type_validation(self):
        """测试类型验证"""
        # 测试字符串类型
        self.assertTrue(self.validator.validate("test", {"type": "str"}))
        self.assertFalse(self.validator.validate(123, {"type": "str"}))
        
        # 测试整数类型
        self.assertTrue(self.validator.validate(123, {"type": "int"}))
        self.assertFalse(self.validator.validate("123", {"type": "int"}))
    
    def test_range_validation(self):
        """测试范围验证"""
        # 测试数值范围
        self.assertTrue(self.validator.validate(50, {"range": {"min": 0, "max": 100}}))
        self.assertFalse(self.validator.validate(150, {"range": {"min": 0, "max": 100}}))
        self.assertFalse(self.validator.validate(-10, {"range": {"min": 0, "max": 100}}))
    
    def test_dict_validation(self):
        """测试字典验证"""
        data = {"name": "test", "age": 25}
        schema = {
            "name": {"required": {}, "type": "str"},
            "age": {"required": {}, "type": "int", "range": {"min": 0, "max": 150}}
        }
        
        self.assertTrue(self.validator.validate_dict(data, schema))
        
        # 测试无效数据
        invalid_data = {"name": "test", "age": -5}
        self.assertFalse(self.validator.validate_dict(invalid_data, schema))


class TestDataSerializer(unittest.TestCase):
    """数据序列化器单元测试"""
    
    def setUp(self):
        self.serializer = lp.DataSerializer()
    
    def test_json_serialization(self):
        """测试JSON序列化"""
        test_data = {"name": "test", "value": 123, "items": [1, 2, 3]}
        
        # 序列化
        serialized = self.serializer.serialize(test_data, format="json")
        self.assertIsInstance(serialized, (str, bytes))
        
        # 反序列化
        deserialized = self.serializer.deserialize(serialized, format="json")
        self.assertEqual(deserialized, test_data)
    
    def test_pickle_serialization(self):
        """测试Pickle序列化"""
        test_data = {"name": "test", "value": 123, "items": [1, 2, 3]}
        
        # 序列化
        serialized = self.serializer.serialize(test_data, format="pickle")
        self.assertIsInstance(serialized, bytes)
        
        # 反序列化
        deserialized = self.serializer.deserialize(serialized, format="pickle")
        self.assertEqual(deserialized, test_data)


class TestLogger(unittest.TestCase):
    """日志器单元测试"""
    
    def setUp(self):
        self.logger = lp.Logger(name="test_logger")
    
    def test_logger_creation(self):
        """测试日志器创建"""
        logger_instance = self.logger.get_logger()
        self.assertIsNotNone(logger_instance)
        self.assertEqual(logger_instance.name, "test_logger")
    
    def test_log_levels(self):
        """测试日志级别"""
        logger_instance = self.logger.get_logger()
        
        # 测试不同级别的日志记录
        with patch('logging.Logger.info') as mock_info:
            logger_instance.info("Test info message")
            mock_info.assert_called_once_with("Test info message")
        
        with patch('logging.Logger.error') as mock_error:
            logger_instance.error("Test error message")
            mock_error.assert_called_once_with("Test error message")


def run_unit_tests():
    """运行所有单元测试"""
    print("\n" + "="*60)
    print("🧪 运行liberprocess单元测试")
    print("="*60)
    
    # 创建测试套件
    test_classes = [
        TestProcessCreator,
        TestProcessManager,
        TestQueueCommunication,
        TestPipeCommunication,
        TestDataValidator,
        TestDataSerializer,
        TestLogger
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
        print("✅ 所有单元测试通过")
    else:
        print("❌ 部分单元测试失败")
    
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
            lines = traceback.split('\n')
            print(f"- {test}: {lines[-2].strip()}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_unit_tests()
    sys.exit(0 if success else 1)