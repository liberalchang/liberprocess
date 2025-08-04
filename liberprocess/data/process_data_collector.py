# -*- coding: utf-8 -*-
"""
liberprocess.data.process_data_collector - 进程数据收集器

实现获取当前进程实例属性的方法，方便查看和调试。
提供进程属性收集、格式化输出和数据导出功能。
"""

import os
import sys
import time
import psutil
import inspect
import multiprocessing
from typing import Any, Dict, List, Optional, Union, Type
from datetime import datetime
from dataclasses import dataclass, asdict
from pathlib import Path

from ..utils.logger import Logger
from ..utils.validator import DataValidator
from ..utils.serializer import DataSerializer


@dataclass
class ProcessAttribute:
    """进程属性数据类"""
    name: str
    value: Any
    type_name: str
    description: str
    category: str
    timestamp: datetime


@dataclass
class ProcessSnapshot:
    """进程快照数据类"""
    pid: int
    name: str
    status: str
    create_time: float
    cpu_percent: float
    memory_percent: float
    memory_info: Dict[str, int]
    io_counters: Dict[str, int]
    num_threads: int
    num_fds: int
    connections: List[Dict]
    open_files: List[Dict]
    cmdline: List[str]
    cwd: str
    username: str
    environment: Dict[str, str]
    children: List[int]
    parent: Optional[int]
    timestamp: datetime


class ProcessDataCollector:
    """
    进程数据收集器
    
    提供进程属性收集、数据快照和调试信息获取功能。
    支持多种数据格式输出和自定义属性过滤。
    """
    
    def __init__(self, 
                 logger: Optional[Logger] = None,
                 validator: Optional[DataValidator] = None,
                 serializer: Optional[DataSerializer] = None):
        """
        初始化进程数据收集器
        
        Args:
            logger: 日志记录器
            validator: 数据校验器
            serializer: 数据序列化器
        """
        self.logger = logger or Logger().get_logger()
        self.validator = validator or DataValidator()
        self.serializer = serializer or DataSerializer()
        
        # 属性分类
        self.attribute_categories = {
            'basic': ['pid', 'ppid', 'name', 'status', 'create_time'],
            'performance': ['cpu_percent', 'memory_percent', 'memory_info', 'io_counters'],
            'system': ['num_threads', 'num_fds', 'connections', 'open_files'],
            'environment': ['cmdline', 'cwd', 'username', 'environ'],
            'relationships': ['children', 'parent']
        }
        
        self.logger.info("进程数据收集器初始化完成")
        
    def get_process_attributes(self, 
                             pid: Optional[int] = None,
                             categories: Optional[List[str]] = None,
                             include_private: bool = False) -> List[ProcessAttribute]:
        """
        获取进程属性列表
        
        Args:
            pid: 进程ID，默认为当前进程
            categories: 要获取的属性分类列表
            include_private: 是否包含私有属性
            
        Returns:
            List[ProcessAttribute]: 进程属性列表
        """
        try:
            if pid is None:
                pid = os.getpid()
                
            process = psutil.Process(pid)
            attributes = []
            current_time = datetime.now()
            
            # 获取指定分类的属性
            target_categories = categories or list(self.attribute_categories.keys())
            
            for category in target_categories:
                if category not in self.attribute_categories:
                    continue
                    
                for attr_name in self.attribute_categories[category]:
                    try:
                        # 获取属性值
                        if hasattr(process, attr_name):
                            attr_method = getattr(process, attr_name)
                            if callable(attr_method):
                                value = attr_method()
                            else:
                                value = attr_method
                        else:
                            continue
                            
                        # 创建属性对象
                        attribute = ProcessAttribute(
                            name=attr_name,
                            value=value,
                            type_name=type(value).__name__,
                            description=self._get_attribute_description(attr_name),
                            category=category,
                            timestamp=current_time
                        )
                        
                        attributes.append(attribute)
                        
                    except (psutil.AccessDenied, psutil.NoSuchProcess, AttributeError) as e:
                        self.logger.debug(f"获取属性 {attr_name} 失败: {e}")
                        continue
                        
            # 获取自定义属性（如果需要）
            if include_private:
                attributes.extend(self._get_private_attributes(process, current_time))
                
            self.logger.debug(f"收集到 {len(attributes)} 个进程属性")
            return attributes
            
        except Exception as e:
            self.logger.error(f"获取进程属性失败: {e}")
            return []
            
    def get_process_snapshot(self, pid: Optional[int] = None) -> Optional[ProcessSnapshot]:
        """
        获取进程完整快照
        
        Args:
            pid: 进程ID，默认为当前进程
            
        Returns:
            Optional[ProcessSnapshot]: 进程快照，失败则返回None
        """
        try:
            if pid is None:
                pid = os.getpid()
                
            process = psutil.Process(pid)
            current_time = datetime.now()
            
            # 使用oneshot()优化性能
            with process.oneshot():
                # 获取IO计数器
                try:
                    io_counters = process.io_counters()._asdict()
                except (psutil.AccessDenied, AttributeError):
                    io_counters = {'read_bytes': 0, 'write_bytes': 0, 'read_count': 0, 'write_count': 0}
                    
                # 获取文件描述符数量
                try:
                    num_fds = process.num_fds() if hasattr(process, 'num_fds') else 0
                except (psutil.AccessDenied, AttributeError):
                    num_fds = 0
                    
                # 获取连接信息
                try:
                    connections = [conn._asdict() for conn in process.connections()]
                except (psutil.AccessDenied, AttributeError):
                    connections = []
                    
                # 获取打开的文件
                try:
                    open_files = [f._asdict() for f in process.open_files()]
                except (psutil.AccessDenied, AttributeError):
                    open_files = []
                    
                # 获取环境变量
                try:
                    environment = process.environ()
                except (psutil.AccessDenied, AttributeError):
                    environment = {}
                    
                # 获取子进程
                try:
                    children = [child.pid for child in process.children()]
                except (psutil.AccessDenied, AttributeError):
                    children = []
                    
                # 获取父进程
                try:
                    parent = process.ppid()
                except (psutil.AccessDenied, AttributeError):
                    parent = None
                    
                snapshot = ProcessSnapshot(
                    pid=pid,
                    name=process.name(),
                    status=process.status(),
                    create_time=process.create_time(),
                    cpu_percent=process.cpu_percent(),
                    memory_percent=process.memory_percent(),
                    memory_info=process.memory_info()._asdict(),
                    io_counters=io_counters,
                    num_threads=process.num_threads(),
                    num_fds=num_fds,
                    connections=connections,
                    open_files=open_files,
                    cmdline=process.cmdline(),
                    cwd=process.cwd(),
                    username=process.username(),
                    environment=environment,
                    children=children,
                    parent=parent,
                    timestamp=current_time
                )
                
            self.logger.debug(f"获取进程 {pid} 快照成功")
            return snapshot
            
        except Exception as e:
            self.logger.error(f"获取进程快照失败: {e}")
            return None
            
    def get_multiprocessing_process_info(self, process: multiprocessing.Process) -> Dict[str, Any]:
        """
        获取multiprocessing.Process对象的详细信息
        
        Args:
            process: multiprocessing.Process对象
            
        Returns:
            Dict[str, Any]: 进程信息字典
        """
        try:
            info = {
                'name': process.name,
                'pid': process.pid,
                'is_alive': process.is_alive(),
                'daemon': process.daemon,
                'exitcode': process.exitcode,
                'ident': process.ident,
                'authkey': process.authkey.hex() if process.authkey else None,
                'sentinel': process.sentinel
            }
            
            # 获取目标函数信息
            if hasattr(process, '_target') and process._target:
                info['target_function'] = {
                    'name': process._target.__name__ if hasattr(process._target, '__name__') else str(process._target),
                    'module': getattr(process._target, '__module__', None),
                    'doc': getattr(process._target, '__doc__', None)
                }
                
            # 获取参数信息
            if hasattr(process, '_args'):
                info['args'] = process._args
            if hasattr(process, '_kwargs'):
                info['kwargs'] = process._kwargs
                
            # 获取系统级进程信息（如果进程正在运行）
            if process.pid and process.is_alive():
                try:
                    psutil_process = psutil.Process(process.pid)
                    info.update({
                        'cpu_percent': psutil_process.cpu_percent(),
                        'memory_info': psutil_process.memory_info()._asdict(),
                        'memory_percent': psutil_process.memory_percent(),
                        'status': psutil_process.status(),
                        'create_time': psutil_process.create_time(),
                        'num_threads': psutil_process.num_threads()
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
                    
            return info
            
        except Exception as e:
            self.logger.error(f"获取multiprocessing进程信息失败: {e}")
            return {'error': str(e)}
            
    def format_attributes(self, 
                         attributes: List[ProcessAttribute],
                         format_type: str = 'table') -> str:
        """
        格式化属性输出
        
        Args:
            attributes: 属性列表
            format_type: 格式类型 ('table', 'json', 'yaml')
            
        Returns:
            str: 格式化后的字符串
        """
        try:
            if format_type == 'table':
                return self._format_as_table(attributes)
            elif format_type == 'json':
                return self.serializer.serialize([asdict(attr) for attr in attributes], format='json')
            elif format_type == 'yaml':
                return self.serializer.serialize([asdict(attr) for attr in attributes], format='yaml')
            else:
                raise ValueError(f"不支持的格式类型: {format_type}")
                
        except Exception as e:
            self.logger.error(f"格式化属性失败: {e}")
            return str(e)
            
    def export_snapshot(self, 
                       snapshot: ProcessSnapshot,
                       file_path: str,
                       format_type: str = 'json') -> bool:
        """
        导出进程快照到文件
        
        Args:
            snapshot: 进程快照
            file_path: 文件路径
            format_type: 格式类型
            
        Returns:
            bool: 导出是否成功
        """
        try:
            data = asdict(snapshot)
            
            # 处理datetime对象
            data['timestamp'] = data['timestamp'].isoformat()
            
            # 序列化数据
            serialized_data = self.serializer.serialize(data, format=format_type)
            
            # 写入文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(serialized_data)
                
            self.logger.info(f"进程快照已导出到: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"导出进程快照失败: {e}")
            return False
            
    def _get_attribute_description(self, attr_name: str) -> str:
        """
        获取属性描述
        
        Args:
            attr_name: 属性名称
            
        Returns:
            str: 属性描述
        """
        descriptions = {
            'pid': '进程ID',
            'ppid': '父进程ID',
            'name': '进程名称',
            'status': '进程状态',
            'create_time': '创建时间',
            'cpu_percent': 'CPU使用率',
            'memory_percent': '内存使用率',
            'memory_info': '内存信息',
            'io_counters': 'IO计数器',
            'num_threads': '线程数量',
            'num_fds': '文件描述符数量',
            'connections': '网络连接',
            'open_files': '打开的文件',
            'cmdline': '命令行参数',
            'cwd': '当前工作目录',
            'username': '用户名',
            'environ': '环境变量',
            'children': '子进程列表',
            'parent': '父进程'
        }
        
        return descriptions.get(attr_name, '未知属性')
        
    def _get_private_attributes(self, 
                              process: psutil.Process,
                              timestamp: datetime) -> List[ProcessAttribute]:
        """
        获取私有属性
        
        Args:
            process: psutil进程对象
            timestamp: 时间戳
            
        Returns:
            List[ProcessAttribute]: 私有属性列表
        """
        attributes = []
        
        # 获取所有属性
        for attr_name in dir(process):
            if attr_name.startswith('_') and not attr_name.startswith('__'):
                try:
                    value = getattr(process, attr_name)
                    if not callable(value):
                        attribute = ProcessAttribute(
                            name=attr_name,
                            value=value,
                            type_name=type(value).__name__,
                            description=f'私有属性: {attr_name}',
                            category='private',
                            timestamp=timestamp
                        )
                        attributes.append(attribute)
                except:
                    continue
                    
        return attributes
        
    def _format_as_table(self, attributes: List[ProcessAttribute]) -> str:
        """
        将属性格式化为表格
        
        Args:
            attributes: 属性列表
            
        Returns:
            str: 表格字符串
        """
        if not attributes:
            return "没有可显示的属性"
            
        # 计算列宽
        max_name_len = max(len(attr.name) for attr in attributes)
        max_type_len = max(len(attr.type_name) for attr in attributes)
        max_category_len = max(len(attr.category) for attr in attributes)
        
        # 构建表格
        header = f"{'属性名':<{max_name_len}} | {'类型':<{max_type_len}} | {'分类':<{max_category_len}} | 值"
        separator = '-' * len(header)
        
        lines = [header, separator]
        
        for attr in attributes:
            value_str = str(attr.value)
            if len(value_str) > 50:
                value_str = value_str[:47] + '...'
                
            line = f"{attr.name:<{max_name_len}} | {attr.type_name:<{max_type_len}} | {attr.category:<{max_category_len}} | {value_str}"
            lines.append(line)
            
        return '\n'.join(lines)