# -*- coding: utf-8 -*-
"""
liberprocess.utils.logger - 日志记录器

提供统一的日志记录功能。
支持多种日志级别、格式化输出、文件输出等功能。
"""

import logging
import os
import sys
from typing import Optional, Dict, Any, Union
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path


class Logger:
    """
    日志记录器
    
    提供统一的日志记录功能，支持控制台和文件输出。
    支持日志级别控制、格式化、轮转等功能。
    """
    
    # 默认日志格式
    DEFAULT_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    DEFAULT_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'
    
    # 日志级别映射
    LEVEL_MAP = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }
    
    def __init__(self, 
                 name: str = 'liberprocess',
                 level: Union[str, int] = 'INFO',
                 format_string: Optional[str] = None,
                 date_format: Optional[str] = None,
                 enable_console: bool = True,
                 enable_file: bool = False,
                 log_file: Optional[str] = None,
                 log_dir: Optional[str] = None,
                 max_file_size: int = 10 * 1024 * 1024,  # 10MB
                 backup_count: int = 5,
                 encoding: str = 'utf-8'):
        """
        初始化日志记录器
        
        Args:
            name: 日志记录器名称
            level: 日志级别
            format_string: 日志格式字符串
            date_format: 日期格式字符串
            enable_console: 是否启用控制台输出
            enable_file: 是否启用文件输出
            log_file: 日志文件名
            log_dir: 日志目录
            max_file_size: 最大文件大小（字节）
            backup_count: 备份文件数量
            encoding: 文件编码
        """
        self.name = name
        self.level = self._parse_level(level)
        self.format_string = format_string or self.DEFAULT_FORMAT
        self.date_format = date_format or self.DEFAULT_DATE_FORMAT
        self.enable_console = enable_console
        self.enable_file = enable_file
        self.log_file = log_file
        self.log_dir = log_dir
        self.max_file_size = max_file_size
        self.backup_count = backup_count
        self.encoding = encoding
        
        # 创建日志记录器
        self._logger = logging.getLogger(name)
        self._logger.setLevel(self.level)
        
        # 避免重复添加处理器
        if not self._logger.handlers:
            self._setup_handlers()
            
        # 记录器配置信息
        self._config = {
            'name': name,
            'level': logging.getLevelName(self.level),
            'format': self.format_string,
            'date_format': self.date_format,
            'console_enabled': enable_console,
            'file_enabled': enable_file,
            'log_file': self._get_log_file_path(),
            'max_file_size': max_file_size,
            'backup_count': backup_count,
            'encoding': encoding,
            'created_at': datetime.now().isoformat()
        }
        
    def _parse_level(self, level: Union[str, int]) -> int:
        """
        解析日志级别
        
        Args:
            level: 日志级别（字符串或整数）
            
        Returns:
            int: 日志级别常量
        """
        if isinstance(level, int):
            return level
        elif isinstance(level, str):
            return self.LEVEL_MAP.get(level.upper(), logging.INFO)
        else:
            return logging.INFO
            
    def _get_log_file_path(self) -> Optional[str]:
        """
        获取日志文件路径
        
        Returns:
            Optional[str]: 日志文件路径
        """
        if not self.enable_file:
            return None
            
        # 确定日志文件名
        if self.log_file:
            filename = self.log_file
        else:
            filename = f"{self.name}.log"
            
        # 确定日志目录
        if self.log_dir:
            log_dir = Path(self.log_dir)
        else:
            log_dir = Path.cwd() / 'logs'
            
        # 创建日志目录
        log_dir.mkdir(parents=True, exist_ok=True)
        
        return str(log_dir / filename)
        
    def _setup_handlers(self) -> None:
        """
        设置日志处理器
        """
        # 创建格式化器
        formatter = logging.Formatter(
            fmt=self.format_string,
            datefmt=self.date_format
        )
        
        # 控制台处理器
        if self.enable_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(self.level)
            console_handler.setFormatter(formatter)
            self._logger.addHandler(console_handler)
            
        # 文件处理器
        if self.enable_file:
            log_file_path = self._get_log_file_path()
            if log_file_path:
                file_handler = RotatingFileHandler(
                    filename=log_file_path,
                    maxBytes=self.max_file_size,
                    backupCount=self.backup_count,
                    encoding=self.encoding
                )
                file_handler.setLevel(self.level)
                file_handler.setFormatter(formatter)
                self._logger.addHandler(file_handler)
                
    def get_logger(self) -> logging.Logger:
        """
        获取日志记录器实例
        
        Returns:
            logging.Logger: 日志记录器实例
        """
        return self._logger
        
    def set_level(self, level: Union[str, int]) -> None:
        """
        设置日志级别
        
        Args:
            level: 日志级别
        """
        new_level = self._parse_level(level)
        self._logger.setLevel(new_level)
        
        # 更新所有处理器的级别
        for handler in self._logger.handlers:
            handler.setLevel(new_level)
            
        self.level = new_level
        self._config['level'] = logging.getLevelName(new_level)
        
    def add_file_handler(self, 
                        log_file: str,
                        level: Optional[Union[str, int]] = None,
                        format_string: Optional[str] = None,
                        max_file_size: Optional[int] = None,
                        backup_count: Optional[int] = None,
                        encoding: Optional[str] = None) -> None:
        """
        添加文件处理器
        
        Args:
            log_file: 日志文件路径
            level: 日志级别
            format_string: 格式字符串
            max_file_size: 最大文件大小
            backup_count: 备份文件数量
            encoding: 文件编码
        """
        # 创建日志文件目录
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 创建文件处理器
        file_handler = RotatingFileHandler(
            filename=log_file,
            maxBytes=max_file_size or self.max_file_size,
            backupCount=backup_count or self.backup_count,
            encoding=encoding or self.encoding
        )
        
        # 设置级别
        handler_level = self._parse_level(level) if level else self.level
        file_handler.setLevel(handler_level)
        
        # 设置格式
        formatter = logging.Formatter(
            fmt=format_string or self.format_string,
            datefmt=self.date_format
        )
        file_handler.setFormatter(formatter)
        
        # 添加到日志记录器
        self._logger.addHandler(file_handler)
        
    def add_timed_file_handler(self, 
                              log_file: str,
                              when: str = 'midnight',
                              interval: int = 1,
                              backup_count: int = 7,
                              level: Optional[Union[str, int]] = None,
                              format_string: Optional[str] = None,
                              encoding: Optional[str] = None) -> None:
        """
        添加定时轮转文件处理器
        
        Args:
            log_file: 日志文件路径
            when: 轮转时机（'S', 'M', 'H', 'D', 'midnight'等）
            interval: 轮转间隔
            backup_count: 备份文件数量
            level: 日志级别
            format_string: 格式字符串
            encoding: 文件编码
        """
        # 创建日志文件目录
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 创建定时文件处理器
        timed_handler = TimedRotatingFileHandler(
            filename=log_file,
            when=when,
            interval=interval,
            backupCount=backup_count,
            encoding=encoding or self.encoding
        )
        
        # 设置级别
        handler_level = self._parse_level(level) if level else self.level
        timed_handler.setLevel(handler_level)
        
        # 设置格式
        formatter = logging.Formatter(
            fmt=format_string or self.format_string,
            datefmt=self.date_format
        )
        timed_handler.setFormatter(formatter)
        
        # 添加到日志记录器
        self._logger.addHandler(timed_handler)
        
    def remove_handlers(self) -> None:
        """
        移除所有处理器
        """
        for handler in self._logger.handlers[:]:
            self._logger.removeHandler(handler)
            handler.close()
            
    def debug(self, message: str, *args, **kwargs) -> None:
        """
        记录调试信息
        
        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 其他参数
        """
        self._logger.debug(message, *args, **kwargs)
        
    def info(self, message: str, *args, **kwargs) -> None:
        """
        记录信息
        
        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 其他参数
        """
        self._logger.info(message, *args, **kwargs)
        
    def warning(self, message: str, *args, **kwargs) -> None:
        """
        记录警告信息
        
        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 其他参数
        """
        self._logger.warning(message, *args, **kwargs)
        
    def error(self, message: str, *args, **kwargs) -> None:
        """
        记录错误信息
        
        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 其他参数
        """
        self._logger.error(message, *args, **kwargs)
        
    def critical(self, message: str, *args, **kwargs) -> None:
        """
        记录严重错误信息
        
        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 其他参数
        """
        self._logger.critical(message, *args, **kwargs)
        
    def exception(self, message: str, *args, **kwargs) -> None:
        """
        记录异常信息（包含堆栈跟踪）
        
        Args:
            message: 日志消息
            *args: 格式化参数
            **kwargs: 其他参数
        """
        self._logger.exception(message, *args, **kwargs)
        
    def log(self, level: Union[str, int], message: str, *args, **kwargs) -> None:
        """
        记录指定级别的日志
        
        Args:
            level: 日志级别
            message: 日志消息
            *args: 格式化参数
            **kwargs: 其他参数
        """
        log_level = self._parse_level(level)
        self._logger.log(log_level, message, *args, **kwargs)
        
    def is_enabled_for(self, level: Union[str, int]) -> bool:
        """
        检查是否启用了指定级别的日志
        
        Args:
            level: 日志级别
            
        Returns:
            bool: 是否启用
        """
        log_level = self._parse_level(level)
        return self._logger.isEnabledFor(log_level)
        
    def get_effective_level(self) -> int:
        """
        获取有效日志级别
        
        Returns:
            int: 有效日志级别
        """
        return self._logger.getEffectiveLevel()
        
    def get_config(self) -> Dict[str, Any]:
        """
        获取日志记录器配置信息
        
        Returns:
            Dict[str, Any]: 配置信息
        """
        config = self._config.copy()
        config.update({
            'current_level': logging.getLevelName(self.get_effective_level()),
            'handlers_count': len(self._logger.handlers),
            'handlers': [{
                'type': type(handler).__name__,
                'level': logging.getLevelName(handler.level),
                'formatter': str(handler.formatter._fmt) if handler.formatter else None
            } for handler in self._logger.handlers]
        })
        return config
        
    def get_log_files(self) -> list:
        """
        获取当前使用的日志文件列表
        
        Returns:
            list: 日志文件路径列表
        """
        log_files = []
        for handler in self._logger.handlers:
            if hasattr(handler, 'baseFilename'):
                log_files.append(handler.baseFilename)
        return log_files
        
    @classmethod
    def create_logger(cls, 
                     name: str,
                     level: Union[str, int] = 'INFO',
                     console: bool = True,
                     file_path: Optional[str] = None,
                     **kwargs) -> 'Logger':
        """
        创建日志记录器的便捷方法
        
        Args:
            name: 日志记录器名称
            level: 日志级别
            console: 是否启用控制台输出
            file_path: 日志文件路径
            **kwargs: 其他参数
            
        Returns:
            Logger: 日志记录器实例
        """
        return cls(
            name=name,
            level=level,
            enable_console=console,
            enable_file=bool(file_path),
            log_file=file_path,
            **kwargs
        )
        
    @classmethod
    def get_default_logger(cls) -> 'Logger':
        """
        获取默认日志记录器
        
        Returns:
            Logger: 默认日志记录器实例
        """
        return cls(
            name='liberprocess',
            level='INFO',
            enable_console=True,
            enable_file=False
        )
        
    def __repr__(self) -> str:
        """字符串表示"""
        return f"Logger(name='{self.name}', level='{logging.getLevelName(self.level)}', handlers={len(self._logger.handlers)})"
        
    def __str__(self) -> str:
        """字符串表示"""
        return self.__repr__()