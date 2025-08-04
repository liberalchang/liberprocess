# -*- coding: utf-8 -*-
"""
liberprocess.core.process_creator - 通用进程创建类

提供基于multiprocessing.Process和multiprocessing.popen的进程创建功能。
支持自定义目标函数、参数传递和进程配置。
"""

import os
import sys
import time
import multiprocessing
from typing import Any, Callable, Dict, List, Optional, Tuple, Union
from multiprocessing import Process

# 平台特定的导入
try:
    from multiprocessing.popen_spawn_win32 import Popen as WindowsPopen
except ImportError:
    WindowsPopen = None

try:
    from multiprocessing.popen_fork import Popen as UnixPopen
except (ImportError, AttributeError):
    UnixPopen = None

from ..utils.logger import Logger
from ..utils.validator import DataValidator


class ProcessCreator:
    """
    基于multiprocessing.Process的通用进程创建类
    
    提供进程创建、启动、停止和状态监控等功能。
    支持自定义目标函数、参数传递和进程配置。
    """
    
    def __init__(self, logger: Optional[Logger] = None, validator: Optional[DataValidator] = None):
        """
        初始化进程创建器
        
        Args:
            logger: 日志记录器实例
            validator: 数据校验器实例
        """
        self.logger = logger or Logger().get_logger()
        self.validator = validator or DataValidator()
        self._processes: Dict[str, Process] = {}
        self._process_configs: Dict[str, Dict[str, Any]] = {}
        
    def create_process(self, 
                      name: str,
                      target: Callable,
                      args: Tuple = (),
                      kwargs: Dict[str, Any] = None,
                      daemon: bool = False,
                      **process_kwargs) -> Process:
        """
        创建新进程
        
        Args:
            name: 进程名称
            target: 目标函数
            args: 位置参数
            kwargs: 关键字参数
            daemon: 是否为守护进程
            **process_kwargs: 其他进程参数
            
        Returns:
            Process: 创建的进程对象
            
        Raises:
            ValueError: 参数验证失败
            RuntimeError: 进程创建失败
        """
        # 参数校验
        validation_schema = {
            'name': {'type': 'str', 'required': {}, 'length': {'min': 1}},
            'target': {'type': 'callable', 'required': {}},
            'daemon': {'type': 'bool', 'required': {}}
        }
        
        params = {
            'name': name,
            'target': target,
            'daemon': daemon
        }
        
        if not self.validator.validate_dict(params, validation_schema):
            raise ValueError(f"参数验证失败: {self.validator.get_errors()}")
            
        # 检查进程名称是否已存在
        if name in self._processes:
            raise ValueError(f"进程名称 '{name}' 已存在")
            
        try:
            # 创建进程
            kwargs = kwargs or {}
            process = Process(
                target=target,
                name=name,
                args=args,
                kwargs=kwargs,
                daemon=daemon,
                **process_kwargs
            )
            
            # 保存进程和配置信息
            self._processes[name] = process
            self._process_configs[name] = {
                'target': target,
                'args': args,
                'kwargs': kwargs,
                'daemon': daemon,
                'created_time': time.time(),
                **process_kwargs
            }
            
            self.logger.info(f"进程 '{name}' 创建成功")
            return process
            
        except Exception as e:
            self.logger.error(f"创建进程 '{name}' 失败: {e}")
            raise RuntimeError(f"进程创建失败: {e}")
            
    def start_process(self, name: str) -> bool:
        """
        启动指定进程
        
        Args:
            name: 进程名称
            
        Returns:
            bool: 启动是否成功
        """
        if name not in self._processes:
            self.logger.error(f"进程 '{name}' 不存在")
            return False
            
        process = self._processes[name]
        
        try:
            if process.is_alive():
                self.logger.warning(f"进程 '{name}' 已在运行")
                return True
                
            process.start()
            self.logger.info(f"进程 '{name}' 启动成功 (PID: {process.pid})")
            return True
            
        except Exception as e:
            self.logger.error(f"启动进程 '{name}' 失败: {e}")
            return False
            
    def stop_process(self, name: str, timeout: float = 5.0) -> bool:
        """
        停止指定进程
        
        Args:
            name: 进程名称
            timeout: 等待超时时间（秒）
            
        Returns:
            bool: 停止是否成功
        """
        if name not in self._processes:
            self.logger.error(f"进程 '{name}' 不存在")
            return False
            
        process = self._processes[name]
        
        try:
            if not process.is_alive():
                self.logger.info(f"进程 '{name}' 已停止")
                return True
                
            # 优雅停止
            process.terminate()
            process.join(timeout=timeout)
            
            # 如果仍在运行，强制杀死
            if process.is_alive():
                self.logger.warning(f"强制杀死进程 '{name}'")
                process.kill()
                process.join(timeout=2.0)
                
            if not process.is_alive():
                self.logger.info(f"进程 '{name}' 停止成功")
                return True
            else:
                self.logger.error(f"无法停止进程 '{name}'")
                return False
                
        except Exception as e:
            self.logger.error(f"停止进程 '{name}' 失败: {e}")
            return False
            
    def get_process(self, name: str) -> Optional[Process]:
        """
        获取指定进程对象
        
        Args:
            name: 进程名称
            
        Returns:
            Optional[Process]: 进程对象，不存在则返回None
        """
        return self._processes.get(name)
        
    def get_process_info(self, name: str) -> Optional[Dict[str, Any]]:
        """
        获取进程信息
        
        Args:
            name: 进程名称
            
        Returns:
            Optional[Dict]: 进程信息字典
        """
        if name not in self._processes:
            return None
            
        process = self._processes[name]
        config = self._process_configs[name]
        
        return {
            'name': process.name,
            'pid': process.pid,
            'is_alive': process.is_alive(),
            'daemon': process.daemon,
            'exitcode': process.exitcode,
            'created_time': config['created_time'],
            'target': config['target'].__name__ if hasattr(config['target'], '__name__') else str(config['target']),
            'args': config['args'],
            'kwargs': config['kwargs']
        }
        
    def list_processes(self) -> List[Dict[str, Any]]:
        """
        列出所有进程信息
        
        Returns:
            List[Dict]: 进程信息列表
        """
        return [self.get_process_info(name) for name in self._processes.keys()]
        
    def cleanup(self) -> None:
        """
        清理所有进程
        """
        for name in list(self._processes.keys()):
            self.stop_process(name)
            
        self._processes.clear()
        self._process_configs.clear()
        self.logger.info("所有进程已清理")


class PopenProcessCreator:
    """
    基于multiprocessing.popen的底层进程创建类
    
    提供更底层的进程控制功能，适用于需要精细控制进程行为的场景。
    """
    
    def __init__(self, logger: Optional[Logger] = None):
        """
        初始化Popen进程创建器
        
        Args:
            logger: 日志记录器实例
        """
        self.logger = logger or Logger().get_logger()
        self._popen_processes: Dict[str, Union[WindowsPopen, UnixPopen]] = {}
        
    def create_popen_process(self, 
                           name: str,
                           cmd: List[str],
                           cwd: Optional[str] = None,
                           env: Optional[Dict[str, str]] = None) -> Union[WindowsPopen, UnixPopen]:
        """
        创建Popen进程
        
        Args:
            name: 进程名称
            cmd: 命令列表
            cwd: 工作目录
            env: 环境变量
            
        Returns:
            Popen进程对象
            
        Raises:
            ValueError: 参数错误
            RuntimeError: 创建失败
        """
        if name in self._popen_processes:
            raise ValueError(f"Popen进程 '{name}' 已存在")
            
        try:
            # 根据平台选择合适的Popen类
            if sys.platform == 'win32':
                if WindowsPopen is not None:
                    popen_class = WindowsPopen
                else:
                    raise RuntimeError("Windows Popen类不可用")
            else:
                if UnixPopen is not None:
                    popen_class = UnixPopen
                else:
                    raise RuntimeError("Unix Popen类不可用")
                
            # 创建进程
            popen_process = popen_class(
                cmd,
                cwd=cwd,
                env=env or os.environ.copy()
            )
            
            self._popen_processes[name] = popen_process
            self.logger.info(f"Popen进程 '{name}' 创建成功 (PID: {popen_process.pid})")
            
            return popen_process
            
        except Exception as e:
            self.logger.error(f"创建Popen进程 '{name}' 失败: {e}")
            raise RuntimeError(f"Popen进程创建失败: {e}")
            
    def get_popen_process(self, name: str) -> Optional[Union[WindowsPopen, UnixPopen]]:
        """
        获取Popen进程对象
        
        Args:
            name: 进程名称
            
        Returns:
            Popen进程对象或None
        """
        return self._popen_processes.get(name)
        
    def terminate_popen_process(self, name: str) -> bool:
        """
        终止Popen进程
        
        Args:
            name: 进程名称
            
        Returns:
            bool: 是否成功
        """
        if name not in self._popen_processes:
            self.logger.error(f"Popen进程 '{name}' 不存在")
            return False
            
        try:
            popen_process = self._popen_processes[name]
            popen_process.terminate()
            self.logger.info(f"Popen进程 '{name}' 终止成功")
            return True
            
        except Exception as e:
            self.logger.error(f"终止Popen进程 '{name}' 失败: {e}")
            return False
            
    def cleanup_popen_processes(self) -> None:
        """
        清理所有Popen进程
        """
        for name in list(self._popen_processes.keys()):
            self.terminate_popen_process(name)
            
        self._popen_processes.clear()
        self.logger.info("所有Popen进程已清理")