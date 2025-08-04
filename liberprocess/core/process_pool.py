# -*- coding: utf-8 -*-
"""
liberprocess.core.process_pool - 进程池管理模块

基于multiprocessing.Pool实现的进程池类，支持任务提交、结果获取和进程池管理。
提供同步和异步任务执行、批量任务处理和进程池监控功能。
"""

import time
import multiprocessing
from typing import Any, Callable, Dict, List, Optional, Tuple, Union, Iterator
from multiprocessing import Pool
from multiprocessing.pool import AsyncResult
from concurrent.futures import as_completed
from threading import Lock

from ..utils.logger import Logger
from ..utils.validator import DataValidator


class ProcessPool:
    """
    进程池管理器
    
    基于multiprocessing.Pool的高级封装，提供任务提交、结果获取、
    进程池监控和资源管理等功能。
    """
    
    def __init__(self, 
                 processes: Optional[int] = None,
                 initializer: Optional[Callable] = None,
                 initargs: Tuple = (),
                 maxtasksperchild: Optional[int] = None,
                 logger: Optional[Logger] = None,
                 validator: Optional[DataValidator] = None):
        """
        初始化进程池
        
        Args:
            processes: 进程数量，默认为CPU核心数
            initializer: 初始化函数
            initargs: 初始化函数参数
            maxtasksperchild: 每个子进程最大任务数
            logger: 日志记录器
            validator: 数据校验器
        """
        self.logger = logger or Logger().get_logger()
        self.validator = validator or DataValidator()
        
        # 进程池配置
        self.processes = processes or multiprocessing.cpu_count()
        self.initializer = initializer
        self.initargs = initargs
        self.maxtasksperchild = maxtasksperchild
        
        # 进程池状态
        self._pool: Optional[Pool] = None
        self._is_closed = False
        self._is_terminated = False
        self._lock = Lock()
        
        # 任务管理
        self._tasks: Dict[str, AsyncResult] = {}
        self._task_counter = 0
        self._completed_tasks = 0
        self._failed_tasks = 0
        
        # 统计信息
        self.created_time = time.time()
        
        # 创建进程池
        self._create_pool()
        
    def _create_pool(self) -> None:
        """
        创建进程池
        """
        try:
            self._pool = Pool(
                processes=self.processes,
                initializer=self.initializer,
                initargs=self.initargs,
                maxtasksperchild=self.maxtasksperchild
            )
            
            self.logger.info(f"进程池创建成功 (进程数: {self.processes})")
            
        except Exception as e:
            self.logger.error(f"创建进程池失败: {e}")
            raise RuntimeError(f"进程池创建失败: {e}")
            
    def _generate_task_id(self) -> str:
        """
        生成任务ID
        
        Returns:
            str: 任务ID
        """
        with self._lock:
            self._task_counter += 1
            return f"task_{self._task_counter}_{int(time.time() * 1000)}"
            
    def submit(self, 
               func: Callable,
               args: Tuple = (),
               kwargs: Dict[str, Any] = None,
               task_id: Optional[str] = None) -> str:
        """
        提交异步任务
        
        Args:
            func: 目标函数
            args: 位置参数
            kwargs: 关键字参数
            task_id: 自定义任务ID
            
        Returns:
            str: 任务ID
            
        Raises:
            RuntimeError: 进程池已关闭
            ValueError: 参数验证失败
        """
        if self._is_closed or self._is_terminated:
            raise RuntimeError("进程池已关闭")
            
        # 参数校验
        if not callable(func):
            raise ValueError("func必须是可调用对象")
            
        task_id = task_id or self._generate_task_id()
        kwargs = kwargs or {}
        
        try:
            # 提交任务
            if kwargs:
                async_result = self._pool.apply_async(func, args, kwargs)
            else:
                async_result = self._pool.apply_async(func, args)
                
            # 保存任务信息
            with self._lock:
                self._tasks[task_id] = async_result
                
            self.logger.debug(f"任务 '{task_id}' 提交成功")
            return task_id
            
        except Exception as e:
            self.logger.error(f"提交任务 '{task_id}' 失败: {e}")
            raise RuntimeError(f"任务提交失败: {e}")
            
    def submit_batch(self, 
                    func: Callable,
                    args_list: List[Tuple],
                    kwargs_list: Optional[List[Dict[str, Any]]] = None) -> List[str]:
        """
        批量提交任务
        
        Args:
            func: 目标函数
            args_list: 参数列表
            kwargs_list: 关键字参数列表
            
        Returns:
            List[str]: 任务ID列表
        """
        if kwargs_list and len(args_list) != len(kwargs_list):
            raise ValueError("args_list和kwargs_list长度必须相同")
            
        task_ids = []
        kwargs_list = kwargs_list or [{}] * len(args_list)
        
        for i, args in enumerate(args_list):
            kwargs = kwargs_list[i]
            task_id = self.submit(func, args, kwargs)
            task_ids.append(task_id)
            
        self.logger.info(f"批量提交 {len(task_ids)} 个任务")
        return task_ids
        
    def get_result(self, task_id: str, timeout: Optional[float] = None) -> Any:
        """
        获取任务结果
        
        Args:
            task_id: 任务ID
            timeout: 超时时间（秒）
            
        Returns:
            Any: 任务结果
            
        Raises:
            KeyError: 任务不存在
            TimeoutError: 超时
        """
        if task_id not in self._tasks:
            raise KeyError(f"任务 '{task_id}' 不存在")
            
        async_result = self._tasks[task_id]
        
        try:
            result = async_result.get(timeout=timeout)
            
            # 更新统计
            with self._lock:
                self._completed_tasks += 1
                del self._tasks[task_id]
                
            self.logger.debug(f"任务 '{task_id}' 完成")
            return result
            
        except multiprocessing.TimeoutError:
            self.logger.warning(f"任务 '{task_id}' 超时")
            raise TimeoutError(f"任务 '{task_id}' 超时")
        except Exception as e:
            # 更新统计
            with self._lock:
                self._failed_tasks += 1
                del self._tasks[task_id]
                
            self.logger.error(f"任务 '{task_id}' 失败: {e}")
            raise
            
    def get_results(self, task_ids: List[str], timeout: Optional[float] = None) -> List[Any]:
        """
        批量获取任务结果
        
        Args:
            task_ids: 任务ID列表
            timeout: 每个任务的超时时间
            
        Returns:
            List[Any]: 结果列表
        """
        results = []
        
        for task_id in task_ids:
            try:
                result = self.get_result(task_id, timeout)
                results.append(result)
            except Exception as e:
                self.logger.error(f"获取任务 '{task_id}' 结果失败: {e}")
                results.append(None)
                
        return results
        
    def is_ready(self, task_id: str) -> bool:
        """
        检查任务是否完成
        
        Args:
            task_id: 任务ID
            
        Returns:
            bool: 任务是否完成
        """
        if task_id not in self._tasks:
            return False
            
        return self._tasks[task_id].ready()
        
    def is_successful(self, task_id: str) -> bool:
        """
        检查任务是否成功完成
        
        Args:
            task_id: 任务ID
            
        Returns:
            bool: 任务是否成功
        """
        if task_id not in self._tasks:
            return False
            
        async_result = self._tasks[task_id]
        return async_result.ready() and async_result.successful()
        
    def wait_for_tasks(self, task_ids: List[str], timeout: Optional[float] = None) -> List[str]:
        """
        等待任务完成
        
        Args:
            task_ids: 任务ID列表
            timeout: 总超时时间
            
        Returns:
            List[str]: 已完成的任务ID列表
        """
        completed = []
        start_time = time.time()
        
        while task_ids and (timeout is None or time.time() - start_time < timeout):
            for task_id in task_ids[:]:
                if self.is_ready(task_id):
                    completed.append(task_id)
                    task_ids.remove(task_id)
                    
            if task_ids:
                time.sleep(0.1)  # 短暂休眠避免CPU占用过高
                
        return completed
        
    def map(self, func: Callable, iterable: List[Any], chunksize: Optional[int] = None) -> List[Any]:
        """
        映射函数到可迭代对象（同步）
        
        Args:
            func: 目标函数
            iterable: 可迭代对象
            chunksize: 块大小
            
        Returns:
            List[Any]: 结果列表
        """
        if self._is_closed or self._is_terminated:
            raise RuntimeError("进程池已关闭")
            
        try:
            results = self._pool.map(func, iterable, chunksize)
            
            with self._lock:
                self._completed_tasks += len(iterable)
                
            self.logger.info(f"map操作完成，处理 {len(iterable)} 个项目")
            return results
            
        except Exception as e:
            with self._lock:
                self._failed_tasks += len(iterable)
                
            self.logger.error(f"map操作失败: {e}")
            raise
            
    def map_async(self, 
                  func: Callable, 
                  iterable: List[Any], 
                  chunksize: Optional[int] = None,
                  callback: Optional[Callable] = None,
                  error_callback: Optional[Callable] = None) -> str:
        """
        异步映射函数到可迭代对象
        
        Args:
            func: 目标函数
            iterable: 可迭代对象
            chunksize: 块大小
            callback: 成功回调函数
            error_callback: 错误回调函数
            
        Returns:
            str: 任务ID
        """
        if self._is_closed or self._is_terminated:
            raise RuntimeError("进程池已关闭")
            
        task_id = self._generate_task_id()
        
        try:
            async_result = self._pool.map_async(
                func, iterable, chunksize, callback, error_callback
            )
            
            with self._lock:
                self._tasks[task_id] = async_result
                
            self.logger.info(f"异步map操作提交，任务ID: {task_id}")
            return task_id
            
        except Exception as e:
            self.logger.error(f"异步map操作失败: {e}")
            raise
            
    def starmap(self, func: Callable, iterable: List[Tuple], chunksize: Optional[int] = None) -> List[Any]:
        """
        星号映射函数（同步）
        
        Args:
            func: 目标函数
            iterable: 参数元组列表
            chunksize: 块大小
            
        Returns:
            List[Any]: 结果列表
        """
        if self._is_closed or self._is_terminated:
            raise RuntimeError("进程池已关闭")
            
        try:
            results = self._pool.starmap(func, iterable, chunksize)
            
            with self._lock:
                self._completed_tasks += len(iterable)
                
            self.logger.info(f"starmap操作完成，处理 {len(iterable)} 个项目")
            return results
            
        except Exception as e:
            with self._lock:
                self._failed_tasks += len(iterable)
                
            self.logger.error(f"starmap操作失败: {e}")
            raise
            
    def get_pool_info(self) -> Dict[str, Any]:
        """
        获取进程池信息
        
        Returns:
            Dict: 进程池信息
        """
        return {
            'processes': self.processes,
            'maxtasksperchild': self.maxtasksperchild,
            'is_closed': self._is_closed,
            'is_terminated': self._is_terminated,
            'created_time': self.created_time,
            'uptime': time.time() - self.created_time,
            'pending_tasks': len(self._tasks),
            'completed_tasks': self._completed_tasks,
            'failed_tasks': self._failed_tasks,
            'total_tasks': self._completed_tasks + self._failed_tasks + len(self._tasks)
        }
        
    def get_pending_tasks(self) -> List[str]:
        """
        获取待处理任务列表
        
        Returns:
            List[str]: 任务ID列表
        """
        return list(self._tasks.keys())
        
    def cancel_task(self, task_id: str) -> bool:
        """
        取消任务（如果可能）
        
        Args:
            task_id: 任务ID
            
        Returns:
            bool: 是否成功取消
        """
        if task_id not in self._tasks:
            return False
            
        try:
            # 注意：multiprocessing.Pool的AsyncResult没有cancel方法
            # 这里只能从任务列表中移除，但进程可能仍在执行
            with self._lock:
                del self._tasks[task_id]
                
            self.logger.info(f"任务 '{task_id}' 已从队列中移除")
            return True
            
        except Exception as e:
            self.logger.error(f"取消任务 '{task_id}' 失败: {e}")
            return False
            
    def close(self) -> None:
        """
        关闭进程池（不再接受新任务）
        """
        if not self._is_closed and self._pool:
            self._pool.close()
            self._is_closed = True
            self.logger.info("进程池已关闭")
            
    def terminate(self) -> None:
        """
        终止进程池（立即停止所有进程）
        """
        if not self._is_terminated and self._pool:
            self._pool.terminate()
            self._is_terminated = True
            self.logger.info("进程池已终止")
            
    def join(self, timeout: Optional[float] = None) -> None:
        """
        等待所有工作进程退出
        
        Args:
            timeout: 超时时间（秒）
        """
        if self._pool:
            if timeout:
                # multiprocessing.Pool.join()不支持timeout参数
                # 这里使用简单的轮询方式实现超时
                start_time = time.time()
                while time.time() - start_time < timeout:
                    try:
                        self._pool.join()
                        break
                    except:
                        time.sleep(0.1)
            else:
                self._pool.join()
                
            self.logger.info("所有工作进程已退出")
            
    def restart(self) -> None:
        """
        重启进程池
        """
        self.logger.info("重启进程池")
        
        # 关闭当前进程池
        if self._pool:
            self.close()
            self.join(timeout=5.0)
            
        # 重置状态
        self._is_closed = False
        self._is_terminated = False
        self._tasks.clear()
        
        # 创建新进程池
        self._create_pool()
        
    def __enter__(self):
        """上下文管理器入口"""
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
        self.join()
        
    def __del__(self):
        """析构函数"""
        try:
            if self._pool and not self._is_terminated:
                self.terminate()
        except:
            pass