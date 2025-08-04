# -*- coding: utf-8 -*-
"""
liberprocess.core.process_manager - 进程管理模块

封装multiprocessing.Process的常用方法，提供进程的创建、终止、监控和状态查询功能。
支持进程CPU、内存、IO、子进程和父进程信息的获取。
"""

import os
import sys
import time
import psutil
import multiprocessing
from typing import Any, Dict, List, Optional, Callable, Tuple
from multiprocessing import Process
from threading import Lock

from ..utils.logger import Logger
from ..utils.validator import DataValidator
from .process_creator import ProcessCreator


class ProcessManager:
    """
    进程管理器
    
    提供完整的进程生命周期管理功能，包括创建、启动、停止、监控和状态查询。
    支持进程资源监控和进程树管理。
    """
    
    def __init__(self, logger: Optional[Logger] = None, validator: Optional[DataValidator] = None):
        """
        初始化进程管理器
        
        Args:
            logger: 日志记录器实例
            validator: 数据校验器实例
        """
        self.logger = logger or Logger().get_logger()
        self.validator = validator or DataValidator()
        self.process_creator = ProcessCreator(self.logger, self.validator)
        
        # 进程管理
        self._processes: Dict[str, Process] = {}
        self._process_info: Dict[str, Dict[str, Any]] = {}
        self._lock = Lock()
        
        # 管理器信息
        self.manager_pid = os.getpid()
        self.parent_pid = os.getppid()
        self.start_time = time.time()
        
        self.logger.info(f"进程管理器初始化完成 (Manager PID: {self.manager_pid})")
        
    def create_process(self, 
                      name: str,
                      target: Callable,
                      args: Tuple = (),
                      kwargs: Dict[str, Any] = None,
                      daemon: bool = False,
                      auto_start: bool = False,
                      **process_kwargs) -> bool:
        """
        创建进程
        
        Args:
            name: 进程名称
            target: 目标函数
            args: 位置参数
            kwargs: 关键字参数
            daemon: 是否为守护进程
            auto_start: 是否自动启动
            **process_kwargs: 其他进程参数
            
        Returns:
            bool: 创建是否成功
        """
        with self._lock:
            try:
                # 使用进程创建器创建进程
                process = self.process_creator.create_process(
                    name=name,
                    target=target,
                    args=args,
                    kwargs=kwargs,
                    daemon=daemon,
                    **process_kwargs
                )
                
                # 保存进程信息
                self._processes[name] = process
                self._process_info[name] = {
                    'name': name,
                    'target': target,
                    'args': args,
                    'kwargs': kwargs or {},
                    'daemon': daemon,
                    'created_time': time.time(),
                    'started_time': None,
                    'stopped_time': None,
                    'status': 'created'
                }
                
                # 自动启动
                if auto_start:
                    return self.start_process(name)
                    
                return True
                
            except Exception as e:
                self.logger.error(f"创建进程 '{name}' 失败: {e}")
                return False
                
    def start_process(self, name: str) -> bool:
        """
        启动进程
        
        Args:
            name: 进程名称
            
        Returns:
            bool: 启动是否成功
        """
        with self._lock:
            if name not in self._processes:
                self.logger.error(f"进程 '{name}' 不存在")
                return False
                
            process = self._processes[name]
            
            try:
                if process.is_alive():
                    self.logger.warning(f"进程 '{name}' 已在运行")
                    return True
                    
                process.start()
                
                # 更新进程信息
                self._process_info[name].update({
                    'started_time': time.time(),
                    'status': 'running',
                    'pid': process.pid
                })
                
                self.logger.info(f"进程 '{name}' 启动成功 (PID: {process.pid})")
                return True
                
            except Exception as e:
                self.logger.error(f"启动进程 '{name}' 失败: {e}")
                self._process_info[name]['status'] = 'failed'
                return False
                
    def stop_process(self, name: str, timeout: float = 5.0, force: bool = False) -> bool:
        """
        停止进程
        
        Args:
            name: 进程名称
            timeout: 等待超时时间（秒）
            force: 是否强制终止
            
        Returns:
            bool: 停止是否成功
        """
        with self._lock:
            if name not in self._processes:
                self.logger.error(f"进程 '{name}' 不存在")
                return False
                
            process = self._processes[name]
            
            try:
                if not process.is_alive():
                    self.logger.info(f"进程 '{name}' 已停止")
                    self._process_info[name].update({
                        'stopped_time': time.time(),
                        'status': 'stopped'
                    })
                    return True
                    
                # 优雅停止或强制终止
                if force:
                    process.kill()
                    self.logger.info(f"强制终止进程 '{name}'")
                else:
                    process.terminate()
                    self.logger.info(f"请求终止进程 '{name}'")
                    
                # 等待进程结束
                process.join(timeout=timeout)
                
                # 检查是否成功停止
                if process.is_alive():
                    if not force:
                        # 如果优雅停止失败，尝试强制终止
                        self.logger.warning(f"优雅停止失败，强制终止进程 '{name}'")
                        process.kill()
                        process.join(timeout=2.0)
                        
                    if process.is_alive():
                        self.logger.error(f"无法停止进程 '{name}'")
                        return False
                        
                # 更新进程信息
                self._process_info[name].update({
                    'stopped_time': time.time(),
                    'status': 'stopped',
                    'exitcode': process.exitcode
                })
                
                self.logger.info(f"进程 '{name}' 停止成功 (退出码: {process.exitcode})")
                return True
                
            except Exception as e:
                self.logger.error(f"停止进程 '{name}' 失败: {e}")
                return False
                
    def restart_process(self, name: str, timeout: float = 5.0) -> bool:
        """
        重启进程
        
        Args:
            name: 进程名称
            timeout: 停止超时时间
            
        Returns:
            bool: 重启是否成功
        """
        if not self.stop_process(name, timeout):
            return False
            
        # 重新创建进程（因为Process对象不能重复启动）
        if name in self._process_info:
            info = self._process_info[name]
            return self.create_process(
                name=name,
                target=info['target'],
                args=info['args'],
                kwargs=info['kwargs'],
                daemon=info['daemon'],
                auto_start=True
            )
            
        return False
        
    def is_alive(self, name: str) -> bool:
        """
        检查进程是否存活
        
        Args:
            name: 进程名称
            
        Returns:
            bool: 进程是否存活
        """
        if name not in self._processes:
            return False
            
        return self._processes[name].is_alive()
        
    def get_pid(self, name: str) -> Optional[int]:
        """
        获取进程PID
        
        Args:
            name: 进程名称
            
        Returns:
            Optional[int]: 进程PID，不存在则返回None
        """
        if name not in self._processes:
            return None
            
        return self._processes[name].pid
        
    def get_exitcode(self, name: str) -> Optional[int]:
        """
        获取进程退出码
        
        Args:
            name: 进程名称
            
        Returns:
            Optional[int]: 退出码，进程未结束则返回None
        """
        if name not in self._processes:
            return None
            
        return self._processes[name].exitcode
        
    def join_process(self, name: str, timeout: Optional[float] = None) -> bool:
        """
        等待进程结束
        
        Args:
            name: 进程名称
            timeout: 超时时间（秒）
            
        Returns:
            bool: 是否成功等待
        """
        if name not in self._processes:
            self.logger.error(f"进程 '{name}' 不存在")
            return False
            
        try:
            self._processes[name].join(timeout=timeout)
            return True
        except Exception as e:
            self.logger.error(f"等待进程 '{name}' 失败: {e}")
            return False
            
    def get_process_info(self, name: str) -> Optional[Dict[str, Any]]:
        """
        获取进程详细信息
        
        Args:
            name: 进程名称
            
        Returns:
            Optional[Dict]: 进程信息字典
        """
        if name not in self._processes:
            return None
            
        process = self._processes[name]
        info = self._process_info[name].copy()
        
        # 更新实时信息
        info.update({
            'is_alive': process.is_alive(),
            'pid': process.pid,
            'exitcode': process.exitcode,
            'daemon': process.daemon
        })
        
        # 获取系统级进程信息
        if process.pid and process.is_alive():
            try:
                psutil_process = psutil.Process(process.pid)
                info.update({
                    'cpu_percent': psutil_process.cpu_percent(),
                    'memory_info': psutil_process.memory_info()._asdict(),
                    'memory_percent': psutil_process.memory_percent(),
                    'status': psutil_process.status(),
                    'create_time': psutil_process.create_time(),
                    'num_threads': psutil_process.num_threads(),
                    'cmdline': psutil_process.cmdline()
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
                
        return info
        
    def list_processes(self) -> List[Dict[str, Any]]:
        """
        列出所有进程信息
        
        Returns:
            List[Dict]: 进程信息列表
        """
        return [self.get_process_info(name) for name in self._processes.keys()]
        
    def get_running_processes(self) -> List[str]:
        """
        获取正在运行的进程名称列表
        
        Returns:
            List[str]: 运行中的进程名称列表
        """
        return [name for name, process in self._processes.items() if process.is_alive()]
        
    def get_stopped_processes(self) -> List[str]:
        """
        获取已停止的进程名称列表
        
        Returns:
            List[str]: 已停止的进程名称列表
        """
        return [name for name, process in self._processes.items() if not process.is_alive()]
        
    def stop_all_processes(self, timeout: float = 5.0, force: bool = False) -> Dict[str, bool]:
        """
        停止所有进程
        
        Args:
            timeout: 每个进程的停止超时时间
            force: 是否强制终止
            
        Returns:
            Dict[str, bool]: 每个进程的停止结果
        """
        results = {}
        
        for name in list(self._processes.keys()):
            results[name] = self.stop_process(name, timeout, force)
            
        return results
        
    def cleanup(self) -> None:
        """
        清理所有进程和资源
        """
        self.logger.info("开始清理进程管理器")
        
        # 停止所有进程
        self.stop_all_processes(timeout=3.0, force=True)
        
        # 清理资源
        with self._lock:
            self._processes.clear()
            self._process_info.clear()
            
        # 清理进程创建器
        self.process_creator.cleanup()
        
        self.logger.info("进程管理器清理完成")
        
    def get_manager_info(self) -> Dict[str, Any]:
        """
        获取管理器信息
        
        Returns:
            Dict: 管理器信息
        """
        return {
            'manager_pid': self.manager_pid,
            'parent_pid': self.parent_pid,
            'start_time': self.start_time,
            'uptime': time.time() - self.start_time,
            'total_processes': len(self._processes),
            'running_processes': len(self.get_running_processes()),
            'stopped_processes': len(self.get_stopped_processes())
        }
        
    def get_process_tree(self) -> Dict[str, Any]:
        """
        获取进程树信息
        
        Returns:
            Dict: 进程树信息
        """
        try:
            current_process = psutil.Process(self.manager_pid)
            
            tree = {
                'manager': {
                    'pid': self.manager_pid,
                    'name': current_process.name(),
                    'status': current_process.status(),
                    'create_time': current_process.create_time(),
                    'memory_percent': current_process.memory_percent(),
                    'cpu_percent': current_process.cpu_percent()
                },
                'children': []
            }
            
            # 获取子进程信息
            for name, process in self._processes.items():
                if process.pid and process.is_alive():
                    try:
                        child_process = psutil.Process(process.pid)
                        tree['children'].append({
                            'name': name,
                            'pid': process.pid,
                            'status': child_process.status(),
                            'create_time': child_process.create_time(),
                            'memory_percent': child_process.memory_percent(),
                            'cpu_percent': child_process.cpu_percent()
                        })
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                        
            return tree
            
        except Exception as e:
            self.logger.error(f"获取进程树失败: {e}")
            return {}
            
    def __enter__(self):
        """上下文管理器入口"""
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.cleanup()
        
    def __del__(self):
        """析构函数"""
        try:
            self.cleanup()
        except:
            pass