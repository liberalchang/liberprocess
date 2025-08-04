# -*- coding: utf-8 -*-
"""
liberprocess.communication.queue_comm - 基于Queue的进程间通信

实现基于multiprocessing.Queue的进程间通信机制。
支持消息发送、接收、广播和优先级队列等功能。
"""

import time
import queue
import threading
import multiprocessing
from typing import Any, Dict, List, Optional, Callable, Union
from multiprocessing import Queue, JoinableQueue
from queue import Empty, Full
from threading import Thread, Event

from ..utils.logger import Logger
from ..utils.serializer import DataSerializer


class QueueCommunication:
    """
    基于Queue的进程间通信类
    
    提供进程间的消息传递功能，支持同步和异步通信模式。
    包含消息发送、接收、广播和监听等功能。
    """
    
    def __init__(self, 
                 maxsize: int = 0,
                 joinable: bool = False,
                 logger: Optional[Logger] = None,
                 serializer: Optional[DataSerializer] = None):
        """
        初始化Queue通信
        
        Args:
            maxsize: 队列最大大小，0表示无限制
            joinable: 是否使用JoinableQueue
            logger: 日志记录器
            serializer: 数据序列化器
        """
        self.logger = logger or Logger().get_logger()
        self.serializer = serializer or DataSerializer()
        self.maxsize = maxsize
        self.joinable = joinable
        
        # 创建队列
        if joinable:
            self.queue = JoinableQueue(maxsize=maxsize)
        else:
            self.queue = Queue(maxsize=maxsize)
            
        # 通信状态
        self._is_closed = False
        self._message_count = 0
        self._error_count = 0
        
        # 监听器
        self._listeners: Dict[str, Callable] = {}
        self._listener_thread: Optional[Thread] = None
        self._listener_stop_event = Event()
        
        self.logger.info(f"Queue通信初始化完成 (maxsize: {maxsize}, joinable: {joinable})")
        
    def send(self, 
             message: Any, 
             timeout: Optional[float] = None,
             serialize: bool = True) -> bool:
        """
        发送消息
        
        Args:
            message: 要发送的消息
            timeout: 超时时间（秒）
            serialize: 是否序列化消息
            
        Returns:
            bool: 发送是否成功
        """
        if self._is_closed:
            self.logger.error("Queue已关闭，无法发送消息")
            return False
            
        try:
            # 序列化消息
            if serialize:
                serialized_message = self.serializer.serialize(message)
            else:
                serialized_message = message
                
            # 发送消息
            if timeout is None:
                self.queue.put(serialized_message)
            else:
                self.queue.put(serialized_message, timeout=timeout)
                
            self._message_count += 1
            self.logger.debug(f"消息发送成功 (总计: {self._message_count})")
            return True
            
        except Full:
            self.logger.warning("队列已满，消息发送失败")
            self._error_count += 1
            return False
        except Exception as e:
            self.logger.error(f"发送消息失败: {e}")
            self._error_count += 1
            return False
            
    def receive(self, 
                timeout: Optional[float] = None,
                deserialize: bool = True) -> Optional[Any]:
        """
        接收消息
        
        Args:
            timeout: 超时时间（秒）
            deserialize: 是否反序列化消息
            
        Returns:
            Optional[Any]: 接收到的消息，超时或错误时返回None
        """
        if self._is_closed:
            self.logger.error("Queue已关闭，无法接收消息")
            return None
            
        try:
            # 接收消息
            if timeout is None:
                serialized_message = self.queue.get()
            else:
                serialized_message = self.queue.get(timeout=timeout)
                
            # 反序列化消息
            if deserialize:
                message = self.serializer.deserialize(serialized_message)
            else:
                message = serialized_message
                
            # 如果是JoinableQueue，标记任务完成
            if self.joinable:
                self.queue.task_done()
                
            self.logger.debug("消息接收成功")
            return message
            
        except Empty:
            self.logger.debug("接收消息超时")
            return None
        except Exception as e:
            self.logger.error(f"接收消息失败: {e}")
            self._error_count += 1
            return None
            
    def send_nowait(self, message: Any, serialize: bool = True) -> bool:
        """
        非阻塞发送消息
        
        Args:
            message: 要发送的消息
            serialize: 是否序列化消息
            
        Returns:
            bool: 发送是否成功
        """
        if self._is_closed:
            return False
            
        try:
            if serialize:
                serialized_message = self.serializer.serialize(message)
            else:
                serialized_message = message
                
            self.queue.put_nowait(serialized_message)
            self._message_count += 1
            return True
            
        except Full:
            self.logger.warning("队列已满，非阻塞发送失败")
            return False
        except Exception as e:
            self.logger.error(f"非阻塞发送失败: {e}")
            self._error_count += 1
            return False
            
    def receive_nowait(self, deserialize: bool = True) -> Optional[Any]:
        """
        非阻塞接收消息
        
        Args:
            deserialize: 是否反序列化消息
            
        Returns:
            Optional[Any]: 接收到的消息，队列为空时返回None
        """
        if self._is_closed:
            return None
            
        try:
            serialized_message = self.queue.get_nowait()
            
            if deserialize:
                message = self.serializer.deserialize(serialized_message)
            else:
                message = serialized_message
                
            if self.joinable:
                self.queue.task_done()
                
            return message
            
        except Empty:
            return None
        except Exception as e:
            self.logger.error(f"非阻塞接收失败: {e}")
            self._error_count += 1
            return None
            
    def send_batch(self, messages: List[Any], serialize: bool = True) -> int:
        """
        批量发送消息
        
        Args:
            messages: 消息列表
            serialize: 是否序列化消息
            
        Returns:
            int: 成功发送的消息数量
        """
        success_count = 0
        
        for message in messages:
            if self.send_nowait(message, serialize):
                success_count += 1
            else:
                break  # 队列满时停止发送
                
        self.logger.info(f"批量发送完成: {success_count}/{len(messages)}")
        return success_count
        
    def receive_batch(self, 
                     count: int, 
                     timeout: Optional[float] = None,
                     deserialize: bool = True) -> List[Any]:
        """
        批量接收消息
        
        Args:
            count: 要接收的消息数量
            timeout: 每个消息的超时时间
            deserialize: 是否反序列化消息
            
        Returns:
            List[Any]: 接收到的消息列表
        """
        messages = []
        
        for _ in range(count):
            message = self.receive(timeout, deserialize)
            if message is not None:
                messages.append(message)
            else:
                break  # 超时或错误时停止接收
                
        self.logger.info(f"批量接收完成: {len(messages)}/{count}")
        return messages
        
    def add_listener(self, name: str, callback: Callable[[Any], None]) -> None:
        """
        添加消息监听器
        
        Args:
            name: 监听器名称
            callback: 回调函数
        """
        self._listeners[name] = callback
        self.logger.info(f"添加监听器: {name}")
        
        # 启动监听线程
        if not self._listener_thread or not self._listener_thread.is_alive():
            self._start_listener_thread()
            
    def remove_listener(self, name: str) -> bool:
        """
        移除消息监听器
        
        Args:
            name: 监听器名称
            
        Returns:
            bool: 移除是否成功
        """
        if name in self._listeners:
            del self._listeners[name]
            self.logger.info(f"移除监听器: {name}")
            
            # 如果没有监听器了，停止监听线程
            if not self._listeners:
                self._stop_listener_thread()
                
            return True
        return False
        
    def _start_listener_thread(self) -> None:
        """
        启动监听线程
        """
        if self._listener_thread and self._listener_thread.is_alive():
            return
            
        self._listener_stop_event.clear()
        self._listener_thread = Thread(target=self._listener_worker, daemon=True)
        self._listener_thread.start()
        self.logger.info("监听线程已启动")
        
    def _stop_listener_thread(self) -> None:
        """
        停止监听线程
        """
        if self._listener_thread and self._listener_thread.is_alive():
            self._listener_stop_event.set()
            self._listener_thread.join(timeout=2.0)
            self.logger.info("监听线程已停止")
            
    def _listener_worker(self) -> None:
        """
        监听器工作线程
        """
        while not self._listener_stop_event.is_set():
            try:
                message = self.receive(timeout=1.0)
                if message is not None:
                    # 调用所有监听器
                    for name, callback in self._listeners.items():
                        try:
                            callback(message)
                        except Exception as e:
                            self.logger.error(f"监听器 '{name}' 处理消息失败: {e}")
                            
            except Exception as e:
                self.logger.error(f"监听器工作线程错误: {e}")
                time.sleep(0.1)
                
    def empty(self) -> bool:
        """
        检查队列是否为空
        
        Returns:
            bool: 队列是否为空
        """
        return self.queue.empty()
        
    def qsize(self) -> int:
        """
        获取队列大小
        
        Returns:
            int: 队列中的消息数量
        """
        try:
            return self.queue.qsize()
        except NotImplementedError:
            # 某些平台不支持qsize
            return -1
            
    def full(self) -> bool:
        """
        检查队列是否已满
        
        Returns:
            bool: 队列是否已满
        """
        return self.queue.full()
        
    def join(self, timeout: Optional[float] = None) -> bool:
        """
        等待所有任务完成（仅适用于JoinableQueue）
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            bool: 是否成功等待
        """
        if not self.joinable:
            self.logger.warning("非JoinableQueue不支持join操作")
            return False
            
        try:
            if timeout is None:
                self.queue.join()
            else:
                # JoinableQueue.join()不支持timeout，使用轮询方式
                start_time = time.time()
                while time.time() - start_time < timeout:
                    if self.queue.empty():
                        return True
                    time.sleep(0.1)
                return False
                
            return True
            
        except Exception as e:
            self.logger.error(f"join操作失败: {e}")
            return False
            
    def get_stats(self) -> Dict[str, Any]:
        """
        获取通信统计信息
        
        Returns:
            Dict: 统计信息
        """
        return {
            'maxsize': self.maxsize,
            'joinable': self.joinable,
            'is_closed': self._is_closed,
            'message_count': self._message_count,
            'error_count': self._error_count,
            'queue_size': self.qsize(),
            'is_empty': self.empty(),
            'is_full': self.full(),
            'listeners_count': len(self._listeners),
            'listener_thread_alive': self._listener_thread.is_alive() if self._listener_thread else False
        }
        
    def clear(self) -> int:
        """
        清空队列
        
        Returns:
            int: 清除的消息数量
        """
        count = 0
        
        while not self.empty():
            try:
                self.queue.get_nowait()
                if self.joinable:
                    self.queue.task_done()
                count += 1
            except Empty:
                break
            except Exception as e:
                self.logger.error(f"清空队列时出错: {e}")
                break
                
        self.logger.info(f"队列已清空，移除 {count} 条消息")
        return count
        
    def close(self) -> None:
        """
        关闭通信
        """
        if self._is_closed:
            return
            
        self._is_closed = True
        
        # 停止监听线程
        self._stop_listener_thread()
        
        # 清空监听器
        self._listeners.clear()
        
        # 关闭队列
        try:
            self.queue.close()
            self.queue.join_thread()
        except Exception as e:
            self.logger.error(f"关闭队列失败: {e}")
            
        self.logger.info("Queue通信已关闭")
        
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