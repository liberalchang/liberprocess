# -*- coding: utf-8 -*-
"""
liberprocess.monitoring - 进程监控模块

提供进程性能监控、资源使用情况跟踪和系统状态监控功能。
包含进程监控器、性能收集器和资源管理器等组件。
"""

from .process_monitor import ProcessMonitor
from .performance_collector import PerformanceCollector
from .resource_manager import ResourceManager

__all__ = [
    'ProcessMonitor',
    'PerformanceCollector', 
    'ResourceManager'
]

# 模块版本
__version__ = '1.0.0'

# 模块信息
__author__ = 'liberprocess team'
__email__ = 'liberprocess@example.com'
__description__ = 'Process monitoring and performance tracking module'