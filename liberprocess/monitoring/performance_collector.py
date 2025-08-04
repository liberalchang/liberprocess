# -*- coding: utf-8 -*-
"""
liberprocess.monitoring.performance_collector - 性能数据收集器

实现进程性能数据的收集、存储和分析功能。
提供CPU、内存、IO等性能指标的实时采集和历史数据管理。
"""

import time
import threading
import psutil
import statistics
from typing import Dict, List, Optional, Any, Union, Callable
from threading import Lock, Event
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import deque, defaultdict
from enum import Enum

from ..utils.logger import Logger
from ..utils.validator import DataValidator


class MetricType(Enum):
    """性能指标类型枚举"""
    CPU_PERCENT = "cpu_percent"
    MEMORY_PERCENT = "memory_percent"
    MEMORY_RSS = "memory_rss"
    MEMORY_VMS = "memory_vms"
    IO_READ_BYTES = "io_read_bytes"
    IO_WRITE_BYTES = "io_write_bytes"
    IO_READ_COUNT = "io_read_count"
    IO_WRITE_COUNT = "io_write_count"
    NUM_THREADS = "num_threads"
    NUM_FDS = "num_fds"
    CONNECTIONS = "connections"
    CONTEXT_SWITCHES = "context_switches"


@dataclass
class PerformanceMetric:
    """性能指标数据类"""
    pid: int
    metric_type: MetricType
    value: Union[int, float]
    timestamp: datetime
    process_name: str = ""
    additional_info: Dict[str, Any] = None


@dataclass
class PerformanceSnapshot:
    """性能快照数据类"""
    pid: int
    process_name: str
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    memory_info: Dict[str, int]
    io_counters: Dict[str, int]
    num_threads: int
    num_fds: int
    connections_count: int
    context_switches: Dict[str, int]
    create_time: float
    status: str


@dataclass
class PerformanceStats:
    """性能统计数据类"""
    metric_type: MetricType
    count: int
    min_value: float
    max_value: float
    avg_value: float
    median_value: float
    std_deviation: float
    percentile_95: float
    percentile_99: float
    first_timestamp: datetime
    last_timestamp: datetime


class PerformanceCollector:
    """
    性能数据收集器
    
    提供进程性能数据的实时收集、存储和分析功能。
    支持多种性能指标的采集和历史数据管理。
    """
    
    def __init__(self, 
                 logger: Optional[Logger] = None,
                 validator: Optional[DataValidator] = None,
                 collection_interval: float = 1.0,
                 max_history_size: int = 1000,
                 enable_auto_cleanup: bool = True,
                 cleanup_threshold_hours: int = 24):
        """
        初始化性能收集器
        
        Args:
            logger: 日志记录器
            validator: 数据校验器
            collection_interval: 数据收集间隔（秒）
            max_history_size: 最大历史数据条数
            enable_auto_cleanup: 是否启用自动清理
            cleanup_threshold_hours: 清理阈值（小时）
        """
        self.logger = logger or Logger().get_logger()
        self.validator = validator or DataValidator()
        self.collection_interval = collection_interval
        self.max_history_size = max_history_size
        self.enable_auto_cleanup = enable_auto_cleanup
        self.cleanup_threshold = timedelta(hours=cleanup_threshold_hours)
        
        # 收集状态
        self._is_collecting = False
        self._collection_thread: Optional[threading.Thread] = None
        self._stop_event = Event()
        self._lock = Lock()
        
        # 被监控的进程
        self._monitored_processes: Dict[int, psutil.Process] = {}
        self._process_names: Dict[int, str] = {}
        
        # 性能数据存储
        self._metrics_history: Dict[int, Dict[MetricType, deque]] = defaultdict(lambda: defaultdict(lambda: deque(maxlen=max_history_size)))
        self._snapshots_history: Dict[int, deque] = defaultdict(lambda: deque(maxlen=max_history_size))
        
        # 统计信息
        self._collection_stats = {
            'total_collections': 0,
            'successful_collections': 0,
            'failed_collections': 0,
            'start_time': None,
            'last_collection_time': None,
            'collection_errors': []
        }
        
        # 回调函数
        self._metric_callbacks: Dict[MetricType, List[Callable]] = defaultdict(list)
        self._threshold_callbacks: Dict[str, Dict] = {}  # {name: {metric_type, threshold, callback, condition}}
        
        # 性能阈值配置
        self._performance_thresholds = {
            MetricType.CPU_PERCENT: 80.0,
            MetricType.MEMORY_PERCENT: 80.0,
            MetricType.NUM_THREADS: 100,
            MetricType.NUM_FDS: 1000
        }
        
        self.logger.info("性能数据收集器初始化完成")
        
    def add_process(self, 
                   process: Union[int, psutil.Process],
                   name: Optional[str] = None) -> bool:
        """
        添加要监控的进程
        
        Args:
            process: 进程对象或PID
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
                
            self.logger.info(f"添加性能监控进程: {pid} ({self._process_names[pid]})")
            return True
            
        except Exception as e:
            self.logger.error(f"添加性能监控进程失败: {e}")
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
            
            # 清理历史数据（可选）
            if pid in self._metrics_history:
                del self._metrics_history[pid]
            if pid in self._snapshots_history:
                del self._snapshots_history[pid]
                
        self.logger.info(f"移除性能监控进程: {pid} ({process_name})")
        return True
        
    def set_performance_threshold(self, metric_type: MetricType, threshold: float) -> None:
        """
        设置性能阈值
        
        Args:
            metric_type: 指标类型
            threshold: 阈值
        """
        self._performance_thresholds[metric_type] = threshold
        self.logger.info(f"设置性能阈值: {metric_type.value} = {threshold}")
        
    def add_metric_callback(self, metric_type: MetricType, callback: Callable[[PerformanceMetric], None]) -> None:
        """
        添加指标回调
        
        Args:
            metric_type: 指标类型
            callback: 回调函数
        """
        self._metric_callbacks[metric_type].append(callback)
        self.logger.info(f"添加指标回调: {metric_type.value}")
        
    def add_threshold_callback(self, 
                             name: str,
                             metric_type: MetricType, 
                             threshold: float,
                             callback: Callable[[PerformanceMetric], None],
                             condition: str = "greater") -> None:
        """
        添加阈值回调
        
        Args:
            name: 回调名称
            metric_type: 指标类型
            threshold: 阈值
            callback: 回调函数
            condition: 条件（"greater", "less", "equal"）
        """
        self._threshold_callbacks[name] = {
            'metric_type': metric_type,
            'threshold': threshold,
            'callback': callback,
            'condition': condition,
            'trigger_count': 0
        }
        self.logger.info(f"添加阈值回调: {name} ({metric_type.value} {condition} {threshold})")
        
    def remove_threshold_callback(self, name: str) -> bool:
        """
        移除阈值回调
        
        Args:
            name: 回调名称
            
        Returns:
            bool: 移除是否成功
        """
        if name in self._threshold_callbacks:
            del self._threshold_callbacks[name]
            self.logger.info(f"移除阈值回调: {name}")
            return True
        return False
        
    def collect_process_metrics(self, pid: int) -> Optional[PerformanceSnapshot]:
        """
        收集单个进程的性能指标
        
        Args:
            pid: 进程ID
            
        Returns:
            Optional[PerformanceSnapshot]: 性能快照，失败则返回None
        """
        if pid not in self._monitored_processes:
            return None
            
        try:
            process = self._monitored_processes[pid]
            current_time = datetime.now()
            
            # 使用oneshot()优化性能
            with process.oneshot():
                # 收集基本信息
                cpu_percent = process.cpu_percent()
                memory_percent = process.memory_percent()
                memory_info = process.memory_info()._asdict()
                
                # 收集IO信息
                try:
                    io_counters = process.io_counters()._asdict()
                except (psutil.AccessDenied, AttributeError):
                    io_counters = {'read_bytes': 0, 'write_bytes': 0, 'read_count': 0, 'write_count': 0}
                    
                # 收集线程和文件描述符信息
                num_threads = process.num_threads()
                try:
                    num_fds = process.num_fds() if hasattr(process, 'num_fds') else 0
                except (psutil.AccessDenied, AttributeError):
                    num_fds = 0
                    
                # 收集连接信息
                try:
                    connections_count = len(process.connections())
                except (psutil.AccessDenied, AttributeError):
                    connections_count = 0
                    
                # 收集上下文切换信息
                try:
                    context_switches = process.num_ctx_switches()._asdict()
                except (psutil.AccessDenied, AttributeError):
                    context_switches = {'voluntary': 0, 'involuntary': 0}
                    
                # 创建性能快照
                snapshot = PerformanceSnapshot(
                    pid=pid,
                    process_name=self._process_names.get(pid, process.name()),
                    timestamp=current_time,
                    cpu_percent=cpu_percent,
                    memory_percent=memory_percent,
                    memory_info=memory_info,
                    io_counters=io_counters,
                    num_threads=num_threads,
                    num_fds=num_fds,
                    connections_count=connections_count,
                    context_switches=context_switches,
                    create_time=process.create_time(),
                    status=process.status()
                )
                
                # 存储历史数据
                self._snapshots_history[pid].append(snapshot)
                
                # 存储各项指标
                metrics = [
                    PerformanceMetric(pid, MetricType.CPU_PERCENT, cpu_percent, current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.MEMORY_PERCENT, memory_percent, current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.MEMORY_RSS, memory_info.get('rss', 0), current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.MEMORY_VMS, memory_info.get('vms', 0), current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.IO_READ_BYTES, io_counters.get('read_bytes', 0), current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.IO_WRITE_BYTES, io_counters.get('write_bytes', 0), current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.IO_READ_COUNT, io_counters.get('read_count', 0), current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.IO_WRITE_COUNT, io_counters.get('write_count', 0), current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.NUM_THREADS, num_threads, current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.NUM_FDS, num_fds, current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.CONNECTIONS, connections_count, current_time, snapshot.process_name),
                    PerformanceMetric(pid, MetricType.CONTEXT_SWITCHES, context_switches.get('voluntary', 0) + context_switches.get('involuntary', 0), current_time, snapshot.process_name)
                ]
                
                # 存储指标历史数据
                for metric in metrics:
                    self._metrics_history[pid][metric.metric_type].append(metric)
                    
                    # 触发指标回调
                    for callback in self._metric_callbacks[metric.metric_type]:
                        try:
                            callback(metric)
                        except Exception as e:
                            self.logger.error(f"指标回调执行失败: {e}")
                            
                    # 检查阈值回调
                    self._check_threshold_callbacks(metric)
                    
                return snapshot
                
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as e:
            self.logger.warning(f"收集进程 {pid} 性能数据失败: {e}")
            # 移除无效进程
            self.remove_process(pid)
            return None
        except Exception as e:
            self.logger.error(f"收集进程 {pid} 性能数据时发生错误: {e}")
            self._collection_stats['collection_errors'].append({
                'pid': pid,
                'error': str(e),
                'timestamp': datetime.now()
            })
            return None
            
    def _check_threshold_callbacks(self, metric: PerformanceMetric) -> None:
        """
        检查阈值回调
        
        Args:
            metric: 性能指标
        """
        for name, config in self._threshold_callbacks.items():
            if config['metric_type'] != metric.metric_type:
                continue
                
            threshold = config['threshold']
            condition = config['condition']
            
            triggered = False
            if condition == "greater" and metric.value > threshold:
                triggered = True
            elif condition == "less" and metric.value < threshold:
                triggered = True
            elif condition == "equal" and metric.value == threshold:
                triggered = True
                
            if triggered:
                config['trigger_count'] += 1
                try:
                    config['callback'](metric)
                except Exception as e:
                    self.logger.error(f"阈值回调 '{name}' 执行失败: {e}")
                    
    def start_collection(self) -> bool:
        """
        开始性能数据收集
        
        Returns:
            bool: 启动是否成功
        """
        if self._is_collecting:
            self.logger.warning("性能数据收集已在运行")
            return False
            
        if not self._monitored_processes:
            self.logger.warning("没有要监控的进程")
            return False
            
        self._is_collecting = True
        self._stop_event.clear()
        self._collection_stats['start_time'] = datetime.now()
        
        # 启动收集线程
        self._collection_thread = threading.Thread(
            target=self._collection_worker,
            daemon=True
        )
        self._collection_thread.start()
        
        self.logger.info("开始性能数据收集")
        return True
        
    def stop_collection(self) -> None:
        """
        停止性能数据收集
        """
        if not self._is_collecting:
            return
            
        self._is_collecting = False
        self._stop_event.set()
        
        # 等待收集线程结束
        if self._collection_thread and self._collection_thread.is_alive():
            self._collection_thread.join(timeout=5.0)
            
        self.logger.info("停止性能数据收集")
        
    def _collection_worker(self) -> None:
        """
        性能数据收集工作线程
        """
        self.logger.debug("性能数据收集工作线程已启动")
        
        while not self._stop_event.is_set():
            try:
                start_time = time.time()
                
                # 收集所有进程的性能数据
                collected_count = 0
                for pid in list(self._monitored_processes.keys()):
                    snapshot = self.collect_process_metrics(pid)
                    if snapshot:
                        collected_count += 1
                        
                # 更新统计信息
                self._collection_stats['total_collections'] += 1
                if collected_count > 0:
                    self._collection_stats['successful_collections'] += 1
                else:
                    self._collection_stats['failed_collections'] += 1
                self._collection_stats['last_collection_time'] = datetime.now()
                
                # 自动清理过期数据
                if self.enable_auto_cleanup:
                    self._cleanup_expired_data()
                    
                # 计算睡眠时间
                elapsed = time.time() - start_time
                sleep_time = max(0, self.collection_interval - elapsed)
                
                if sleep_time > 0:
                    self._stop_event.wait(sleep_time)
                    
            except Exception as e:
                if not self._stop_event.is_set():
                    self.logger.error(f"性能数据收集工作线程错误: {e}")
                    self._collection_stats['failed_collections'] += 1
                time.sleep(self.collection_interval)
                
        self.logger.debug("性能数据收集工作线程已停止")
        
    def _cleanup_expired_data(self) -> None:
        """
        清理过期数据
        """
        current_time = datetime.now()
        cutoff_time = current_time - self.cleanup_threshold
        
        # 清理指标历史数据
        for pid in list(self._metrics_history.keys()):
            for metric_type in list(self._metrics_history[pid].keys()):
                metrics = self._metrics_history[pid][metric_type]
                # 移除过期数据
                while metrics and metrics[0].timestamp < cutoff_time:
                    metrics.popleft()
                    
        # 清理快照历史数据
        for pid in list(self._snapshots_history.keys()):
            snapshots = self._snapshots_history[pid]
            # 移除过期数据
            while snapshots and snapshots[0].timestamp < cutoff_time:
                snapshots.popleft()
                
        # 清理错误日志
        errors = self._collection_stats['collection_errors']
        self._collection_stats['collection_errors'] = [
            error for error in errors 
            if error['timestamp'] > cutoff_time
        ]
        
    def get_metric_history(self, 
                          pid: int, 
                          metric_type: MetricType,
                          limit: Optional[int] = None) -> List[PerformanceMetric]:
        """
        获取指标历史数据
        
        Args:
            pid: 进程ID
            metric_type: 指标类型
            limit: 返回数据条数限制
            
        Returns:
            List[PerformanceMetric]: 指标历史数据
        """
        if pid not in self._metrics_history:
            return []
            
        metrics = list(self._metrics_history[pid][metric_type])
        if limit:
            metrics = metrics[-limit:]
            
        return metrics
        
    def get_snapshot_history(self, 
                           pid: int,
                           limit: Optional[int] = None) -> List[PerformanceSnapshot]:
        """
        获取快照历史数据
        
        Args:
            pid: 进程ID
            limit: 返回数据条数限制
            
        Returns:
            List[PerformanceSnapshot]: 快照历史数据
        """
        if pid not in self._snapshots_history:
            return []
            
        snapshots = list(self._snapshots_history[pid])
        if limit:
            snapshots = snapshots[-limit:]
            
        return snapshots
        
    def get_metric_stats(self, 
                        pid: int, 
                        metric_type: MetricType) -> Optional[PerformanceStats]:
        """
        获取指标统计信息
        
        Args:
            pid: 进程ID
            metric_type: 指标类型
            
        Returns:
            Optional[PerformanceStats]: 统计信息，无数据则返回None
        """
        metrics = self.get_metric_history(pid, metric_type)
        if not metrics:
            return None
            
        values = [metric.value for metric in metrics]
        
        try:
            stats = PerformanceStats(
                metric_type=metric_type,
                count=len(values),
                min_value=min(values),
                max_value=max(values),
                avg_value=statistics.mean(values),
                median_value=statistics.median(values),
                std_deviation=statistics.stdev(values) if len(values) > 1 else 0.0,
                percentile_95=self._calculate_percentile(values, 95),
                percentile_99=self._calculate_percentile(values, 99),
                first_timestamp=metrics[0].timestamp,
                last_timestamp=metrics[-1].timestamp
            )
            return stats
        except Exception as e:
            self.logger.error(f"计算统计信息失败: {e}")
            return None
            
    def _calculate_percentile(self, values: List[float], percentile: int) -> float:
        """
        计算百分位数
        
        Args:
            values: 数值列表
            percentile: 百分位数
            
        Returns:
            float: 百分位数值
        """
        if not values:
            return 0.0
            
        sorted_values = sorted(values)
        index = (percentile / 100.0) * (len(sorted_values) - 1)
        
        if index.is_integer():
            return sorted_values[int(index)]
        else:
            lower_index = int(index)
            upper_index = lower_index + 1
            if upper_index >= len(sorted_values):
                return sorted_values[lower_index]
            
            weight = index - lower_index
            return sorted_values[lower_index] * (1 - weight) + sorted_values[upper_index] * weight
            
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        获取收集统计信息
        
        Returns:
            Dict: 统计信息
        """
        stats = self._collection_stats.copy()
        stats.update({
            'is_collecting': self._is_collecting,
            'monitored_processes_count': len(self._monitored_processes),
            'total_metrics_count': sum(
                sum(len(metrics) for metrics in process_metrics.values())
                for process_metrics in self._metrics_history.values()
            ),
            'total_snapshots_count': sum(len(snapshots) for snapshots in self._snapshots_history.values()),
            'metric_callbacks_count': sum(len(callbacks) for callbacks in self._metric_callbacks.values()),
            'threshold_callbacks_count': len(self._threshold_callbacks)
        })
        
        if stats['start_time']:
            stats['uptime'] = datetime.now() - stats['start_time']
            
        return stats
        
    def export_metrics(self, 
                      pid: Optional[int] = None,
                      metric_type: Optional[MetricType] = None,
                      start_time: Optional[datetime] = None,
                      end_time: Optional[datetime] = None) -> Dict[str, Any]:
        """
        导出性能指标数据
        
        Args:
            pid: 进程ID，为None时导出所有进程
            metric_type: 指标类型，为None时导出所有类型
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            Dict: 导出的数据
        """
        result = {'metrics': {}, 'snapshots': {}}
        
        # 确定要导出的进程
        pids = [pid] if pid is not None else list(self._metrics_history.keys())
        
        # 导出指标数据
        for p in pids:
            if p not in self._metrics_history:
                continue
                
            result['metrics'][p] = {}
            
            # 确定要导出的指标类型
            metric_types = [metric_type] if metric_type is not None else list(self._metrics_history[p].keys())
            
            for mt in metric_types:
                if mt not in self._metrics_history[p]:
                    continue
                    
                metrics = list(self._metrics_history[p][mt])
                
                # 时间过滤
                if start_time or end_time:
                    filtered_metrics = []
                    for metric in metrics:
                        if start_time and metric.timestamp < start_time:
                            continue
                        if end_time and metric.timestamp > end_time:
                            continue
                        filtered_metrics.append(metric)
                    metrics = filtered_metrics
                    
                # 转换为字典格式
                result['metrics'][p][mt.value] = [
                    asdict(metric) for metric in metrics
                ]
                
        # 导出快照数据
        for p in pids:
            if p not in self._snapshots_history:
                continue
                
            snapshots = list(self._snapshots_history[p])
            
            # 时间过滤
            if start_time or end_time:
                filtered_snapshots = []
                for snapshot in snapshots:
                    if start_time and snapshot.timestamp < start_time:
                        continue
                    if end_time and snapshot.timestamp > end_time:
                        continue
                    filtered_snapshots.append(snapshot)
                snapshots = filtered_snapshots
                
            # 转换为字典格式
            result['snapshots'][p] = [
                asdict(snapshot) for snapshot in snapshots
            ]
            
        return result
        
    def clear_history(self, pid: Optional[int] = None) -> None:
        """
        清空历史数据
        
        Args:
            pid: 进程ID，为None时清空所有历史数据
        """
        with self._lock:
            if pid is None:
                self._metrics_history.clear()
                self._snapshots_history.clear()
                self.logger.info("清空所有性能历史数据")
            else:
                if pid in self._metrics_history:
                    del self._metrics_history[pid]
                if pid in self._snapshots_history:
                    del self._snapshots_history[pid]
                self.logger.info(f"清空进程 {pid} 性能历史数据")
                
    def is_collecting(self) -> bool:
        """
        检查是否正在收集数据
        
        Returns:
            bool: 是否正在收集
        """
        return self._is_collecting
        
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
        self.stop_collection()
        
    def __del__(self):
        """析构函数"""
        try:
            self.stop_collection()
        except:
            pass