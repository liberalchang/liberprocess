# -*- coding: utf-8 -*-
"""
liberprocess.monitoring.process_monitor - 进程监控器

实现进程状态监控、性能跟踪和异常检测功能。
提供实时监控、历史数据记录和告警机制。
"""

import time
import threading
import psutil
import multiprocessing
from typing import Dict, List, Optional, Callable, Any, Union
from threading import Lock, Event
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import deque

from ..utils.logger import Logger
from ..utils.validator import DataValidator


@dataclass
class ProcessInfo:
    """进程信息数据类"""
    pid: int
    name: str
    status: str
    cpu_percent: float
    memory_percent: float
    memory_info: Dict[str, int]
    create_time: float
    num_threads: int
    num_fds: int
    connections: List[Dict]
    cmdline: List[str]
    cwd: str
    username: str
    timestamp: datetime


@dataclass
class MonitoringRule:
    """监控规则数据类"""
    name: str
    condition: Callable[[ProcessInfo], bool]
    action: Callable[[ProcessInfo], None]
    enabled: bool = True
    trigger_count: int = 0
    last_triggered: Optional[datetime] = None


class ProcessMonitor:
    """
    进程监控器
    
    提供进程状态监控、性能跟踪和异常检测功能。
    支持实时监控、历史数据记录和自定义告警规则。
    """
    
    def __init__(self, 
                 logger: Optional[Logger] = None,
                 validator: Optional[DataValidator] = None,
                 history_size: int = 1000,
                 monitoring_interval: float = 1.0):
        """
        初始化进程监控器
        
        Args:
            logger: 日志记录器
            validator: 数据校验器
            history_size: 历史数据保存数量
            monitoring_interval: 监控间隔（秒）
        """
        self.logger = logger or Logger().get_logger()
        self.validator = validator or DataValidator()
        self.history_size = history_size
        self.monitoring_interval = monitoring_interval
        
        # 监控状态
        self._is_monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_event = Event()
        self._lock = Lock()
        
        # 被监控的进程
        self._monitored_processes: Dict[int, psutil.Process] = {}
        self._process_names: Dict[int, str] = {}
        
        # 历史数据
        self._process_history: Dict[int, deque] = {}
        
        # 监控规则
        self._monitoring_rules: Dict[str, MonitoringRule] = {}
        
        # 统计信息
        self._stats = {
            'total_checks': 0,
            'total_alerts': 0,
            'start_time': None,
            'last_check_time': None,
            'error_count': 0
        }
        
        # 回调函数
        self._process_callbacks: Dict[str, Callable] = {}
        
        self.logger.info("进程监控器初始化完成")
        
    def add_process(self, 
                   process: Union[int, psutil.Process, multiprocessing.Process],
                   name: Optional[str] = None) -> bool:
        """
        添加要监控的进程
        
        Args:
            process: 进程对象、PID或multiprocessing.Process
            name: 进程名称（可选）
            
        Returns:
            bool: 添加是否成功
        """
        try:
            # 获取PID和psutil.Process对象
            if isinstance(process, int):
                pid = process
                ps_process = psutil.Process(pid)
            elif isinstance(process, psutil.Process):
                pid = process.pid
                ps_process = process
            elif isinstance(process, multiprocessing.Process):
                if process.pid is None:
                    self.logger.error("multiprocessing.Process未启动")
                    return False
                pid = process.pid
                ps_process = psutil.Process(pid)
            else:
                self.logger.error(f"不支持的进程类型: {type(process)}")
                return False
                
            # 检查进程是否存在
            if not ps_process.is_running():
                self.logger.error(f"进程 {pid} 不存在或已停止")
                return False
                
            with self._lock:
                self._monitored_processes[pid] = ps_process
                self._process_names[pid] = name or ps_process.name()
                self._process_history[pid] = deque(maxlen=self.history_size)
                
            self.logger.info(f"添加监控进程: {pid} ({self._process_names[pid]})")
            return True
            
        except Exception as e:
            self.logger.error(f"添加监控进程失败: {e}")
            self._stats['error_count'] += 1
            return False
            
    def remove_process(self, pid: int) -> bool:
        """
        移除监控进程
        
        Args:
            pid: 进程ID
            
        Returns:
            bool: 移除是否成功
        """
        with self._lock:
            if pid not in self._monitored_processes:
                return False
                
            process_name = self._process_names.get(pid, str(pid))
            
            del self._monitored_processes[pid]
            del self._process_names[pid]
            del self._process_history[pid]
            
        self.logger.info(f"移除监控进程: {pid} ({process_name})")
        return True
        
    def add_monitoring_rule(self, rule: MonitoringRule) -> None:
        """
        添加监控规则
        
        Args:
            rule: 监控规则
        """
        with self._lock:
            self._monitoring_rules[rule.name] = rule
            
        self.logger.info(f"添加监控规则: {rule.name}")
        
    def remove_monitoring_rule(self, rule_name: str) -> bool:
        """
        移除监控规则
        
        Args:
            rule_name: 规则名称
            
        Returns:
            bool: 移除是否成功
        """
        with self._lock:
            if rule_name not in self._monitoring_rules:
                return False
            del self._monitoring_rules[rule_name]
            
        self.logger.info(f"移除监控规则: {rule_name}")
        return True
        
    def enable_rule(self, rule_name: str) -> bool:
        """
        启用监控规则
        
        Args:
            rule_name: 规则名称
            
        Returns:
            bool: 操作是否成功
        """
        with self._lock:
            if rule_name not in self._monitoring_rules:
                return False
            self._monitoring_rules[rule_name].enabled = True
            
        self.logger.info(f"启用监控规则: {rule_name}")
        return True
        
    def disable_rule(self, rule_name: str) -> bool:
        """
        禁用监控规则
        
        Args:
            rule_name: 规则名称
            
        Returns:
            bool: 操作是否成功
        """
        with self._lock:
            if rule_name not in self._monitoring_rules:
                return False
            self._monitoring_rules[rule_name].enabled = False
            
        self.logger.info(f"禁用监控规则: {rule_name}")
        return True
        
    def add_callback(self, event_type: str, callback: Callable) -> None:
        """
        添加事件回调
        
        Args:
            event_type: 事件类型（如'process_added', 'process_removed', 'alert_triggered'）
            callback: 回调函数
        """
        self._process_callbacks[event_type] = callback
        self.logger.info(f"添加回调: {event_type}")
        
    def remove_callback(self, event_type: str) -> bool:
        """
        移除事件回调
        
        Args:
            event_type: 事件类型
            
        Returns:
            bool: 移除是否成功
        """
        if event_type in self._process_callbacks:
            del self._process_callbacks[event_type]
            self.logger.info(f"移除回调: {event_type}")
            return True
        return False
        
    def get_process_info(self, pid: int) -> Optional[ProcessInfo]:
        """
        获取进程信息
        
        Args:
            pid: 进程ID
            
        Returns:
            Optional[ProcessInfo]: 进程信息，不存在则返回None
        """
        if pid not in self._monitored_processes:
            return None
            
        try:
            process = self._monitored_processes[pid]
            
            # 获取进程信息
            with process.oneshot():
                info = ProcessInfo(
                    pid=pid,
                    name=process.name(),
                    status=process.status(),
                    cpu_percent=process.cpu_percent(),
                    memory_percent=process.memory_percent(),
                    memory_info=process.memory_info()._asdict(),
                    create_time=process.create_time(),
                    num_threads=process.num_threads(),
                    num_fds=process.num_fds() if hasattr(process, 'num_fds') else 0,
                    connections=[conn._asdict() for conn in process.connections()],
                    cmdline=process.cmdline(),
                    cwd=process.cwd(),
                    username=process.username(),
                    timestamp=datetime.now()
                )
                
            return info
            
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as e:
            self.logger.warning(f"获取进程 {pid} 信息失败: {e}")
            # 移除无效进程
            self.remove_process(pid)
            return None
        except Exception as e:
            self.logger.error(f"获取进程 {pid} 信息时发生错误: {e}")
            self._stats['error_count'] += 1
            return None
            
    def get_process_history(self, pid: int, limit: Optional[int] = None) -> List[ProcessInfo]:
        """
        获取进程历史数据
        
        Args:
            pid: 进程ID
            limit: 返回数据条数限制
            
        Returns:
            List[ProcessInfo]: 历史数据列表
        """
        if pid not in self._process_history:
            return []
            
        history = list(self._process_history[pid])
        if limit:
            history = history[-limit:]
            
        return history
        
    def get_all_processes_info(self) -> Dict[int, ProcessInfo]:
        """
        获取所有监控进程的当前信息
        
        Returns:
            Dict[int, ProcessInfo]: 进程信息字典
        """
        result = {}
        
        for pid in list(self._monitored_processes.keys()):
            info = self.get_process_info(pid)
            if info:
                result[pid] = info
                
        return result
        
    def start_monitoring(self) -> bool:
        """
        开始监控
        
        Returns:
            bool: 启动是否成功
        """
        if self._is_monitoring:
            self.logger.warning("监控已在运行")
            return False
            
        if not self._monitored_processes:
            self.logger.warning("没有要监控的进程")
            return False
            
        self._is_monitoring = True
        self._stop_event.clear()
        self._stats['start_time'] = datetime.now()
        
        # 启动监控线程
        self._monitor_thread = threading.Thread(
            target=self._monitoring_worker,
            daemon=True
        )
        self._monitor_thread.start()
        
        self.logger.info("开始进程监控")
        
        # 触发回调
        if 'monitoring_started' in self._process_callbacks:
            try:
                self._process_callbacks['monitoring_started']()
            except Exception as e:
                self.logger.error(f"监控启动回调失败: {e}")
                
        return True
        
    def stop_monitoring(self) -> None:
        """
        停止监控
        """
        if not self._is_monitoring:
            return
            
        self._is_monitoring = False
        self._stop_event.set()
        
        # 等待监控线程结束
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=5.0)
            
        self.logger.info("停止进程监控")
        
        # 触发回调
        if 'monitoring_stopped' in self._process_callbacks:
            try:
                self._process_callbacks['monitoring_stopped']()
            except Exception as e:
                self.logger.error(f"监控停止回调失败: {e}")
                
    def _monitoring_worker(self) -> None:
        """
        监控工作线程
        """
        self.logger.debug("监控工作线程已启动")
        
        while not self._stop_event.is_set():
            try:
                start_time = time.time()
                
                # 获取所有进程信息
                processes_info = self.get_all_processes_info()
                
                # 保存历史数据
                for pid, info in processes_info.items():
                    if pid in self._process_history:
                        self._process_history[pid].append(info)
                        
                # 检查监控规则
                self._check_monitoring_rules(processes_info)
                
                # 更新统计信息
                self._stats['total_checks'] += 1
                self._stats['last_check_time'] = datetime.now()
                
                # 计算睡眠时间
                elapsed = time.time() - start_time
                sleep_time = max(0, self.monitoring_interval - elapsed)
                
                if sleep_time > 0:
                    self._stop_event.wait(sleep_time)
                    
            except Exception as e:
                if not self._stop_event.is_set():
                    self.logger.error(f"监控工作线程错误: {e}")
                    self._stats['error_count'] += 1
                time.sleep(self.monitoring_interval)
                
        self.logger.debug("监控工作线程已停止")
        
    def _check_monitoring_rules(self, processes_info: Dict[int, ProcessInfo]) -> None:
        """
        检查监控规则
        
        Args:
            processes_info: 进程信息字典
        """
        current_time = datetime.now()
        
        for rule_name, rule in self._monitoring_rules.items():
            if not rule.enabled:
                continue
                
            try:
                # 对每个进程检查规则
                for pid, info in processes_info.items():
                    if rule.condition(info):
                        # 规则触发
                        rule.trigger_count += 1
                        rule.last_triggered = current_time
                        self._stats['total_alerts'] += 1
                        
                        self.logger.warning(f"监控规则触发: {rule_name} (PID: {pid})")
                        
                        # 执行动作
                        try:
                            rule.action(info)
                        except Exception as e:
                            self.logger.error(f"执行监控规则动作失败 ({rule_name}): {e}")
                            
                        # 触发回调
                        if 'alert_triggered' in self._process_callbacks:
                            try:
                                self._process_callbacks['alert_triggered'](rule_name, info)
                            except Exception as e:
                                self.logger.error(f"告警回调失败: {e}")
                                
            except Exception as e:
                self.logger.error(f"检查监控规则 '{rule_name}' 失败: {e}")
                
    def get_monitoring_stats(self) -> Dict[str, Any]:
        """
        获取监控统计信息
        
        Returns:
            Dict: 统计信息
        """
        stats = self._stats.copy()
        stats.update({
            'is_monitoring': self._is_monitoring,
            'monitored_processes_count': len(self._monitored_processes),
            'monitoring_rules_count': len(self._monitoring_rules),
            'enabled_rules_count': sum(1 for rule in self._monitoring_rules.values() if rule.enabled),
            'total_history_records': sum(len(history) for history in self._process_history.values()),
            'callbacks_count': len(self._process_callbacks)
        })
        
        if stats['start_time']:
            stats['uptime'] = datetime.now() - stats['start_time']
            
        return stats
        
    def get_rule_stats(self) -> Dict[str, Dict[str, Any]]:
        """
        获取规则统计信息
        
        Returns:
            Dict: 规则统计信息
        """
        return {
            rule_name: {
                'enabled': rule.enabled,
                'trigger_count': rule.trigger_count,
                'last_triggered': rule.last_triggered
            }
            for rule_name, rule in self._monitoring_rules.items()
        }
        
    def clear_history(self, pid: Optional[int] = None) -> None:
        """
        清空历史数据
        
        Args:
            pid: 进程ID，为None时清空所有历史数据
        """
        with self._lock:
            if pid is None:
                for history in self._process_history.values():
                    history.clear()
                self.logger.info("清空所有进程历史数据")
            elif pid in self._process_history:
                self._process_history[pid].clear()
                self.logger.info(f"清空进程 {pid} 历史数据")
                
    def export_history(self, 
                      pid: Optional[int] = None,
                      start_time: Optional[datetime] = None,
                      end_time: Optional[datetime] = None) -> Dict[int, List[Dict]]:
        """
        导出历史数据
        
        Args:
            pid: 进程ID，为None时导出所有进程
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            Dict: 导出的历史数据
        """
        result = {}
        
        pids = [pid] if pid is not None else list(self._process_history.keys())
        
        for p in pids:
            if p not in self._process_history:
                continue
                
            history = list(self._process_history[p])
            
            # 时间过滤
            if start_time or end_time:
                filtered_history = []
                for info in history:
                    if start_time and info.timestamp < start_time:
                        continue
                    if end_time and info.timestamp > end_time:
                        continue
                    filtered_history.append(info)
                history = filtered_history
                
            # 转换为字典格式
            result[p] = [{
                'pid': info.pid,
                'name': info.name,
                'status': info.status,
                'cpu_percent': info.cpu_percent,
                'memory_percent': info.memory_percent,
                'memory_info': info.memory_info,
                'create_time': info.create_time,
                'num_threads': info.num_threads,
                'num_fds': info.num_fds,
                'connections': info.connections,
                'cmdline': info.cmdline,
                'cwd': info.cwd,
                'username': info.username,
                'timestamp': info.timestamp.isoformat()
            } for info in history]
            
        return result
        
    def is_monitoring(self) -> bool:
        """
        检查是否正在监控
        
        Returns:
            bool: 是否正在监控
        """
        return self._is_monitoring
        
    def get_monitored_processes(self) -> Dict[int, str]:
        """
        获取被监控的进程列表
        
        Returns:
            Dict[int, str]: 进程ID到名称的映射
        """
        return self._process_names.copy()
        
    def __enter__(self):
        """上下文管理器入口"""
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.stop_monitoring()
        
    def __del__(self):
        """析构函数"""
        try:
            self.stop_monitoring()
        except:
            pass