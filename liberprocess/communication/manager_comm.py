# -*- coding: utf-8 -*-
"""
liberprocess.communication.manager_comm - 基于Manager的进程间通信

实现基于multiprocessing.Manager的进程间通信机制。
提供共享字典、列表、锁等对象的管理和同步功能。
"""

import time
import threading
import multiprocessing
from typing import Any, Dict, List, Optional, Callable, Union
from multiprocessing import Manager
from multiprocessing.managers import DictProxy, ListProxy, ValueProxy
from threading import Lock

from ..utils.logger import Logger
from ..utils.validator import DataValidator


class ManagerCommunication:
    """
    基于Manager的进程间通信类
    
    提供共享对象的创建和管理功能，支持字典、列表、值等共享数据结构。
    包含数据同步、访问控制和状态监控等功能。
    """
    
    def __init__(self, 
                 logger: Optional[Logger] = None,
                 validator: Optional[DataValidator] = None):
        """
        初始化Manager通信
        
        Args:
            logger: 日志记录器
            validator: 数据校验器
        """
        self.logger = logger or Logger().get_logger()
        self.validator = validator or DataValidator()
        
        # 创建Manager
        self.manager = Manager()
        
        # 共享对象管理
        self._shared_dicts: Dict[str, DictProxy] = {}
        self._shared_lists: Dict[str, ListProxy] = {}
        self._shared_values: Dict[str, ValueProxy] = {}
        self._shared_locks: Dict[str, Any] = {}
        self._shared_events: Dict[str, Any] = {}
        self._shared_conditions: Dict[str, Any] = {}
        
        # 通信状态
        self._is_closed = False
        self._operation_count = 0
        self._error_count = 0
        self._lock = Lock()
        
        # 监听器
        self._watchers: Dict[str, Callable] = {}
        self._watcher_threads: Dict[str, threading.Thread] = {}
        self._watcher_stop_events: Dict[str, threading.Event] = {}
        
        self.logger.info("Manager通信初始化完成")
        
    def create_shared_dict(self, name: str, initial_data: Optional[Dict] = None) -> DictProxy:
        """
        创建共享字典
        
        Args:
            name: 字典名称
            initial_data: 初始数据
            
        Returns:
            DictProxy: 共享字典对象
            
        Raises:
            ValueError: 名称已存在
        """
        if self._is_closed:
            raise RuntimeError("Manager已关闭")
            
        if name in self._shared_dicts:
            raise ValueError(f"共享字典 '{name}' 已存在")
            
        try:
            shared_dict = self.manager.dict(initial_data or {})
            
            with self._lock:
                self._shared_dicts[name] = shared_dict
                self._operation_count += 1
                
            self.logger.info(f"创建共享字典: {name}")
            return shared_dict
            
        except Exception as e:
            self.logger.error(f"创建共享字典 '{name}' 失败: {e}")
            self._error_count += 1
            raise
            
    def create_shared_list(self, name: str, initial_data: Optional[List] = None) -> ListProxy:
        """
        创建共享列表
        
        Args:
            name: 列表名称
            initial_data: 初始数据
            
        Returns:
            ListProxy: 共享列表对象
            
        Raises:
            ValueError: 名称已存在
        """
        if self._is_closed:
            raise RuntimeError("Manager已关闭")
            
        if name in self._shared_lists:
            raise ValueError(f"共享列表 '{name}' 已存在")
            
        try:
            shared_list = self.manager.list(initial_data or [])
            
            with self._lock:
                self._shared_lists[name] = shared_list
                self._operation_count += 1
                
            self.logger.info(f"创建共享列表: {name}")
            return shared_list
            
        except Exception as e:
            self.logger.error(f"创建共享列表 '{name}' 失败: {e}")
            self._error_count += 1
            raise
            
    def create_shared_value(self, name: str, typecode: str, value: Any) -> ValueProxy:
        """
        创建共享值
        
        Args:
            name: 值名称
            typecode: 类型代码（如'i'表示int，'d'表示double）
            value: 初始值
            
        Returns:
            ValueProxy: 共享值对象
            
        Raises:
            ValueError: 名称已存在
        """
        if self._is_closed:
            raise RuntimeError("Manager已关闭")
            
        if name in self._shared_values:
            raise ValueError(f"共享值 '{name}' 已存在")
            
        try:
            shared_value = self.manager.Value(typecode, value)
            
            with self._lock:
                self._shared_values[name] = shared_value
                self._operation_count += 1
                
            self.logger.info(f"创建共享值: {name} (类型: {typecode})")
            return shared_value
            
        except Exception as e:
            self.logger.error(f"创建共享值 '{name}' 失败: {e}")
            self._error_count += 1
            raise
            
    def create_shared_lock(self, name: str) -> Any:
        """
        创建共享锁
        
        Args:
            name: 锁名称
            
        Returns:
            共享锁对象
            
        Raises:
            ValueError: 名称已存在
        """
        if self._is_closed:
            raise RuntimeError("Manager已关闭")
            
        if name in self._shared_locks:
            raise ValueError(f"共享锁 '{name}' 已存在")
            
        try:
            shared_lock = self.manager.Lock()
            
            with self._lock:
                self._shared_locks[name] = shared_lock
                self._operation_count += 1
                
            self.logger.info(f"创建共享锁: {name}")
            return shared_lock
            
        except Exception as e:
            self.logger.error(f"创建共享锁 '{name}' 失败: {e}")
            self._error_count += 1
            raise
            
    def create_shared_event(self, name: str) -> Any:
        """
        创建共享事件
        
        Args:
            name: 事件名称
            
        Returns:
            共享事件对象
            
        Raises:
            ValueError: 名称已存在
        """
        if self._is_closed:
            raise RuntimeError("Manager已关闭")
            
        if name in self._shared_events:
            raise ValueError(f"共享事件 '{name}' 已存在")
            
        try:
            shared_event = self.manager.Event()
            
            with self._lock:
                self._shared_events[name] = shared_event
                self._operation_count += 1
                
            self.logger.info(f"创建共享事件: {name}")
            return shared_event
            
        except Exception as e:
            self.logger.error(f"创建共享事件 '{name}' 失败: {e}")
            self._error_count += 1
            raise
            
    def create_shared_condition(self, name: str, lock: Optional[Any] = None) -> Any:
        """
        创建共享条件变量
        
        Args:
            name: 条件变量名称
            lock: 关联的锁对象
            
        Returns:
            共享条件变量对象
            
        Raises:
            ValueError: 名称已存在
        """
        if self._is_closed:
            raise RuntimeError("Manager已关闭")
            
        if name in self._shared_conditions:
            raise ValueError(f"共享条件变量 '{name}' 已存在")
            
        try:
            shared_condition = self.manager.Condition(lock)
            
            with self._lock:
                self._shared_conditions[name] = shared_condition
                self._operation_count += 1
                
            self.logger.info(f"创建共享条件变量: {name}")
            return shared_condition
            
        except Exception as e:
            self.logger.error(f"创建共享条件变量 '{name}' 失败: {e}")
            self._error_count += 1
            raise
            
    def get_shared_dict(self, name: str) -> Optional[DictProxy]:
        """
        获取共享字典
        
        Args:
            name: 字典名称
            
        Returns:
            Optional[DictProxy]: 共享字典对象，不存在则返回None
        """
        return self._shared_dicts.get(name)
        
    def get_shared_list(self, name: str) -> Optional[ListProxy]:
        """
        获取共享列表
        
        Args:
            name: 列表名称
            
        Returns:
            Optional[ListProxy]: 共享列表对象，不存在则返回None
        """
        return self._shared_lists.get(name)
        
    def get_shared_value(self, name: str) -> Optional[ValueProxy]:
        """
        获取共享值
        
        Args:
            name: 值名称
            
        Returns:
            Optional[ValueProxy]: 共享值对象，不存在则返回None
        """
        return self._shared_values.get(name)
        
    def get_shared_lock(self, name: str) -> Optional[Any]:
        """
        获取共享锁
        
        Args:
            name: 锁名称
            
        Returns:
            Optional: 共享锁对象，不存在则返回None
        """
        return self._shared_locks.get(name)
        
    def get_shared_event(self, name: str) -> Optional[Any]:
        """
        获取共享事件
        
        Args:
            name: 事件名称
            
        Returns:
            Optional: 共享事件对象，不存在则返回None
        """
        return self._shared_events.get(name)
        
    def get_shared_condition(self, name: str) -> Optional[Any]:
        """
        获取共享条件变量
        
        Args:
            name: 条件变量名称
            
        Returns:
            Optional: 共享条件变量对象，不存在则返回None
        """
        return self._shared_conditions.get(name)
        
    def update_shared_dict(self, name: str, data: Dict[str, Any]) -> bool:
        """
        更新共享字典
        
        Args:
            name: 字典名称
            data: 要更新的数据
            
        Returns:
            bool: 更新是否成功
        """
        shared_dict = self.get_shared_dict(name)
        if shared_dict is None:
            self.logger.error(f"共享字典 '{name}' 不存在")
            return False
            
        try:
            shared_dict.update(data)
            self._operation_count += 1
            self.logger.debug(f"更新共享字典 '{name}' 成功")
            return True
            
        except Exception as e:
            self.logger.error(f"更新共享字典 '{name}' 失败: {e}")
            self._error_count += 1
            return False
            
    def append_to_shared_list(self, name: str, item: Any) -> bool:
        """
        向共享列表添加元素
        
        Args:
            name: 列表名称
            item: 要添加的元素
            
        Returns:
            bool: 添加是否成功
        """
        shared_list = self.get_shared_list(name)
        if shared_list is None:
            self.logger.error(f"共享列表 '{name}' 不存在")
            return False
            
        try:
            shared_list.append(item)
            self._operation_count += 1
            self.logger.debug(f"向共享列表 '{name}' 添加元素成功")
            return True
            
        except Exception as e:
            self.logger.error(f"向共享列表 '{name}' 添加元素失败: {e}")
            self._error_count += 1
            return False
            
    def set_shared_value(self, name: str, value: Any) -> bool:
        """
        设置共享值
        
        Args:
            name: 值名称
            value: 新值
            
        Returns:
            bool: 设置是否成功
        """
        shared_value = self.get_shared_value(name)
        if shared_value is None:
            self.logger.error(f"共享值 '{name}' 不存在")
            return False
            
        try:
            shared_value.value = value
            self._operation_count += 1
            self.logger.debug(f"设置共享值 '{name}' 成功")
            return True
            
        except Exception as e:
            self.logger.error(f"设置共享值 '{name}' 失败: {e}")
            self._error_count += 1
            return False
            
    def get_shared_value_data(self, name: str) -> Optional[Any]:
        """
        获取共享值的数据
        
        Args:
            name: 值名称
            
        Returns:
            Optional[Any]: 值数据，不存在则返回None
        """
        shared_value = self.get_shared_value(name)
        if shared_value is None:
            return None
            
        try:
            return shared_value.value
        except Exception as e:
            self.logger.error(f"获取共享值 '{name}' 数据失败: {e}")
            return None
            
    def add_dict_watcher(self, 
                        dict_name: str, 
                        watcher_name: str,
                        callback: Callable[[str, Any], None],
                        interval: float = 1.0) -> None:
        """
        添加字典监视器
        
        Args:
            dict_name: 要监视的字典名称
            watcher_name: 监视器名称
            callback: 回调函数，参数为(key, value)
            interval: 检查间隔（秒）
        """
        if watcher_name in self._watchers:
            self.logger.warning(f"监视器 '{watcher_name}' 已存在，将被替换")
            self.remove_watcher(watcher_name)
            
        shared_dict = self.get_shared_dict(dict_name)
        if shared_dict is None:
            raise ValueError(f"共享字典 '{dict_name}' 不存在")
            
        self._watchers[watcher_name] = callback
        self._watcher_stop_events[watcher_name] = threading.Event()
        
        # 启动监视线程
        watcher_thread = threading.Thread(
            target=self._dict_watcher_worker,
            args=(dict_name, watcher_name, callback, interval),
            daemon=True
        )
        watcher_thread.start()
        self._watcher_threads[watcher_name] = watcher_thread
        
        self.logger.info(f"添加字典监视器: {watcher_name} -> {dict_name}")
        
    def remove_watcher(self, watcher_name: str) -> bool:
        """
        移除监视器
        
        Args:
            watcher_name: 监视器名称
            
        Returns:
            bool: 移除是否成功
        """
        if watcher_name not in self._watchers:
            return False
            
        # 停止监视线程
        if watcher_name in self._watcher_stop_events:
            self._watcher_stop_events[watcher_name].set()
            
        if watcher_name in self._watcher_threads:
            thread = self._watcher_threads[watcher_name]
            if thread.is_alive():
                thread.join(timeout=2.0)
            del self._watcher_threads[watcher_name]
            
        # 清理资源
        del self._watchers[watcher_name]
        if watcher_name in self._watcher_stop_events:
            del self._watcher_stop_events[watcher_name]
            
        self.logger.info(f"移除监视器: {watcher_name}")
        return True
        
    def _dict_watcher_worker(self, 
                           dict_name: str,
                           watcher_name: str, 
                           callback: Callable[[str, Any], None],
                           interval: float) -> None:
        """
        字典监视器工作线程
        
        Args:
            dict_name: 字典名称
            watcher_name: 监视器名称
            callback: 回调函数
            interval: 检查间隔
        """
        stop_event = self._watcher_stop_events[watcher_name]
        shared_dict = self.get_shared_dict(dict_name)
        last_state = dict(shared_dict) if shared_dict else {}
        
        while not stop_event.is_set():
            try:
                if shared_dict is None:
                    break
                    
                current_state = dict(shared_dict)
                
                # 检查变化
                for key, value in current_state.items():
                    if key not in last_state or last_state[key] != value:
                        try:
                            callback(key, value)
                        except Exception as e:
                            self.logger.error(f"监视器 '{watcher_name}' 回调失败: {e}")
                            
                last_state = current_state
                
                # 等待下次检查
                stop_event.wait(interval)
                
            except Exception as e:
                if not stop_event.is_set():
                    self.logger.error(f"监视器 '{watcher_name}' 工作线程错误: {e}")
                time.sleep(interval)
                
        self.logger.debug(f"监视器 '{watcher_name}' 工作线程已停止")
        
    def get_all_shared_objects(self) -> Dict[str, Any]:
        """
        获取所有共享对象信息
        
        Returns:
            Dict: 共享对象信息
        """
        return {
            'dicts': list(self._shared_dicts.keys()),
            'lists': list(self._shared_lists.keys()),
            'values': list(self._shared_values.keys()),
            'locks': list(self._shared_locks.keys()),
            'events': list(self._shared_events.keys()),
            'conditions': list(self._shared_conditions.keys())
        }
        
    def get_stats(self) -> Dict[str, Any]:
        """
        获取通信统计信息
        
        Returns:
            Dict: 统计信息
        """
        return {
            'is_closed': self._is_closed,
            'operation_count': self._operation_count,
            'error_count': self._error_count,
            'shared_objects_count': {
                'dicts': len(self._shared_dicts),
                'lists': len(self._shared_lists),
                'values': len(self._shared_values),
                'locks': len(self._shared_locks),
                'events': len(self._shared_events),
                'conditions': len(self._shared_conditions)
            },
            'watchers_count': len(self._watchers),
            'active_watcher_threads': sum(1 for t in self._watcher_threads.values() if t.is_alive())
        }
        
    def clear_shared_dict(self, name: str) -> bool:
        """
        清空共享字典
        
        Args:
            name: 字典名称
            
        Returns:
            bool: 清空是否成功
        """
        shared_dict = self.get_shared_dict(name)
        if shared_dict is None:
            return False
            
        try:
            shared_dict.clear()
            self._operation_count += 1
            self.logger.info(f"清空共享字典 '{name}' 成功")
            return True
            
        except Exception as e:
            self.logger.error(f"清空共享字典 '{name}' 失败: {e}")
            self._error_count += 1
            return False
            
    def clear_shared_list(self, name: str) -> bool:
        """
        清空共享列表
        
        Args:
            name: 列表名称
            
        Returns:
            bool: 清空是否成功
        """
        shared_list = self.get_shared_list(name)
        if shared_list is None:
            return False
            
        try:
            shared_list[:] = []
            self._operation_count += 1
            self.logger.info(f"清空共享列表 '{name}' 成功")
            return True
            
        except Exception as e:
            self.logger.error(f"清空共享列表 '{name}' 失败: {e}")
            self._error_count += 1
            return False
            
    def close(self) -> None:
        """
        关闭Manager通信
        """
        if self._is_closed:
            return
            
        self._is_closed = True
        
        # 停止所有监视器
        for watcher_name in list(self._watchers.keys()):
            self.remove_watcher(watcher_name)
            
        # 清理共享对象
        with self._lock:
            self._shared_dicts.clear()
            self._shared_lists.clear()
            self._shared_values.clear()
            self._shared_locks.clear()
            self._shared_events.clear()
            self._shared_conditions.clear()
            
        # 关闭Manager
        try:
            self.manager.shutdown()
        except Exception as e:
            self.logger.error(f"关闭Manager失败: {e}")
            
        self.logger.info("Manager通信已关闭")
        
    def __enter__(self):
        """上下文管理器入口"""
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
        
    def __del__(self):
        """析构函数"""
        try:
            self.close()
        except:
            pass