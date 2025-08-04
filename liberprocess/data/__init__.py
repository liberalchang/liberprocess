# -*- coding: utf-8 -*-
"""
liberprocess.data - 数据获取模块

提供进程数据获取、进程树管理和进程属性查看功能。
包含进程信息收集器、进程树构建器和数据导出器等组件。
"""

from .process_data_collector import ProcessDataCollector
from .process_tree_builder import ProcessTreeBuilder
from .data_exporter import DataExporter

__all__ = [
    'ProcessDataCollector',
    'ProcessTreeBuilder',
    'DataExporter'
]

# 模块版本
__version__ = '1.0.0'

# 模块信息
__author__ = 'liberprocess team'
__email__ = 'liberprocess@example.com'
__description__ = 'Process data collection and management module'