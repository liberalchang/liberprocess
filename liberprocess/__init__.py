# -*- coding: utf-8 -*-
"""
liberprocess - 强大的Python进程管理库

一个基于multiprocessing和psutil的综合性进程管理库，提供进程创建、管理、
通信、监控等全方位功能。

主要特性:
- 进程生命周期管理
- 多种进程间通信机制
- 实时进程监控和性能收集
- 资源管理和限制
- 进程池管理
- 数据序列化和验证
- 完整的日志记录

版本: 1.0.0
作者: liberprocess开发团队
许可证: MIT
"""

# 版本信息
__version__ = '1.0.0'
__author__ = 'liberprocess开发团队'
__email__ = 'liberprocess@example.com'
__license__ = 'MIT'
__description__ = '强大的Python进程管理库'
__url__ = 'https://github.com/liberprocess/liberprocess'

# 核心模块导入
from .core import (
    ProcessManager,
    ProcessCreator,
    PopenProcessCreator,
    ProcessPool
)

# 通信模块导入
from .communication import (
    QueueCommunication,
    PipeCommunication,
    ManagerCommunication
)

# 监控模块导入
from .monitoring import (
    ProcessMonitor,
    PerformanceCollector,
    ResourceManager
)

# 工具模块导入
from .utils import (
    Logger,
    DataValidator,
    DataSerializer
)

# 主要导出列表
__all__ = [
    # 版本信息
    '__version__',
    '__author__',
    '__email__',
    '__license__',
    '__description__',
    '__url__',
    
    # 核心功能
    'ProcessManager',
    'ProcessCreator', 
    'PopenProcessCreator',
    'ProcessPool',
    
    # 进程间通信
    'QueueCommunication',
    'PipeCommunication',
    'ManagerCommunication',
    
    # 监控和管理
    'ProcessMonitor',
    'PerformanceCollector',
    'ResourceManager',
    
    # 工具类
    'Logger',
    'DataValidator',
    'DataSerializer',
    
    # 便捷函数
    'create_process',
    'create_process_pool',
    'create_queue_comm',
    'create_pipe_comm',
    'create_manager_comm',
    'create_monitor',
    'create_logger',
    'get_system_info',
    'get_process_info',
    'Config'
]

# 便捷函数定义
def create_process(target, args=None, kwargs=None, name=None, daemon=None, **options):
    """
    创建进程的便捷函数
    
    Args:
        target: 目标函数
        args: 位置参数
        kwargs: 关键字参数
        name: 进程名称
        daemon: 是否为守护进程
        **options: 其他选项
        
    Returns:
        ProcessManager: 进程管理器实例
    """
    manager = ProcessManager(name=name)
    manager.create_process(
        target=target,
        args=args or (),
        kwargs=kwargs or {},
        daemon=daemon,
        **options
    )
    return manager


def create_process_pool(processes=None, **options):
    """
    创建进程池的便捷函数
    
    Args:
        processes: 进程数量
        **options: 其他选项
        
    Returns:
        ProcessPool: 进程池实例
    """
    return ProcessPool(processes=processes, **options)


def create_queue_comm(maxsize=0, **options):
    """
    创建队列通信的便捷函数
    
    Args:
        maxsize: 队列最大大小
        **options: 其他选项
        
    Returns:
        QueueCommunication: 队列通信实例
    """
    return QueueCommunication(maxsize=maxsize, **options)


def create_pipe_comm(duplex=True, **options):
    """
    创建管道通信的便捷函数
    
    Args:
        duplex: 是否双向通信
        **options: 其他选项
        
    Returns:
        PipeCommunication: 管道通信实例
    """
    return PipeCommunication(duplex=duplex, **options)


def create_manager_comm(**options):
    """
    创建管理器通信的便捷函数
    
    Args:
        **options: 其他选项
        
    Returns:
        ManagerCommunication: 管理器通信实例
    """
    return ManagerCommunication(**options)


def create_monitor(monitoring_interval=1.0, **options):
    """
    创建进程监控器的便捷函数
    
    Args:
        monitoring_interval: 监控间隔
        **options: 其他选项
        
    Returns:
        ProcessMonitor: 进程监控器实例
    """
    return ProcessMonitor(monitoring_interval=monitoring_interval, **options)


def create_logger(name='liberprocess', level='INFO', **options):
    """
    创建日志记录器的便捷函数
    
    Args:
        name: 日志记录器名称
        level: 日志级别
        **options: 其他选项
        
    Returns:
        Logger: 日志记录器实例
    """
    return Logger(name=name, level=level, **options)


def get_system_info():
    """
    获取系统信息的便捷函数
    
    Returns:
        Dict: 系统信息
    """
    try:
        import psutil
        import platform
        from datetime import datetime
        
        return {
            'platform': {
                'system': platform.system(),
                'release': platform.release(),
                'version': platform.version(),
                'machine': platform.machine(),
                'processor': platform.processor(),
                'python_version': platform.python_version()
            },
            'cpu': {
                'count': psutil.cpu_count(),
                'count_logical': psutil.cpu_count(logical=True),
                'percent': psutil.cpu_percent(interval=1),
                'frequency': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None
            },
            'memory': {
                'virtual': psutil.virtual_memory()._asdict(),
                'swap': psutil.swap_memory()._asdict()
            },
            'disk': {
                'usage': {partition.mountpoint: psutil.disk_usage(partition.mountpoint)._asdict() 
                         for partition in psutil.disk_partitions()},
                'io': psutil.disk_io_counters()._asdict() if psutil.disk_io_counters() else None
            },
            'network': {
                'io': psutil.net_io_counters()._asdict() if psutil.net_io_counters() else None,
                'connections': len(psutil.net_connections())
            },
            'processes': {
                'count': len(psutil.pids()),
                'running': len([p for p in psutil.process_iter() if p.status() == 'running'])
            },
            'boot_time': datetime.fromtimestamp(psutil.boot_time()).isoformat(),
            'users': [user._asdict() for user in psutil.users()]
        }
    except Exception as e:
        return {'error': str(e)}


def get_process_info(pid=None):
    """
    获取进程信息的便捷函数
    
    Args:
        pid: 进程ID，默认为当前进程
        
    Returns:
        Dict: 进程信息
    """
    try:
        import psutil
        import os
        
        if pid is None:
            pid = os.getpid()
            
        process = psutil.Process(pid)
        
        return {
            'pid': process.pid,
            'ppid': process.ppid(),
            'name': process.name(),
            'status': process.status(),
            'create_time': process.create_time(),
            'cpu_percent': process.cpu_percent(),
            'memory_info': process.memory_info()._asdict(),
            'memory_percent': process.memory_percent(),
            'num_threads': process.num_threads(),
            'num_fds': process.num_fds() if hasattr(process, 'num_fds') else None,
            'cmdline': process.cmdline(),
            'cwd': process.cwd(),
            'username': process.username(),
            'terminal': process.terminal(),
            'nice': process.nice(),
            'ionice': process.ionice()._asdict() if hasattr(process, 'ionice') else None,
            'connections': [conn._asdict() for conn in process.connections()],
            'open_files': [f._asdict() for f in process.open_files()],
            'children': [child.pid for child in process.children()]
        }
    except Exception as e:
        return {'error': str(e), 'pid': pid}


# 模块级别的配置
class Config:
    """
    liberprocess库的全局配置
    """
    
    # 默认日志级别
    DEFAULT_LOG_LEVEL = 'INFO'
    
    # 默认监控间隔（秒）
    DEFAULT_MONITORING_INTERVAL = 1.0
    
    # 默认进程池大小
    DEFAULT_POOL_SIZE = None  # 使用CPU核心数
    
    # 默认序列化格式
    DEFAULT_SERIALIZATION_FORMAT = 'json'
    
    # 默认编码
    DEFAULT_ENCODING = 'utf-8'
    
    # 是否启用调试模式
    DEBUG_MODE = False
    
    # 是否启用性能监控
    ENABLE_PERFORMANCE_MONITORING = True
    
    # 是否启用资源限制
    ENABLE_RESOURCE_LIMITS = True
    
    @classmethod
    def set_debug_mode(cls, enabled: bool):
        """设置调试模式"""
        cls.DEBUG_MODE = enabled
        
    @classmethod
    def set_default_log_level(cls, level: str):
        """设置默认日志级别"""
        cls.DEFAULT_LOG_LEVEL = level
        
    @classmethod
    def get_config(cls):
        """获取当前配置"""
        return {
            'default_log_level': cls.DEFAULT_LOG_LEVEL,
            'default_monitoring_interval': cls.DEFAULT_MONITORING_INTERVAL,
            'default_pool_size': cls.DEFAULT_POOL_SIZE,
            'default_serialization_format': cls.DEFAULT_SERIALIZATION_FORMAT,
            'default_encoding': cls.DEFAULT_ENCODING,
            'debug_mode': cls.DEBUG_MODE,
            'enable_performance_monitoring': cls.ENABLE_PERFORMANCE_MONITORING,
            'enable_resource_limits': cls.ENABLE_RESOURCE_LIMITS
        }


# 库初始化
def _initialize_library():
    """
    初始化库
    """
    # 检查依赖
    try:
        import multiprocessing
        import psutil
    except ImportError as e:
        raise ImportError(f"liberprocess库需要依赖: {e}")
        
    # 设置多进程启动方法（如果需要）
    try:
        if hasattr(multiprocessing, 'set_start_method'):
            # 在某些平台上设置启动方法
            pass
    except RuntimeError:
        # 启动方法已经设置
        pass


# 执行初始化
_initialize_library()