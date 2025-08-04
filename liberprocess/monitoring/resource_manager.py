# -*- coding: utf-8 -*-
"""
liberprocess.monitoring.resource_manager - 资源管理器

实现系统资源的监控和管理功能。
提供CPU、内存、磁盘、网络等系统资源的监控和限制功能。
"""

import time
import threading
import psutil
import os
from typing import Dict, List, Optional, Any, Union, Callable, Tuple
from threading import Lock, Event
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import deque
from enum import Enum

from ..utils.logger import Logger
from ..utils.validator import DataValidator


class ResourceType(Enum):
    """资源类型枚举"""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    PROCESS = "process"


class AlertLevel(Enum):
    """告警级别枚举"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


@dataclass
class ResourceLimit:
    """资源限制数据类"""
    resource_type: ResourceType
    limit_type: str  # "max", "min", "range"
    value: Union[float, Tuple[float, float]]
    unit: str  # "percent", "bytes", "count"
    enabled: bool = True
    description: str = ""


@dataclass
class ResourceAlert:
    """资源告警数据类"""
    resource_type: ResourceType
    alert_level: AlertLevel
    message: str
    current_value: float
    threshold_value: float
    timestamp: datetime
    process_info: Optional[Dict[str, Any]] = None


@dataclass
class SystemResourceInfo:
    """系统资源信息数据类"""
    timestamp: datetime
    cpu_percent: float
    cpu_count: int
    cpu_freq: Dict[str, float]
    memory_total: int
    memory_available: int
    memory_percent: float
    memory_used: int
    memory_free: int
    swap_total: int
    swap_used: int
    swap_percent: float
    disk_usage: Dict[str, Dict[str, Any]]
    network_io: Dict[str, int]
    boot_time: float
    users: List[Dict[str, Any]]
    process_count: int


class ResourceManager:
    """
    资源管理器
    
    提供系统资源的监控、限制和告警功能。
    支持CPU、内存、磁盘、网络等资源的管理。
    """
    
    def __init__(self, 
                 logger: Optional[Logger] = None,
                 validator: Optional[DataValidator] = None,
                 monitoring_interval: float = 5.0,
                 history_size: int = 500,
                 enable_auto_cleanup: bool = True):
        """
        初始化资源管理器
        
        Args:
            logger: 日志记录器
            validator: 数据校验器
            monitoring_interval: 监控间隔（秒）
            history_size: 历史数据保存数量
            enable_auto_cleanup: 是否启用自动清理
        """
        self.logger = logger or Logger().get_logger()
        self.validator = validator or DataValidator()
        self.monitoring_interval = monitoring_interval
        self.history_size = history_size
        self.enable_auto_cleanup = enable_auto_cleanup
        
        # 监控状态
        self._is_monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_event = Event()
        self._lock = Lock()
        
        # 资源限制配置
        self._resource_limits: Dict[str, ResourceLimit] = {}
        
        # 历史数据
        self._resource_history: deque = deque(maxlen=history_size)
        self._alert_history: deque = deque(maxlen=history_size)
        
        # 告警回调
        self._alert_callbacks: Dict[AlertLevel, List[Callable]] = {
            AlertLevel.INFO: [],
            AlertLevel.WARNING: [],
            AlertLevel.CRITICAL: [],
            AlertLevel.EMERGENCY: []
        }
        
        # 统计信息
        self._stats = {
            'total_checks': 0,
            'total_alerts': 0,
            'start_time': None,
            'last_check_time': None,
            'error_count': 0,
            'alert_counts': {
                AlertLevel.INFO: 0,
                AlertLevel.WARNING: 0,
                AlertLevel.CRITICAL: 0,
                AlertLevel.EMERGENCY: 0
            }
        }
        
        # 默认资源限制
        self._setup_default_limits()
        
        self.logger.info("资源管理器初始化完成")
        
    def _setup_default_limits(self) -> None:
        """
        设置默认资源限制
        """
        # CPU使用率限制
        self.add_resource_limit(
            "cpu_warning", 
            ResourceLimit(
                ResourceType.CPU, 
                "max", 
                80.0, 
                "percent", 
                True, 
                "CPU使用率警告阈值"
            )
        )
        
        self.add_resource_limit(
            "cpu_critical", 
            ResourceLimit(
                ResourceType.CPU, 
                "max", 
                95.0, 
                "percent", 
                True, 
                "CPU使用率严重阈值"
            )
        )
        
        # 内存使用率限制
        self.add_resource_limit(
            "memory_warning", 
            ResourceLimit(
                ResourceType.MEMORY, 
                "max", 
                80.0, 
                "percent", 
                True, 
                "内存使用率警告阈值"
            )
        )
        
        self.add_resource_limit(
            "memory_critical", 
            ResourceLimit(
                ResourceType.MEMORY, 
                "max", 
                95.0, 
                "percent", 
                True, 
                "内存使用率严重阈值"
            )
        )
        
        # 磁盘使用率限制
        self.add_resource_limit(
            "disk_warning", 
            ResourceLimit(
                ResourceType.DISK, 
                "max", 
                85.0, 
                "percent", 
                True, 
                "磁盘使用率警告阈值"
            )
        )
        
        self.add_resource_limit(
            "disk_critical", 
            ResourceLimit(
                ResourceType.DISK, 
                "max", 
                95.0, 
                "percent", 
                True, 
                "磁盘使用率严重阈值"
            )
        )
        
    def add_resource_limit(self, name: str, limit: ResourceLimit) -> None:
        """
        添加资源限制
        
        Args:
            name: 限制名称
            limit: 资源限制配置
        """
        with self._lock:
            self._resource_limits[name] = limit
            
        self.logger.info(f"添加资源限制: {name} ({limit.resource_type.value})")
        
    def remove_resource_limit(self, name: str) -> bool:
        """
        移除资源限制
        
        Args:
            name: 限制名称
            
        Returns:
            bool: 移除是否成功
        """
        with self._lock:
            if name not in self._resource_limits:
                return False
            del self._resource_limits[name]
            
        self.logger.info(f"移除资源限制: {name}")
        return True
        
    def enable_resource_limit(self, name: str) -> bool:
        """
        启用资源限制
        
        Args:
            name: 限制名称
            
        Returns:
            bool: 操作是否成功
        """
        with self._lock:
            if name not in self._resource_limits:
                return False
            self._resource_limits[name].enabled = True
            
        self.logger.info(f"启用资源限制: {name}")
        return True
        
    def disable_resource_limit(self, name: str) -> bool:
        """
        禁用资源限制
        
        Args:
            name: 限制名称
            
        Returns:
            bool: 操作是否成功
        """
        with self._lock:
            if name not in self._resource_limits:
                return False
            self._resource_limits[name].enabled = False
            
        self.logger.info(f"禁用资源限制: {name}")
        return True
        
    def add_alert_callback(self, alert_level: AlertLevel, callback: Callable[[ResourceAlert], None]) -> None:
        """
        添加告警回调
        
        Args:
            alert_level: 告警级别
            callback: 回调函数
        """
        self._alert_callbacks[alert_level].append(callback)
        self.logger.info(f"添加告警回调: {alert_level.value}")
        
    def get_system_resource_info(self) -> SystemResourceInfo:
        """
        获取系统资源信息
        
        Returns:
            SystemResourceInfo: 系统资源信息
        """
        try:
            current_time = datetime.now()
            
            # CPU信息
            cpu_percent = psutil.cpu_percent(interval=0.1)
            cpu_count = psutil.cpu_count()
            try:
                cpu_freq = psutil.cpu_freq()._asdict() if psutil.cpu_freq() else {'current': 0, 'min': 0, 'max': 0}
            except (AttributeError, OSError):
                cpu_freq = {'current': 0, 'min': 0, 'max': 0}
                
            # 内存信息
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # 磁盘信息
            disk_usage = {}
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disk_usage[partition.mountpoint] = {
                        'device': partition.device,
                        'fstype': partition.fstype,
                        'total': usage.total,
                        'used': usage.used,
                        'free': usage.free,
                        'percent': (usage.used / usage.total) * 100 if usage.total > 0 else 0
                    }
                except (PermissionError, OSError):
                    continue
                    
            # 网络信息
            try:
                network_io = psutil.net_io_counters()._asdict()
            except (AttributeError, OSError):
                network_io = {'bytes_sent': 0, 'bytes_recv': 0, 'packets_sent': 0, 'packets_recv': 0}
                
            # 系统信息
            boot_time = psutil.boot_time()
            
            # 用户信息
            try:
                users = [user._asdict() for user in psutil.users()]
            except (AttributeError, OSError):
                users = []
                
            # 进程数量
            process_count = len(psutil.pids())
            
            return SystemResourceInfo(
                timestamp=current_time,
                cpu_percent=cpu_percent,
                cpu_count=cpu_count,
                cpu_freq=cpu_freq,
                memory_total=memory.total,
                memory_available=memory.available,
                memory_percent=memory.percent,
                memory_used=memory.used,
                memory_free=memory.free,
                swap_total=swap.total,
                swap_used=swap.used,
                swap_percent=swap.percent,
                disk_usage=disk_usage,
                network_io=network_io,
                boot_time=boot_time,
                users=users,
                process_count=process_count
            )
            
        except Exception as e:
            self.logger.error(f"获取系统资源信息失败: {e}")
            self._stats['error_count'] += 1
            raise
            
    def check_resource_limits(self, resource_info: SystemResourceInfo) -> List[ResourceAlert]:
        """
        检查资源限制
        
        Args:
            resource_info: 系统资源信息
            
        Returns:
            List[ResourceAlert]: 触发的告警列表
        """
        alerts = []
        
        for name, limit in self._resource_limits.items():
            if not limit.enabled:
                continue
                
            try:
                alert = self._check_single_limit(name, limit, resource_info)
                if alert:
                    alerts.append(alert)
            except Exception as e:
                self.logger.error(f"检查资源限制 '{name}' 失败: {e}")
                
        return alerts
        
    def _check_single_limit(self, name: str, limit: ResourceLimit, resource_info: SystemResourceInfo) -> Optional[ResourceAlert]:
        """
        检查单个资源限制
        
        Args:
            name: 限制名称
            limit: 资源限制
            resource_info: 系统资源信息
            
        Returns:
            Optional[ResourceAlert]: 告警信息，未触发则返回None
        """
        current_value = None
        threshold_value = None
        
        # 根据资源类型获取当前值
        if limit.resource_type == ResourceType.CPU:
            current_value = resource_info.cpu_percent
        elif limit.resource_type == ResourceType.MEMORY:
            current_value = resource_info.memory_percent
        elif limit.resource_type == ResourceType.DISK:
            # 检查所有磁盘分区的最大使用率
            if resource_info.disk_usage:
                current_value = max(disk['percent'] for disk in resource_info.disk_usage.values())
            else:
                current_value = 0
        elif limit.resource_type == ResourceType.PROCESS:
            current_value = resource_info.process_count
        else:
            return None
            
        # 检查限制条件
        triggered = False
        alert_level = AlertLevel.INFO
        
        if limit.limit_type == "max":
            threshold_value = limit.value
            if current_value > threshold_value:
                triggered = True
                # 根据阈值确定告警级别
                if "critical" in name.lower():
                    alert_level = AlertLevel.CRITICAL
                elif "warning" in name.lower():
                    alert_level = AlertLevel.WARNING
                else:
                    alert_level = AlertLevel.INFO
                    
        elif limit.limit_type == "min":
            threshold_value = limit.value
            if current_value < threshold_value:
                triggered = True
                alert_level = AlertLevel.WARNING
                
        elif limit.limit_type == "range":
            if isinstance(limit.value, tuple) and len(limit.value) == 2:
                min_val, max_val = limit.value
                threshold_value = f"{min_val}-{max_val}"
                if current_value < min_val or current_value > max_val:
                    triggered = True
                    alert_level = AlertLevel.WARNING
                    
        if triggered:
            message = f"资源限制 '{name}' 触发: {limit.resource_type.value} = {current_value:.2f}{limit.unit}, 阈值 = {threshold_value}"
            
            alert = ResourceAlert(
                resource_type=limit.resource_type,
                alert_level=alert_level,
                message=message,
                current_value=current_value,
                threshold_value=threshold_value if isinstance(threshold_value, (int, float)) else 0,
                timestamp=resource_info.timestamp
            )
            
            return alert
            
        return None
        
    def trigger_alert(self, alert: ResourceAlert) -> None:
        """
        触发告警
        
        Args:
            alert: 告警信息
        """
        # 记录告警历史
        self._alert_history.append(alert)
        
        # 更新统计信息
        self._stats['total_alerts'] += 1
        self._stats['alert_counts'][alert.alert_level] += 1
        
        # 记录日志
        if alert.alert_level == AlertLevel.CRITICAL:
            self.logger.critical(alert.message)
        elif alert.alert_level == AlertLevel.WARNING:
            self.logger.warning(alert.message)
        else:
            self.logger.info(alert.message)
            
        # 执行回调
        for callback in self._alert_callbacks[alert.alert_level]:
            try:
                callback(alert)
            except Exception as e:
                self.logger.error(f"告警回调执行失败: {e}")
                
    def start_monitoring(self) -> bool:
        """
        开始资源监控
        
        Returns:
            bool: 启动是否成功
        """
        if self._is_monitoring:
            self.logger.warning("资源监控已在运行")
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
        
        self.logger.info("开始资源监控")
        return True
        
    def stop_monitoring(self) -> None:
        """
        停止资源监控
        """
        if not self._is_monitoring:
            return
            
        self._is_monitoring = False
        self._stop_event.set()
        
        # 等待监控线程结束
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=5.0)
            
        self.logger.info("停止资源监控")
        
    def _monitoring_worker(self) -> None:
        """
        资源监控工作线程
        """
        self.logger.debug("资源监控工作线程已启动")
        
        while not self._stop_event.is_set():
            try:
                start_time = time.time()
                
                # 获取系统资源信息
                resource_info = self.get_system_resource_info()
                
                # 保存历史数据
                self._resource_history.append(resource_info)
                
                # 检查资源限制
                alerts = self.check_resource_limits(resource_info)
                
                # 触发告警
                for alert in alerts:
                    self.trigger_alert(alert)
                    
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
                    self.logger.error(f"资源监控工作线程错误: {e}")
                    self._stats['error_count'] += 1
                time.sleep(self.monitoring_interval)
                
        self.logger.debug("资源监控工作线程已停止")
        
    def get_resource_history(self, limit: Optional[int] = None) -> List[SystemResourceInfo]:
        """
        获取资源历史数据
        
        Args:
            limit: 返回数据条数限制
            
        Returns:
            List[SystemResourceInfo]: 历史数据列表
        """
        history = list(self._resource_history)
        if limit:
            history = history[-limit:]
        return history
        
    def get_alert_history(self, 
                         alert_level: Optional[AlertLevel] = None,
                         limit: Optional[int] = None) -> List[ResourceAlert]:
        """
        获取告警历史数据
        
        Args:
            alert_level: 告警级别过滤
            limit: 返回数据条数限制
            
        Returns:
            List[ResourceAlert]: 告警历史数据
        """
        alerts = list(self._alert_history)
        
        # 按告警级别过滤
        if alert_level:
            alerts = [alert for alert in alerts if alert.alert_level == alert_level]
            
        if limit:
            alerts = alerts[-limit:]
            
        return alerts
        
    def get_resource_limits(self) -> Dict[str, ResourceLimit]:
        """
        获取资源限制配置
        
        Returns:
            Dict[str, ResourceLimit]: 资源限制配置
        """
        return self._resource_limits.copy()
        
    def get_monitoring_stats(self) -> Dict[str, Any]:
        """
        获取监控统计信息
        
        Returns:
            Dict: 统计信息
        """
        stats = self._stats.copy()
        stats.update({
            'is_monitoring': self._is_monitoring,
            'resource_limits_count': len(self._resource_limits),
            'enabled_limits_count': sum(1 for limit in self._resource_limits.values() if limit.enabled),
            'resource_history_count': len(self._resource_history),
            'alert_history_count': len(self._alert_history),
            'alert_callbacks_count': sum(len(callbacks) for callbacks in self._alert_callbacks.values())
        })
        
        if stats['start_time']:
            stats['uptime'] = datetime.now() - stats['start_time']
            
        return stats
        
    def get_current_resource_usage(self) -> Dict[str, Any]:
        """
        获取当前资源使用情况
        
        Returns:
            Dict: 当前资源使用情况
        """
        try:
            resource_info = self.get_system_resource_info()
            
            return {
                'timestamp': resource_info.timestamp.isoformat(),
                'cpu': {
                    'percent': resource_info.cpu_percent,
                    'count': resource_info.cpu_count,
                    'frequency': resource_info.cpu_freq
                },
                'memory': {
                    'total': resource_info.memory_total,
                    'available': resource_info.memory_available,
                    'percent': resource_info.memory_percent,
                    'used': resource_info.memory_used,
                    'free': resource_info.memory_free
                },
                'swap': {
                    'total': resource_info.swap_total,
                    'used': resource_info.swap_used,
                    'percent': resource_info.swap_percent
                },
                'disk': resource_info.disk_usage,
                'network': resource_info.network_io,
                'system': {
                    'boot_time': resource_info.boot_time,
                    'users': resource_info.users,
                    'process_count': resource_info.process_count
                }
            }
        except Exception as e:
            self.logger.error(f"获取当前资源使用情况失败: {e}")
            return {}
            
    def export_data(self, 
                   include_history: bool = True,
                   include_alerts: bool = True,
                   start_time: Optional[datetime] = None,
                   end_time: Optional[datetime] = None) -> Dict[str, Any]:
        """
        导出监控数据
        
        Args:
            include_history: 是否包含历史数据
            include_alerts: 是否包含告警数据
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            Dict: 导出的数据
        """
        result = {
            'export_time': datetime.now().isoformat(),
            'monitoring_stats': self.get_monitoring_stats(),
            'resource_limits': {name: {
                'resource_type': limit.resource_type.value,
                'limit_type': limit.limit_type,
                'value': limit.value,
                'unit': limit.unit,
                'enabled': limit.enabled,
                'description': limit.description
            } for name, limit in self._resource_limits.items()}
        }
        
        if include_history:
            history = self.get_resource_history()
            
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
                
            result['resource_history'] = [{
                'timestamp': info.timestamp.isoformat(),
                'cpu_percent': info.cpu_percent,
                'cpu_count': info.cpu_count,
                'cpu_freq': info.cpu_freq,
                'memory_total': info.memory_total,
                'memory_available': info.memory_available,
                'memory_percent': info.memory_percent,
                'memory_used': info.memory_used,
                'memory_free': info.memory_free,
                'swap_total': info.swap_total,
                'swap_used': info.swap_used,
                'swap_percent': info.swap_percent,
                'disk_usage': info.disk_usage,
                'network_io': info.network_io,
                'boot_time': info.boot_time,
                'users': info.users,
                'process_count': info.process_count
            } for info in history]
            
        if include_alerts:
            alerts = self.get_alert_history()
            
            # 时间过滤
            if start_time or end_time:
                filtered_alerts = []
                for alert in alerts:
                    if start_time and alert.timestamp < start_time:
                        continue
                    if end_time and alert.timestamp > end_time:
                        continue
                    filtered_alerts.append(alert)
                alerts = filtered_alerts
                
            result['alert_history'] = [{
                'resource_type': alert.resource_type.value,
                'alert_level': alert.alert_level.value,
                'message': alert.message,
                'current_value': alert.current_value,
                'threshold_value': alert.threshold_value,
                'timestamp': alert.timestamp.isoformat(),
                'process_info': alert.process_info
            } for alert in alerts]
            
        return result
        
    def clear_history(self) -> None:
        """
        清空历史数据
        """
        with self._lock:
            self._resource_history.clear()
            self._alert_history.clear()
            
        self.logger.info("清空资源监控历史数据")
        
    def is_monitoring(self) -> bool:
        """
        检查是否正在监控
        
        Returns:
            bool: 是否正在监控
        """
        return self._is_monitoring
        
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