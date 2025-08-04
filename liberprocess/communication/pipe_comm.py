# -*- coding: utf-8 -*-
"""
liberprocess.communication.pipe_comm - 基于Pipe的进程间通信

实现基于multiprocessing.Pipe的进程间通信机制。
提供双向通信、消息发送接收和连接管理等功能。
"""

import time
import threading
import multiprocessing
from typing import Any, Dict, List, Optional, Callable, Tuple
from multiprocessing import Pipe
from multiprocessing.connection import Connection
from threading import Thread, Event, Lock

from ..utils.logger import Logger
from ..utils.serializer import DataSerializer


class PipeCommunication:
    """
    基于Pipe的进程间通信类
    
    提供双向的进程间通信功能，支持点对点的消息传递。
    包含连接管理、消息发送接收和异步监听等功能。
    """
    
    def __init__(self, 
                 duplex: bool = True,
                 logger: Optional[Logger] = None,
                 serializer: Optional[DataSerializer] = None):
        """
        初始化Pipe通信
        
        Args:
            duplex: 是否为双工通信
            logger: 日志记录器
            serializer: 数据序列化器
        """
        self.logger = logger or Logger().get_logger()
        self.serializer = serializer or DataSerializer()
        self.duplex = duplex
        
        # 创建管道
        self.conn1, self.conn2 = Pipe(duplex=duplex)
        
        # 通信状态
        self._is_closed = False
        self._message_count = 0
        self._error_count = 0
        self._lock = Lock()
        
        # 监听器
        self._listeners: Dict[str, Callable] = {}
        self._listener_threads: Dict[str, Thread] = {}
        self._listener_stop_events: Dict[str, Event] = {}
        
        self.logger.info(f"Pipe通信初始化完成 (duplex: {duplex})")
        
    def get_connections(self) -> Tuple[Connection, Connection]:
        """
        获取管道连接对
        
        Returns:
            Tuple[Connection, Connection]: 连接对
        """
        return self.conn1, self.conn2
        
    def send(self, 
             connection: Connection, 
             message: Any, 
             serialize: bool = True) -> bool:
        """
        发送消息
        
        Args:
            connection: 连接对象
            message: 要发送的消息
            serialize: 是否序列化消息
            
        Returns:
            bool: 发送是否成功
        """
        if self._is_closed:
            self.logger.error("Pipe已关闭，无法发送消息")
            return False
            
        try:
            with self._lock:
                # 序列化消息
                if serialize:
                    serialized_message = self.serializer.serialize(message)
                else:
                    serialized_message = message
                    
                # 发送消息
                connection.send(serialized_message)
                
                self._message_count += 1
                self.logger.debug(f"消息发送成功 (总计: {self._message_count})")
                return True
                
        except BrokenPipeError:
            self.logger.error("管道已断开，发送失败")
            self._error_count += 1
            return False
        except Exception as e:
            self.logger.error(f"发送消息失败: {e}")
            self._error_count += 1
            return False
            
    def receive(self, 
                connection: Connection, 
                timeout: Optional[float] = None,
                deserialize: bool = True) -> Optional[Any]:
        """
        接收消息
        
        Args:
            connection: 连接对象
            timeout: 超时时间（秒）
            deserialize: 是否反序列化消息
            
        Returns:
            Optional[Any]: 接收到的消息，超时或错误时返回None
        """
        if self._is_closed:
            self.logger.error("Pipe已关闭，无法接收消息")
            return None
            
        try:
            # 检查是否有数据可读
            if timeout is not None:
                if not connection.poll(timeout):
                    self.logger.debug("接收消息超时")
                    return None
                    
            # 接收消息
            serialized_message = connection.recv()
            
            # 反序列化消息
            if deserialize:
                message = self.serializer.deserialize(serialized_message)
            else:
                message = serialized_message
                
            self.logger.debug("消息接收成功")
            return message
            
        except EOFError:
            self.logger.warning("连接已关闭")
            return None
        except Exception as e:
            self.logger.error(f"接收消息失败: {e}")
            self._error_count += 1
            return None
            
    def send_to_conn1(self, message: Any, serialize: bool = True) -> bool:
        """
        向连接1发送消息
        
        Args:
            message: 要发送的消息
            serialize: 是否序列化消息
            
        Returns:
            bool: 发送是否成功
        """
        return self.send(self.conn1, message, serialize)
        
    def send_to_conn2(self, message: Any, serialize: bool = True) -> bool:
        """
        向连接2发送消息
        
        Args:
            message: 要发送的消息
            serialize: 是否序列化消息
            
        Returns:
            bool: 发送是否成功
        """
        return self.send(self.conn2, message, serialize)
        
    def receive_from_conn1(self, 
                          timeout: Optional[float] = None,
                          deserialize: bool = True) -> Optional[Any]:
        """
        从连接1接收消息
        
        Args:
            timeout: 超时时间（秒）
            deserialize: 是否反序列化消息
            
        Returns:
            Optional[Any]: 接收到的消息
        """
        return self.receive(self.conn1, timeout, deserialize)
        
    def receive_from_conn2(self, 
                          timeout: Optional[float] = None,
                          deserialize: bool = True) -> Optional[Any]:
        """
        从连接2接收消息
        
        Args:
            timeout: 超时时间（秒）
            deserialize: 是否反序列化消息
            
        Returns:
            Optional[Any]: 接收到的消息
        """
        return self.receive(self.conn2, timeout, deserialize)
        
    def poll(self, connection: Connection, timeout: Optional[float] = None) -> bool:
        """
        检查连接是否有数据可读
        
        Args:
            connection: 连接对象
            timeout: 超时时间（秒）
            
        Returns:
            bool: 是否有数据可读
        """
        try:
            return connection.poll(timeout)
        except Exception as e:
            self.logger.error(f"poll操作失败: {e}")
            return False
            
    def poll_conn1(self, timeout: Optional[float] = None) -> bool:
        """
        检查连接1是否有数据可读
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            bool: 是否有数据可读
        """
        return self.poll(self.conn1, timeout)
        
    def poll_conn2(self, timeout: Optional[float] = None) -> bool:
        """
        检查连接2是否有数据可读
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            bool: 是否有数据可读
        """
        return self.poll(self.conn2, timeout)
        
    def send_batch(self, 
                   connection: Connection, 
                   messages: List[Any], 
                   serialize: bool = True) -> int:
        """
        批量发送消息
        
        Args:
            connection: 连接对象
            messages: 消息列表
            serialize: 是否序列化消息
            
        Returns:
            int: 成功发送的消息数量
        """
        success_count = 0
        
        for message in messages:
            if self.send(connection, message, serialize):
                success_count += 1
            else:
                break  # 发送失败时停止
                
        self.logger.info(f"批量发送完成: {success_count}/{len(messages)}")
        return success_count
        
    def receive_batch(self, 
                     connection: Connection,
                     count: int, 
                     timeout: Optional[float] = None,
                     deserialize: bool = True) -> List[Any]:
        """
        批量接收消息
        
        Args:
            connection: 连接对象
            count: 要接收的消息数量
            timeout: 每个消息的超时时间
            deserialize: 是否反序列化消息
            
        Returns:
            List[Any]: 接收到的消息列表
        """
        messages = []
        
        for _ in range(count):
            message = self.receive(connection, timeout, deserialize)
            if message is not None:
                messages.append(message)
            else:
                break  # 超时或错误时停止接收
                
        self.logger.info(f"批量接收完成: {len(messages)}/{count}")
        return messages
        
    def add_listener(self, 
                    name: str, 
                    connection: Connection,
                    callback: Callable[[Any], None]) -> None:
        """
        添加消息监听器
        
        Args:
            name: 监听器名称
            connection: 要监听的连接
            callback: 回调函数
        """
        if name in self._listeners:
            self.logger.warning(f"监听器 '{name}' 已存在，将被替换")
            self.remove_listener(name)
            
        self._listeners[name] = callback
        self._listener_stop_events[name] = Event()
        
        # 启动监听线程
        listener_thread = Thread(
            target=self._listener_worker,
            args=(name, connection, callback),
            daemon=True
        )
        listener_thread.start()
        self._listener_threads[name] = listener_thread
        
        self.logger.info(f"添加监听器: {name}")
        
    def remove_listener(self, name: str) -> bool:
        """
        移除消息监听器
        
        Args:
            name: 监听器名称
            
        Returns:
            bool: 移除是否成功
        """
        if name not in self._listeners:
            return False
            
        # 停止监听线程
        if name in self._listener_stop_events:
            self._listener_stop_events[name].set()
            
        if name in self._listener_threads:
            thread = self._listener_threads[name]
            if thread.is_alive():
                thread.join(timeout=2.0)
            del self._listener_threads[name]
            
        # 清理资源
        del self._listeners[name]
        if name in self._listener_stop_events:
            del self._listener_stop_events[name]
            
        self.logger.info(f"移除监听器: {name}")
        return True
        
    def _listener_worker(self, 
                        name: str, 
                        connection: Connection, 
                        callback: Callable[[Any], None]) -> None:
        """
        监听器工作线程
        
        Args:
            name: 监听器名称
            connection: 连接对象
            callback: 回调函数
        """
        stop_event = self._listener_stop_events[name]
        
        while not stop_event.is_set():
            try:
                # 检查是否有数据可读
                if connection.poll(1.0):  # 1秒超时
                    message = self.receive(connection, timeout=1.0)
                    if message is not None:
                        try:
                            callback(message)
                        except Exception as e:
                            self.logger.error(f"监听器 '{name}' 处理消息失败: {e}")
                            
            except Exception as e:
                if not stop_event.is_set():
                    self.logger.error(f"监听器 '{name}' 工作线程错误: {e}")
                time.sleep(0.1)
                
        self.logger.debug(f"监听器 '{name}' 工作线程已停止")
        
    def exchange(self, 
                connection1: Connection,
                connection2: Connection,
                message: Any,
                timeout: Optional[float] = None,
                serialize: bool = True) -> Optional[Any]:
        """
        交换消息（发送并接收响应）
        
        Args:
            connection1: 发送连接
            connection2: 接收连接
            message: 要发送的消息
            timeout: 接收超时时间
            serialize: 是否序列化消息
            
        Returns:
            Optional[Any]: 响应消息
        """
        if not self.send(connection1, message, serialize):
            return None
            
        return self.receive(connection2, timeout, serialize)
        
    def get_fileno(self, connection: Connection) -> int:
        """
        获取连接的文件描述符
        
        Args:
            connection: 连接对象
            
        Returns:
            int: 文件描述符
        """
        try:
            return connection.fileno()
        except Exception as e:
            self.logger.error(f"获取文件描述符失败: {e}")
            return -1
            
    def is_readable(self, connection: Connection) -> bool:
        """
        检查连接是否可读
        
        Args:
            connection: 连接对象
            
        Returns:
            bool: 连接是否可读
        """
        try:
            return connection.readable
        except AttributeError:
            return True  # 默认认为可读
        except Exception as e:
            self.logger.error(f"检查可读性失败: {e}")
            return False
            
    def is_writable(self, connection: Connection) -> bool:
        """
        检查连接是否可写
        
        Args:
            connection: 连接对象
            
        Returns:
            bool: 连接是否可写
        """
        try:
            return connection.writable
        except AttributeError:
            return True  # 默认认为可写
        except Exception as e:
            self.logger.error(f"检查可写性失败: {e}")
            return False
            
    def get_stats(self) -> Dict[str, Any]:
        """
        获取通信统计信息
        
        Returns:
            Dict: 统计信息
        """
        return {
            'duplex': self.duplex,
            'is_closed': self._is_closed,
            'message_count': self._message_count,
            'error_count': self._error_count,
            'listeners_count': len(self._listeners),
            'active_listener_threads': sum(1 for t in self._listener_threads.values() if t.is_alive()),
            'conn1_readable': self.is_readable(self.conn1),
            'conn1_writable': self.is_writable(self.conn1),
            'conn2_readable': self.is_readable(self.conn2),
            'conn2_writable': self.is_writable(self.conn2)
        }
        
    def close_connection(self, connection: Connection) -> None:
        """
        关闭指定连接
        
        Args:
            connection: 要关闭的连接
        """
        try:
            connection.close()
            self.logger.debug("连接已关闭")
        except Exception as e:
            self.logger.error(f"关闭连接失败: {e}")
            
    def close(self) -> None:
        """
        关闭所有连接和资源
        """
        if self._is_closed:
            return
            
        self._is_closed = True
        
        # 停止所有监听器
        for name in list(self._listeners.keys()):
            self.remove_listener(name)
            
        # 关闭连接
        try:
            self.conn1.close()
            self.conn2.close()
        except Exception as e:
            self.logger.error(f"关闭连接失败: {e}")
            
        self.logger.info("Pipe通信已关闭")
        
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