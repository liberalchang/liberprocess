#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试配置文件

定义测试运行的各种配置参数，包括：
1. 测试环境配置
2. 性能测试参数
3. 超时设置
4. 资源限制
5. 日志配置
6. 测试数据配置
"""

import os
import multiprocessing
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List, Any, Optional


# ============================================================================
# 基础配置
# ============================================================================

@dataclass
class TestConfig:
    """测试配置类"""
    
    # 基础设置
    test_timeout: int = 300  # 单个测试模块超时时间（秒）
    process_timeout: int = 30  # 单个进程操作超时时间（秒）
    max_workers: int = None  # 最大工作进程数
    
    # 性能测试配置
    performance_iterations: int = 100  # 性能测试迭代次数
    benchmark_duration: int = 10  # 基准测试持续时间（秒）
    load_test_processes: int = 50  # 负载测试进程数
    
    # 内存和资源限制
    max_memory_mb: int = 1024  # 最大内存使用（MB）
    max_cpu_percent: float = 80.0  # 最大CPU使用率
    
    # 通信测试配置
    message_sizes: List[int] = None  # 消息大小列表（字节）
    queue_sizes: List[int] = None  # 队列大小列表
    
    # 数据测试配置
    test_data_sizes: List[int] = None  # 测试数据大小列表
    compression_levels: List[int] = None  # 压缩级别列表
    
    # 错误测试配置
    error_injection_rate: float = 0.1  # 错误注入率
    retry_attempts: int = 3  # 重试次数
    
    # 兼容性测试配置
    test_start_methods: List[str] = None  # 测试的启动方法
    
    # 日志配置
    log_level: str = "INFO"  # 日志级别
    log_to_file: bool = True  # 是否记录到文件
    log_file_prefix: str = "test_"  # 日志文件前缀
    
    # 报告配置
    generate_html_report: bool = True  # 生成HTML报告
    generate_json_report: bool = True  # 生成JSON报告
    save_detailed_logs: bool = True  # 保存详细日志
    
    def __post_init__(self):
        """初始化后处理"""
        if self.max_workers is None:
            self.max_workers = min(multiprocessing.cpu_count(), 8)
        
        if self.message_sizes is None:
            self.message_sizes = [1, 100, 1024, 10240, 102400]  # 1B到100KB
        
        if self.queue_sizes is None:
            self.queue_sizes = [10, 100, 1000]
        
        if self.test_data_sizes is None:
            self.test_data_sizes = [100, 1000, 10000, 100000]  # 数据项数量
        
        if self.compression_levels is None:
            self.compression_levels = [1, 6, 9]  # 压缩级别
        
        if self.test_start_methods is None:
            available_methods = multiprocessing.get_all_start_methods()
            self.test_start_methods = available_methods


# ============================================================================
# 环境配置
# ============================================================================

class EnvironmentConfig:
    """环境配置类"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.test_dir = Path(__file__).parent
        self.temp_dir = self.test_dir / "temp"
        self.log_dir = self.test_dir / "logs"
        self.report_dir = self.test_dir / "reports"
        
        # 创建必要的目录
        self.temp_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)
        self.report_dir.mkdir(exist_ok=True)
    
    def get_temp_file(self, name: str) -> Path:
        """获取临时文件路径"""
        return self.temp_dir / name
    
    def get_log_file(self, name: str) -> Path:
        """获取日志文件路径"""
        return self.log_dir / name
    
    def get_report_file(self, name: str) -> Path:
        """获取报告文件路径"""
        return self.report_dir / name
    
    def cleanup_temp_files(self):
        """清理临时文件"""
        import shutil
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
            self.temp_dir.mkdir(exist_ok=True)


# ============================================================================
# 测试数据配置
# ============================================================================

class TestDataConfig:
    """测试数据配置类"""
    
    # 基础测试数据
    SIMPLE_MESSAGES = [
        "Hello, World!",
        "测试消息",
        "This is a test message with some length",
        "包含中文的测试消息，用于验证编码处理"
    ]
    
    # 复杂数据结构
    COMPLEX_DATA = {
        "string": "test string",
        "integer": 42,
        "float": 3.14159,
        "boolean": True,
        "list": [1, 2, 3, "four", 5.0],
        "dict": {
            "nested": "value",
            "number": 123,
            "array": ["a", "b", "c"]
        },
        "tuple": (1, "two", 3.0),
        "none": None
    }
    
    # 大数据测试
    @staticmethod
    def generate_large_data(size_mb: float) -> bytes:
        """生成指定大小的测试数据"""
        size_bytes = int(size_mb * 1024 * 1024)
        return b"x" * size_bytes
    
    @staticmethod
    def generate_structured_data(count: int) -> List[Dict[str, Any]]:
        """生成结构化测试数据"""
        import random
        import string
        
        data = []
        for i in range(count):
            item = {
                "id": i,
                "name": "".join(random.choices(string.ascii_letters, k=10)),
                "value": random.randint(1, 1000),
                "score": random.uniform(0, 100),
                "active": random.choice([True, False]),
                "tags": [f"tag_{j}" for j in range(random.randint(1, 5))],
                "metadata": {
                    "created": f"2024-01-{random.randint(1, 28):02d}",
                    "category": random.choice(["A", "B", "C"]),
                    "priority": random.randint(1, 10)
                }
            }
            data.append(item)
        
        return data
    
    # 错误测试数据
    ERROR_DATA = [
        None,
        "",
        [],
        {},
        float('inf'),
        float('nan'),
        object(),  # 不可序列化对象
    ]


# ============================================================================
# 性能基准配置
# ============================================================================

class PerformanceBenchmarks:
    """性能基准配置类"""
    
    # 进程创建基准
    PROCESS_CREATION_BENCHMARKS = {
        "min_processes_per_second": 10,  # 最小进程创建速度
        "max_creation_time_ms": 100,  # 最大创建时间
        "max_startup_time_ms": 500,  # 最大启动时间
    }
    
    # 通信性能基准
    COMMUNICATION_BENCHMARKS = {
        "min_messages_per_second": 1000,  # 最小消息传输速度
        "max_latency_ms": 10,  # 最大延迟
        "min_throughput_mbps": 10,  # 最小吞吐量（MB/s）
    }
    
    # 内存使用基准
    MEMORY_BENCHMARKS = {
        "max_memory_overhead_mb": 50,  # 最大内存开销
        "max_memory_growth_rate": 0.1,  # 最大内存增长率
        "max_memory_fragmentation": 0.2,  # 最大内存碎片率
    }
    
    # CPU使用基准
    CPU_BENCHMARKS = {
        "max_cpu_overhead_percent": 5,  # 最大CPU开销
        "max_idle_cpu_usage": 1,  # 最大空闲CPU使用
        "min_cpu_efficiency": 0.8,  # 最小CPU效率
    }


# ============================================================================
# 全局配置实例
# ============================================================================

# 默认测试配置
DEFAULT_CONFIG = TestConfig()

# 快速测试配置（用于开发和调试）
QUICK_CONFIG = TestConfig(
    test_timeout=60,
    process_timeout=10,
    performance_iterations=10,
    benchmark_duration=2,
    load_test_processes=10,
    message_sizes=[100, 1024],
    test_data_sizes=[100, 1000],
    log_level="DEBUG"
)

# 完整测试配置（用于CI/CD）
FULL_CONFIG = TestConfig(
    test_timeout=600,
    process_timeout=60,
    performance_iterations=1000,
    benchmark_duration=30,
    load_test_processes=100,
    message_sizes=[1, 100, 1024, 10240, 102400, 1048576],
    test_data_sizes=[100, 1000, 10000, 100000, 1000000],
    compression_levels=[1, 3, 6, 9],
    log_level="INFO"
)

# 压力测试配置
STRESS_CONFIG = TestConfig(
    test_timeout=1800,  # 30分钟
    process_timeout=120,
    performance_iterations=10000,
    benchmark_duration=60,
    load_test_processes=500,
    max_memory_mb=2048,
    max_cpu_percent=95.0,
    log_level="WARNING"
)

# 环境配置实例
ENV_CONFIG = EnvironmentConfig()

# 测试数据配置实例
DATA_CONFIG = TestDataConfig()

# 性能基准实例
BENCHMARKS = PerformanceBenchmarks()


# ============================================================================
# 配置工具函数
# ============================================================================

def get_config(config_name: str = "default") -> TestConfig:
    """获取指定的配置"""
    configs = {
        "default": DEFAULT_CONFIG,
        "quick": QUICK_CONFIG,
        "full": FULL_CONFIG,
        "stress": STRESS_CONFIG
    }
    
    return configs.get(config_name, DEFAULT_CONFIG)


def get_config_from_env() -> TestConfig:
    """从环境变量获取配置"""
    config = TestConfig()
    
    # 从环境变量读取配置
    if "TEST_TIMEOUT" in os.environ:
        config.test_timeout = int(os.environ["TEST_TIMEOUT"])
    
    if "PROCESS_TIMEOUT" in os.environ:
        config.process_timeout = int(os.environ["PROCESS_TIMEOUT"])
    
    if "MAX_WORKERS" in os.environ:
        config.max_workers = int(os.environ["MAX_WORKERS"])
    
    if "PERFORMANCE_ITERATIONS" in os.environ:
        config.performance_iterations = int(os.environ["PERFORMANCE_ITERATIONS"])
    
    if "LOG_LEVEL" in os.environ:
        config.log_level = os.environ["LOG_LEVEL"]
    
    return config


def validate_config(config: TestConfig) -> bool:
    """验证配置的有效性"""
    try:
        # 检查基本参数
        assert config.test_timeout > 0, "测试超时时间必须大于0"
        assert config.process_timeout > 0, "进程超时时间必须大于0"
        assert config.max_workers > 0, "最大工作进程数必须大于0"
        
        # 检查性能参数
        assert config.performance_iterations > 0, "性能测试迭代次数必须大于0"
        assert config.benchmark_duration > 0, "基准测试持续时间必须大于0"
        
        # 检查资源限制
        assert config.max_memory_mb > 0, "最大内存限制必须大于0"
        assert 0 < config.max_cpu_percent <= 100, "CPU使用率必须在0-100之间"
        
        # 检查列表参数
        assert len(config.message_sizes) > 0, "消息大小列表不能为空"
        assert len(config.test_data_sizes) > 0, "测试数据大小列表不能为空"
        
        # 检查日志级别
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        assert config.log_level in valid_levels, f"日志级别必须是 {valid_levels} 之一"
        
        return True
    
    except AssertionError as e:
        print(f"配置验证失败: {e}")
        return False
    except Exception as e:
        print(f"配置验证时发生异常: {e}")
        return False


def print_config(config: TestConfig):
    """打印配置信息"""
    print("测试配置:")
    print(f"  测试超时: {config.test_timeout}s")
    print(f"  进程超时: {config.process_timeout}s")
    print(f"  最大工作进程: {config.max_workers}")
    print(f"  性能测试迭代: {config.performance_iterations}")
    print(f"  基准测试时长: {config.benchmark_duration}s")
    print(f"  负载测试进程: {config.load_test_processes}")
    print(f"  最大内存: {config.max_memory_mb}MB")
    print(f"  最大CPU: {config.max_cpu_percent}%")
    print(f"  消息大小: {config.message_sizes}")
    print(f"  数据大小: {config.test_data_sizes}")
    print(f"  日志级别: {config.log_level}")
    print(f"  生成HTML报告: {config.generate_html_report}")
    print(f"  生成JSON报告: {config.generate_json_report}")


if __name__ == "__main__":
    # 测试配置
    print("默认配置:")
    print_config(DEFAULT_CONFIG)
    print(f"\n配置验证: {validate_config(DEFAULT_CONFIG)}")
    
    print("\n快速配置:")
    print_config(QUICK_CONFIG)
    print(f"\n配置验证: {validate_config(QUICK_CONFIG)}")
    
    print("\n环境配置:")
    print(f"  项目根目录: {ENV_CONFIG.project_root}")
    print(f"  测试目录: {ENV_CONFIG.test_dir}")
    print(f"  临时目录: {ENV_CONFIG.temp_dir}")
    print(f"  日志目录: {ENV_CONFIG.log_dir}")
    print(f"  报告目录: {ENV_CONFIG.report_dir}")