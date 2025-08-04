# -*- coding: utf-8 -*-
"""
liberprocess.testcase - 测试用例包

包含liberprocess库的所有测试用例，包括单元测试、集成测试和性能测试。
"""

__version__ = "1.0.0"
__author__ = "liberprocess Team"
__email__ = "liberprocess@example.com"

# 测试配置
TEST_CONFIG = {
    "timeout": 30,
    "max_processes": 4,
    "test_data_dir": "test_data",
    "coverage_threshold": 80
}

# 导出测试配置
__all__ = ["TEST_CONFIG"]