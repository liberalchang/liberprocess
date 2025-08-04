#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
liberprocess库使用示例

这个文件演示了liberprocess库的主要功能和用法。
"""

import time
import os
import sys
from datetime import datetime

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import liberprocess as lp


def worker_function(worker_id, task_count, delay=1):
    """
    示例工作函数
    
    Args:
        worker_id: 工作进程ID
        task_count: 任务数量
        delay: 每个任务的延迟时间
    """
    print(f"Worker {worker_id} started with PID: {os.getpid()}")
    
    for i in range(task_count):
        print(f"Worker {worker_id} processing task {i+1}/{task_count}")
        time.sleep(delay)
        
    print(f"Worker {worker_id} completed all tasks")
    return f"Worker {worker_id} finished {task_count} tasks"


def cpu_intensive_task(n):
    """
    CPU密集型任务示例
    
    Args:
        n: 计算范围
    """
    result = 0
    for i in range(n):
        result += i ** 2
    return result


def demonstrate_basic_process_management():
    """
    演示基本进程管理功能
    """
    print("\n=== 基本进程管理演示 ===")
    
    # 创建进程管理器
    manager = lp.ProcessManager(name="DemoManager")
    
    # 创建进程
    manager.create_process(
        target=worker_function,
        args=("demo", 3, 0.5),
        name="DemoWorker"
    )
    
    print("启动进程...")
    manager.start()
    
    print("等待进程完成...")
    manager.join()
    
    print(f"进程状态: {manager.get_status()}")
    print("基本进程管理演示完成")


def demonstrate_process_pool():
    """
    演示进程池功能
    """
    print("\n=== 进程池演示 ===")
    
    # 创建进程池
    pool = lp.ProcessPool(processes=2)
    
    print("提交任务到进程池...")
    results = []
    
    # 提交多个任务
    for i in range(4):
        result = pool.apply_async(
            cpu_intensive_task,
            args=(10000 * (i + 1),)
        )
        results.append(result)
    
    # 获取结果
    print("获取任务结果:")
    for i, result in enumerate(results):
        value = result.get(timeout=10)
        print(f"Task {i+1} result: {value}")
    
    # 关闭进程池
    pool.close()
    pool.join()
    
    print("进程池演示完成")


def demonstrate_communication():
    """
    演示进程间通信功能
    """
    print("\n=== 进程间通信演示 ===")
    
    # 队列通信
    print("队列通信:")
    queue_comm = lp.create_queue_comm(maxsize=10)
    
    # 发送消息
    messages = ["Hello", "World", "from", "liberprocess"]
    for msg in messages:
        queue_comm.put(msg)
        print(f"Sent: {msg}")
    
    # 接收消息
    print("Received messages:")
    while not queue_comm.empty():
        msg = queue_comm.get()
        print(f"Received: {msg}")
    
    # 管道通信
    print("\n管道通信:")
    pipe_comm = lp.create_pipe_comm(duplex=True)
    
    # 发送和接收数据
    test_data = {"timestamp": datetime.now().isoformat(), "data": [1, 2, 3, 4, 5]}
    pipe_comm.send(test_data)
    print(f"Sent: {test_data}")
    
    received_data = pipe_comm.recv()
    print(f"Received: {received_data}")
    
    pipe_comm.close()
    
    print("进程间通信演示完成")


def demonstrate_monitoring():
    """
    演示监控功能
    """
    print("\n=== 监控功能演示 ===")
    
    # 获取系统信息
    print("系统信息:")
    system_info = lp.get_system_info()
    print(f"操作系统: {system_info.get('platform', {}).get('system', 'Unknown')}")
    print(f"CPU核心数: {system_info.get('cpu', {}).get('count', 'Unknown')}")
    print(f"内存总量: {system_info.get('memory', {}).get('virtual', {}).get('total', 'Unknown')} bytes")
    
    # 获取当前进程信息
    print("\n当前进程信息:")
    process_info = lp.get_process_info()
    print(f"进程ID: {process_info.get('pid', 'Unknown')}")
    print(f"进程名称: {process_info.get('name', 'Unknown')}")
    print(f"CPU使用率: {process_info.get('cpu_percent', 'Unknown')}%")
    print(f"内存使用: {process_info.get('memory_info', {}).get('rss', 'Unknown')} bytes")
    
    print("监控功能演示完成")


def demonstrate_logging():
    """
    演示日志记录功能
    """
    print("\n=== 日志记录演示 ===")
    
    # 创建日志记录器
    logger = lp.create_logger(
        name="DemoLogger",
        level="INFO",
        console_output=True,
        file_output=False  # 不输出到文件，避免创建文件
    )
    
    # 记录不同级别的日志
    logger.debug("这是调试信息")
    logger.info("应用程序启动")
    logger.warning("这是一个警告")
    logger.error("这是一个错误")
    
    # 记录带上下文的日志
    logger.log_with_context(
        "INFO",
        "处理用户请求",
        {"user_id": 12345, "action": "login", "timestamp": datetime.now().isoformat()}
    )
    
    print("日志记录演示完成")


def demonstrate_data_validation():
    """
    演示数据验证功能
    """
    print("\n=== 数据验证演示 ===")
    
    # 创建数据验证器
    validator = lp.DataValidator()
    
    # 定义验证规则
    rules = {
        "name": {"required": True, "type": str, "min_length": 2},
        "age": {"required": True, "type": int, "min_value": 0, "max_value": 150},
        "email": {"required": False, "type": str, "pattern": "email"},
        "score": {"required": True, "type": float, "min_value": 0.0, "max_value": 100.0}
    }
    
    # 测试有效数据
    valid_data = {
        "name": "张三",
        "age": 25,
        "email": "zhangsan@example.com",
        "score": 85.5
    }
    
    is_valid, errors = validator.validate(valid_data, rules)
    print(f"有效数据验证结果: {is_valid}")
    if errors:
        print(f"错误: {errors}")
    
    # 测试无效数据
    invalid_data = {
        "name": "李",  # 太短
        "age": 200,   # 超出范围
        "email": "invalid-email",  # 无效邮箱
        "score": 150.0  # 超出范围
    }
    
    is_valid, errors = validator.validate(invalid_data, rules)
    print(f"\n无效数据验证结果: {is_valid}")
    if errors:
        print(f"错误: {errors}")
    
    print("数据验证演示完成")


def demonstrate_serialization():
    """
    演示数据序列化功能
    """
    print("\n=== 数据序列化演示 ===")
    
    # 创建序列化器
    serializer = lp.DataSerializer()
    
    # 测试数据
    test_data = {
        "name": "测试数据",
        "numbers": [1, 2, 3, 4, 5],
        "timestamp": datetime.now(),
        "nested": {
            "key1": "value1",
            "key2": ["a", "b", "c"]
        }
    }
    
    print(f"原始数据: {test_data}")
    
    # JSON序列化
    json_data = serializer.serialize(test_data, format="json")
    print(f"\nJSON序列化长度: {len(json_data)} 字符")
    
    # 反序列化
    deserialized = serializer.deserialize(json_data, format="json")
    print(f"反序列化成功: {deserialized['name']}")
    
    # 压缩序列化
    compressed = serializer.serialize_compressed(test_data, format="json", compression="gzip")
    print(f"压缩后长度: {len(compressed)} 字节")
    
    # 解压缩反序列化
    decompressed = serializer.deserialize_compressed(compressed, format="json", compression="gzip")
    print(f"解压缩成功: {decompressed['name']}")
    
    print("数据序列化演示完成")


def demonstrate_configuration():
    """
    演示配置管理功能
    """
    print("\n=== 配置管理演示 ===")
    
    # 获取当前配置
    config = lp.Config.get_config()
    print("当前配置:")
    for key, value in config.items():
        print(f"  {key}: {value}")
    
    # 修改配置
    print("\n修改配置...")
    lp.Config.set_debug_mode(True)
    lp.Config.set_default_log_level("DEBUG")
    
    # 获取修改后的配置
    updated_config = lp.Config.get_config()
    print("修改后的配置:")
    for key, value in updated_config.items():
        print(f"  {key}: {value}")
    
    print("配置管理演示完成")


def main():
    """
    主函数 - 运行所有演示
    """
    print("liberprocess库功能演示")
    print("=" * 50)
    
    try:
        # 基本功能演示
        demonstrate_basic_process_management()
        demonstrate_process_pool()
        demonstrate_communication()
        demonstrate_monitoring()
        demonstrate_logging()
        demonstrate_data_validation()
        demonstrate_serialization()
        demonstrate_configuration()
        
        print("\n=" * 50)
        print("所有演示完成！")
        print("\nliberprocess库提供了强大的进程管理功能，")
        print("包括进程创建、通信、监控、日志记录等。")
        print("更多详细信息请参考README.md文档。")
        
    except Exception as e:
        print(f"\n演示过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()