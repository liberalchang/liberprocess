multiprocessing 和 psutil 集成指南
=====================================

本指南详细介绍了如何在 liberprocess 项目中使用 Python 标准库 multiprocessing 和第三方库 psutil，
帮助开发者更好地理解和应用这两个强大的库进行并发处理和系统监控。

.. contents:: 目录
   :local:
   :depth: 2

multiprocessing 基础
====================

multiprocessing 是 Python 标准库中用于并行处理的核心模块，它允许您创建多个进程来并行执行任务，
从而充分利用多核CPU的性能。

核心概念
--------

进程 (Process)
~~~~~~~~~~~~~~

进程是程序执行的基本单位，每个进程都有独立的内存空间。

.. code-block:: python

   import multiprocessing
   import time
   
   def worker_task(name, duration):
       """工作进程函数"""
       print(f"进程 {name} 开始执行，PID: {multiprocessing.current_process().pid}")
       time.sleep(duration)
       print(f"进程 {name} 执行完成")
       return f"结果来自 {name}"
   
   def create_process_example():
       """创建进程示例"""
       # 创建进程
       process = multiprocessing.Process(
           target=worker_task, 
           args=("Worker-1", 2)
       )
       
       # 启动进程
       process.start()
       
       # 等待进程完成
       process.join()
       
       print(f"进程退出码: {process.exitcode}")

进程池 (Pool)
~~~~~~~~~~~~~

进程池允许您管理多个工作进程，自动分配任务。

.. code-block:: python

   import multiprocessing
   
   def cpu_intensive_task(n):
       """CPU密集型任务"""
       result = sum(i * i for i in range(n))
       return result
   
   def pool_example():
       """进程池示例"""
       # 创建进程池，使用CPU核心数
       with multiprocessing.Pool(processes=multiprocessing.cpu_count()) as pool:
           # 准备任务数据
           tasks = [100000, 200000, 300000, 400000]
           
           # 并行执行任务
           results = pool.map(cpu_intensive_task, tasks)
           
           print(f"计算结果: {results}")

进程间通信 (IPC)
~~~~~~~~~~~~~~~~

队列 (Queue)
^^^^^^^^^^^^

队列是进程间通信的常用方式，支持FIFO操作。

.. code-block:: python

   import multiprocessing
   import time
   
   def producer(queue, items):
       """生产者进程"""
       for item in items:
           queue.put(item)
           print(f"生产: {item}")
           time.sleep(0.1)
       queue.put(None)  # 结束信号
   
   def consumer(queue):
       """消费者进程"""
       while True:
           item = queue.get()
           if item is None:
               break
           print(f"消费: {item}")
           time.sleep(0.2)
   
   def queue_example():
       """队列通信示例"""
       # 创建队列
       queue = multiprocessing.Queue()
       
       # 创建生产者和消费者进程
       producer_process = multiprocessing.Process(
           target=producer, 
           args=(queue, range(5))
       )
       consumer_process = multiprocessing.Process(
           target=consumer, 
           args=(queue,)
       )
       
       # 启动进程
       producer_process.start()
       consumer_process.start()
       
       # 等待完成
       producer_process.join()
       consumer_process.join()

管道 (Pipe)
^^^^^^^^^^^

管道提供双向通信通道。

.. code-block:: python

   import multiprocessing
   
   def sender(conn, messages):
       """发送者进程"""
       for msg in messages:
           conn.send(msg)
           print(f"发送: {msg}")
       conn.close()
   
   def receiver(conn):
       """接收者进程"""
       while True:
           try:
               msg = conn.recv()
               print(f"接收: {msg}")
           except EOFError:
               break
   
   def pipe_example():
       """管道通信示例"""
       # 创建管道
       parent_conn, child_conn = multiprocessing.Pipe()
       
       # 创建进程
       sender_process = multiprocessing.Process(
           target=sender, 
           args=(child_conn, ["Hello", "World", "Python"])
       )
       receiver_process = multiprocessing.Process(
           target=receiver, 
           args=(parent_conn,)
       )
       
       # 启动进程
       sender_process.start()
       receiver_process.start()
       
       # 等待完成
       sender_process.join()
       parent_conn.close()
       receiver_process.join()

共享内存
~~~~~~~~

共享内存允许多个进程访问同一块内存区域。

.. code-block:: python

   import multiprocessing
   import time
   
   def worker_with_shared_data(shared_value, shared_array, lock, worker_id):
       """使用共享数据的工作进程"""
       for i in range(5):
           with lock:
               # 修改共享值
               shared_value.value += 1
               # 修改共享数组
               shared_array[worker_id] = shared_value.value
               print(f"Worker {worker_id}: 共享值 = {shared_value.value}")
           time.sleep(0.1)
   
   def shared_memory_example():
       """共享内存示例"""
       # 创建共享数据
       shared_value = multiprocessing.Value('i', 0)  # 整数类型
       shared_array = multiprocessing.Array('i', range(4))  # 整数数组
       lock = multiprocessing.Lock()  # 锁
       
       # 创建多个进程
       processes = []
       for i in range(4):
           p = multiprocessing.Process(
               target=worker_with_shared_data,
               args=(shared_value, shared_array, lock, i)
           )
           processes.append(p)
           p.start()
       
       # 等待所有进程完成
       for p in processes:
           p.join()
       
       print(f"最终共享值: {shared_value.value}")
       print(f"最终共享数组: {list(shared_array)}")

psutil 系统监控
===============

psutil 是一个跨平台的系统和进程监控库，提供了获取系统信息和管理进程的强大功能。

系统信息获取
------------

CPU 信息
~~~~~~~~

.. code-block:: python

   import psutil
   import time
   
   def get_cpu_info():
       """获取CPU信息"""
       # CPU核心数
       print(f"物理CPU核心数: {psutil.cpu_count(logical=False)}")
       print(f"逻辑CPU核心数: {psutil.cpu_count(logical=True)}")
       
       # CPU使用率
       print(f"总体CPU使用率: {psutil.cpu_percent(interval=1)}%")
       
       # 每个核心的使用率
       cpu_percents = psutil.cpu_percent(interval=1, percpu=True)
       for i, percent in enumerate(cpu_percents):
           print(f"CPU核心{i}: {percent}%")
       
       # CPU频率
       cpu_freq = psutil.cpu_freq()
       if cpu_freq:
           print(f"CPU频率: {cpu_freq.current:.2f} MHz")

内存信息
~~~~~~~~

.. code-block:: python

   import psutil
   
   def get_memory_info():
       """获取内存信息"""
       # 虚拟内存
       virtual_memory = psutil.virtual_memory()
       print(f"总内存: {virtual_memory.total / (1024**3):.2f} GB")
       print(f"可用内存: {virtual_memory.available / (1024**3):.2f} GB")
       print(f"内存使用率: {virtual_memory.percent}%")
       
       # 交换内存
       swap_memory = psutil.swap_memory()
       print(f"交换内存总量: {swap_memory.total / (1024**3):.2f} GB")
       print(f"交换内存使用率: {swap_memory.percent}%")

磁盘信息
~~~~~~~~

.. code-block:: python

   import psutil
   
   def get_disk_info():
       """获取磁盘信息"""
       # 磁盘分区
       partitions = psutil.disk_partitions()
       for partition in partitions:
           print(f"设备: {partition.device}")
           print(f"挂载点: {partition.mountpoint}")
           print(f"文件系统: {partition.fstype}")
           
           try:
               # 磁盘使用情况
               disk_usage = psutil.disk_usage(partition.mountpoint)
               print(f"  总空间: {disk_usage.total / (1024**3):.2f} GB")
               print(f"  已使用: {disk_usage.used / (1024**3):.2f} GB")
               print(f"  可用空间: {disk_usage.free / (1024**3):.2f} GB")
               print(f"  使用率: {(disk_usage.used / disk_usage.total) * 100:.1f}%")
           except PermissionError:
               print("  权限不足，无法获取使用情况")
           print()

网络信息
~~~~~~~~

.. code-block:: python

   import psutil
   
   def get_network_info():
       """获取网络信息"""
       # 网络接口统计
       net_io = psutil.net_io_counters()
       print(f"总发送字节: {net_io.bytes_sent / (1024**2):.2f} MB")
       print(f"总接收字节: {net_io.bytes_recv / (1024**2):.2f} MB")
       
       # 每个接口的统计
       net_io_per_nic = psutil.net_io_counters(pernic=True)
       for interface, stats in net_io_per_nic.items():
           print(f"接口 {interface}:")
           print(f"  发送: {stats.bytes_sent / (1024**2):.2f} MB")
           print(f"  接收: {stats.bytes_recv / (1024**2):.2f} MB")
       
       # 网络连接
       connections = psutil.net_connections()
       print(f"\n活跃网络连接数: {len(connections)}")

进程监控
--------

进程信息获取
~~~~~~~~~~~~

.. code-block:: python

   import psutil
   import os
   
   def get_process_info(pid=None):
       """获取进程信息"""
       if pid is None:
           pid = os.getpid()  # 当前进程
       
       try:
           process = psutil.Process(pid)
           
           print(f"进程ID: {process.pid}")
           print(f"进程名称: {process.name()}")
           print(f"进程状态: {process.status()}")
           print(f"创建时间: {process.create_time()}")
           
           # CPU使用率
           cpu_percent = process.cpu_percent(interval=1)
           print(f"CPU使用率: {cpu_percent}%")
           
           # 内存使用
           memory_info = process.memory_info()
           print(f"内存使用: {memory_info.rss / (1024**2):.2f} MB")
           
           # 打开的文件
           try:
               open_files = process.open_files()
               print(f"打开的文件数: {len(open_files)}")
           except psutil.AccessDenied:
               print("无权限访问打开的文件信息")
           
       except psutil.NoSuchProcess:
           print(f"进程 {pid} 不存在")
       except psutil.AccessDenied:
           print(f"无权限访问进程 {pid}")

进程管理
~~~~~~~~

.. code-block:: python

   import psutil
   import time
   
   def monitor_processes_by_name(process_name):
       """按名称监控进程"""
       processes = []
       for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
           if proc.info['name'] and process_name.lower() in proc.info['name'].lower():
               processes.append(proc)
       
       if not processes:
           print(f"未找到名称包含 '{process_name}' 的进程")
           return
       
       print(f"找到 {len(processes)} 个匹配的进程:")
       for proc in processes:
           try:
               print(f"PID: {proc.pid}, 名称: {proc.name()}, "
                     f"CPU: {proc.cpu_percent()}%, "
                     f"内存: {proc.memory_info().rss / (1024**2):.2f} MB")
           except (psutil.NoSuchProcess, psutil.AccessDenied):
               print(f"进程 {proc.pid} 已终止或无权限访问")
   
   def terminate_process_by_pid(pid):
       """按PID终止进程"""
       try:
           process = psutil.Process(pid)
           process.terminate()  # 发送终止信号
           
           # 等待进程终止
           try:
               process.wait(timeout=5)
               print(f"进程 {pid} 已正常终止")
           except psutil.TimeoutExpired:
               # 强制杀死进程
               process.kill()
               print(f"进程 {pid} 已强制终止")
               
       except psutil.NoSuchProcess:
           print(f"进程 {pid} 不存在")
       except psutil.AccessDenied:
           print(f"无权限终止进程 {pid}")

liberprocess 集成应用
====================

结合 liberprocess、multiprocessing 和 psutil 的实际应用示例。

高性能数据处理系统
------------------

.. code-block:: python

   import liberprocess as lp
   import multiprocessing
   import psutil
   import time
   import json
   from typing import List, Dict, Any
   
   class PerformanceMonitor:
       """性能监控器"""
       
       def __init__(self):
           self.start_time = time.time()
           self.initial_memory = psutil.virtual_memory().used
       
       def get_system_stats(self) -> Dict[str, Any]:
           """获取系统统计信息"""
           current_memory = psutil.virtual_memory().used
           return {
               'cpu_percent': psutil.cpu_percent(interval=0.1),
               'memory_used_mb': current_memory / (1024**2),
               'memory_increase_mb': (current_memory - self.initial_memory) / (1024**2),
               'elapsed_time': time.time() - self.start_time,
               'active_processes': len(psutil.pids())
           }
   
   def data_processing_worker(data_chunk: List[int], worker_id: int) -> Dict[str, Any]:
       """数据处理工作函数"""
       start_time = time.time()
       process = psutil.Process()
       
       # 模拟数据处理
       result = {
           'worker_id': worker_id,
           'processed_count': len(data_chunk),
           'sum': sum(data_chunk),
           'average': sum(data_chunk) / len(data_chunk) if data_chunk else 0,
           'max_value': max(data_chunk) if data_chunk else 0,
           'min_value': min(data_chunk) if data_chunk else 0
       }
       
       # 添加性能信息
       end_time = time.time()
       result.update({
           'processing_time': end_time - start_time,
           'cpu_percent': process.cpu_percent(),
           'memory_mb': process.memory_info().rss / (1024**2),
           'pid': process.pid
       })
       
       return result
   
   def run_high_performance_processing():
       """运行高性能数据处理示例"""
       print("=== 高性能数据处理系统 ===")
       
       # 初始化性能监控
       monitor = PerformanceMonitor()
       
       # 准备大量数据
       total_data = list(range(1000000))  # 100万个数据点
       chunk_size = 50000  # 每个进程处理5万个数据点
       data_chunks = [total_data[i:i+chunk_size] for i in range(0, len(total_data), chunk_size)]
       
       print(f"数据总量: {len(total_data):,}")
       print(f"数据块数量: {len(data_chunks)}")
       print(f"每块大小: {chunk_size:,}")
       
       # 使用 liberprocess 创建进程池
       pool_manager = lp.ProcessPool(max_workers=multiprocessing.cpu_count())
       
       try:
           print(f"\n使用 {multiprocessing.cpu_count()} 个进程开始处理...")
           
           # 提交所有任务
           futures = []
           for i, chunk in enumerate(data_chunks):
               future = pool_manager.submit(data_processing_worker, chunk, i)
               futures.append(future)
           
           # 收集结果并监控性能
           results = []
           for i, future in enumerate(futures):
               result = future.result()
               results.append(result)
               
               # 每处理几个任务就输出一次性能统计
               if (i + 1) % 5 == 0 or i == len(futures) - 1:
                   stats = monitor.get_system_stats()
                   print(f"进度: {i+1}/{len(futures)}, "
                         f"CPU: {stats['cpu_percent']:.1f}%, "
                         f"内存: {stats['memory_used_mb']:.1f}MB, "
                         f"耗时: {stats['elapsed_time']:.2f}s")
           
           # 汇总结果
           total_processed = sum(r['processed_count'] for r in results)
           total_sum = sum(r['sum'] for r in results)
           avg_processing_time = sum(r['processing_time'] for r in results) / len(results)
           
           final_stats = monitor.get_system_stats()
           
           print(f"\n=== 处理完成 ===")
           print(f"总处理数据量: {total_processed:,}")
           print(f"数据总和: {total_sum:,}")
           print(f"平均处理时间: {avg_processing_time:.3f}s")
           print(f"总耗时: {final_stats['elapsed_time']:.2f}s")
           print(f"内存增长: {final_stats['memory_increase_mb']:.1f}MB")
           print(f"平均CPU使用率: {final_stats['cpu_percent']:.1f}%")
           
       finally:
           pool_manager.shutdown()
   
   # 运行示例
   if __name__ == "__main__":
       run_high_performance_processing()

实时系统监控
------------

.. code-block:: python

   import liberprocess as lp
   import psutil
   import time
   import json
   from datetime import datetime
   from typing import Dict, List
   
   class SystemMonitor:
       """系统监控器"""
       
       def __init__(self, monitor_interval: float = 1.0):
           self.monitor_interval = monitor_interval
           self.monitoring = False
           self.data_history: List[Dict] = []
       
       def collect_system_data(self) -> Dict:
           """收集系统数据"""
           timestamp = datetime.now().isoformat()
           
           # CPU信息
           cpu_percent = psutil.cpu_percent(interval=0.1)
           cpu_count = psutil.cpu_count()
           
           # 内存信息
           memory = psutil.virtual_memory()
           
           # 磁盘信息
           disk = psutil.disk_usage('/')
           
           # 网络信息
           network = psutil.net_io_counters()
           
           # 进程信息
           process_count = len(psutil.pids())
           
           return {
               'timestamp': timestamp,
               'cpu': {
                   'percent': cpu_percent,
                   'count': cpu_count
               },
               'memory': {
                   'total_gb': memory.total / (1024**3),
                   'used_gb': memory.used / (1024**3),
                   'available_gb': memory.available / (1024**3),
                   'percent': memory.percent
               },
               'disk': {
                   'total_gb': disk.total / (1024**3),
                   'used_gb': disk.used / (1024**3),
                   'free_gb': disk.free / (1024**3),
                   'percent': (disk.used / disk.total) * 100
               },
               'network': {
                   'bytes_sent_mb': network.bytes_sent / (1024**2),
                   'bytes_recv_mb': network.bytes_recv / (1024**2)
               },
               'processes': {
                   'count': process_count
               }
           }
       
       def monitor_worker(self, queue: multiprocessing.Queue):
           """监控工作进程"""
           while self.monitoring:
               try:
                   data = self.collect_system_data()
                   queue.put(data)
                   time.sleep(self.monitor_interval)
               except Exception as e:
                   queue.put({'error': str(e)})
                   break
       
       def start_monitoring(self) -> multiprocessing.Queue:
           """开始监控"""
           self.monitoring = True
           queue = multiprocessing.Queue()
           
           # 使用 liberprocess 创建监控进程
           monitor_process = lp.ProcessCreator.create_process(
               target=self.monitor_worker,
               args=(queue,)
           )
           monitor_process.start()
           
           return queue, monitor_process
       
       def stop_monitoring(self):
           """停止监控"""
           self.monitoring = False
   
   def run_system_monitoring_demo():
       """运行系统监控演示"""
       print("=== 实时系统监控演示 ===")
       
       monitor = SystemMonitor(monitor_interval=2.0)
       queue, monitor_process = monitor.start_monitoring()
       
       try:
           print("开始监控系统状态 (按 Ctrl+C 停止)...\n")
           
           data_points = 0
           while data_points < 10:  # 监控10个数据点
               try:
                   # 获取监控数据
                   data = queue.get(timeout=5)
                   
                   if 'error' in data:
                       print(f"监控错误: {data['error']}")
                       break
                   
                   data_points += 1
                   
                   # 显示监控信息
                   print(f"[{data['timestamp']}]")
                   print(f"  CPU: {data['cpu']['percent']:.1f}% ({data['cpu']['count']} 核心)")
                   print(f"  内存: {data['memory']['used_gb']:.1f}GB / {data['memory']['total_gb']:.1f}GB ({data['memory']['percent']:.1f}%)")
                   print(f"  磁盘: {data['disk']['used_gb']:.1f}GB / {data['disk']['total_gb']:.1f}GB ({data['disk']['percent']:.1f}%)")
                   print(f"  网络: 发送 {data['network']['bytes_sent_mb']:.1f}MB, 接收 {data['network']['bytes_recv_mb']:.1f}MB")
                   print(f"  进程数: {data['processes']['count']}")
                   print()
                   
               except Exception as e:
                   print(f"获取监控数据时出错: {e}")
                   break
       
       finally:
           # 停止监控
           monitor.stop_monitoring()
           monitor_process.terminate()
           monitor_process.join()
           print("监控已停止")
   
   # 运行演示
   if __name__ == "__main__":
       run_system_monitoring_demo()

常见问题解答
============

multiprocessing 相关问题
------------------------

如何避免进程僵死？
~~~~~~~~~~~~~~~~~~

**问题**: 进程创建后无法正常结束，变成僵尸进程。

**解决方案**:

.. code-block:: python

   import multiprocessing
   import signal
   import time
   
   def safe_process_management():
       """安全的进程管理"""
       def worker_with_timeout():
           # 设置进程超时处理
           def timeout_handler(signum, frame):
               raise TimeoutError("进程执行超时")
           
           signal.signal(signal.SIGALRM, timeout_handler)
           signal.alarm(10)  # 10秒超时
           
           try:
               # 执行实际工作
               time.sleep(5)
               print("工作完成")
           except TimeoutError:
               print("进程超时，正在清理...")
           finally:
               signal.alarm(0)  # 取消超时
       
       # 创建进程
       process = multiprocessing.Process(target=worker_with_timeout)
       process.start()
       
       # 使用 join 和超时
       process.join(timeout=15)
       
       if process.is_alive():
           print("进程仍在运行，强制终止")
           process.terminate()
           process.join()
       
       print(f"进程退出码: {process.exitcode}")

如何优化进程间通信？
~~~~~~~~~~~~~~~~~~~~

**问题**: 进程间通信效率低下。

**解决方案**:

.. code-block:: python

   import multiprocessing
   import pickle
   import time
   
   def optimize_ipc():
       """优化进程间通信"""
       
       # 1. 使用合适的队列大小
       queue = multiprocessing.Queue(maxsize=100)
       
       # 2. 批量传输数据
       def batch_sender(queue, data_list, batch_size=10):
           for i in range(0, len(data_list), batch_size):
               batch = data_list[i:i+batch_size]
               queue.put(batch)
       
       # 3. 使用共享内存减少数据复制
       shared_array = multiprocessing.Array('i', range(1000))
       
       # 4. 选择合适的序列化方法
       def custom_serializer(data):
           # 对于简单数据类型，直接传输
           if isinstance(data, (int, float, str)):
               return data
           # 对于复杂数据，使用pickle
           return pickle.dumps(data)

psutil 相关问题
---------------

如何处理权限问题？
~~~~~~~~~~~~~~~~~~

**问题**: 在某些系统上访问进程信息时遇到权限错误。

**解决方案**:

.. code-block:: python

   import psutil
   
   def safe_process_access(pid):
       """安全访问进程信息"""
       try:
           process = psutil.Process(pid)
           
           # 基本信息（通常不需要特殊权限）
           basic_info = {
               'pid': process.pid,
               'name': process.name(),
               'status': process.status()
           }
           
           # 需要权限的信息
           try:
               basic_info['cpu_percent'] = process.cpu_percent()
           except psutil.AccessDenied:
               basic_info['cpu_percent'] = 'N/A (权限不足)'
           
           try:
               basic_info['memory_info'] = process.memory_info()
           except psutil.AccessDenied:
               basic_info['memory_info'] = 'N/A (权限不足)'
           
           try:
               basic_info['open_files'] = len(process.open_files())
           except psutil.AccessDenied:
               basic_info['open_files'] = 'N/A (权限不足)'
           
           return basic_info
           
       except psutil.NoSuchProcess:
           return {'error': f'进程 {pid} 不存在'}
       except Exception as e:
           return {'error': f'访问进程 {pid} 时出错: {e}'}

如何监控大量进程？
~~~~~~~~~~~~~~~~~~

**问题**: 需要同时监控数百个进程的性能。

**解决方案**:

.. code-block:: python

   import psutil
   import time
   from collections import defaultdict
   
   class BatchProcessMonitor:
       """批量进程监控器"""
       
       def __init__(self):
           self.process_cache = {}
       
       def monitor_processes_efficiently(self, target_pids=None):
           """高效监控多个进程"""
           if target_pids is None:
               # 监控所有进程
               target_pids = psutil.pids()
           
           results = defaultdict(dict)
           
           # 批量获取进程信息
           for pid in target_pids:
               try:
                   if pid not in self.process_cache:
                       self.process_cache[pid] = psutil.Process(pid)
                   
                   process = self.process_cache[pid]
                   
                   # 只获取必要的信息
                   results[pid] = {
                       'name': process.name(),
                       'cpu_percent': process.cpu_percent(),
                       'memory_rss': process.memory_info().rss
                   }
                   
               except (psutil.NoSuchProcess, psutil.AccessDenied):
                   # 清理缓存中不存在的进程
                   if pid in self.process_cache:
                       del self.process_cache[pid]
                   continue
           
           return dict(results)

性能优化建议
============

multiprocessing 性能优化
------------------------

1. **选择合适的进程数量**
   
   .. code-block:: python
   
      import multiprocessing
      
      # CPU密集型任务：使用CPU核心数
      cpu_workers = multiprocessing.cpu_count()
      
      # I/O密集型任务：可以使用更多进程
      io_workers = multiprocessing.cpu_count() * 2

2. **减少进程创建开销**
   
   .. code-block:: python
   
      # 使用进程池而不是频繁创建进程
      with multiprocessing.Pool() as pool:
          results = pool.map(worker_function, data_list)

3. **优化数据传输**
   
   .. code-block:: python
   
      # 使用共享内存减少数据复制
      shared_data = multiprocessing.Array('d', large_data_array)

psutil 性能优化
---------------

1. **缓存进程对象**
   
   .. code-block:: python
   
      # 避免重复创建Process对象
      process_cache = {}
      
      def get_process(pid):
          if pid not in process_cache:
              process_cache[pid] = psutil.Process(pid)
          return process_cache[pid]

2. **批量获取信息**
   
   .. code-block:: python
   
      # 一次性获取多个属性
      attrs = ['pid', 'name', 'cpu_percent', 'memory_info']
      for proc in psutil.process_iter(attrs):
          print(proc.info)

3. **设置合适的采样间隔**
   
   .. code-block:: python
   
      # CPU使用率需要间隔时间计算
      cpu_percent = psutil.cpu_percent(interval=1)  # 1秒间隔

总结
====

本指南详细介绍了 multiprocessing 和 psutil 在 liberprocess 项目中的应用：

- **multiprocessing**: 提供了强大的并行处理能力，包括进程创建、进程池、进程间通信和共享内存
- **psutil**: 提供了全面的系统监控功能，包括CPU、内存、磁盘、网络和进程监控
- **集成应用**: 展示了如何结合 liberprocess、multiprocessing 和 psutil 构建高性能的数据处理和监控系统
- **最佳实践**: 提供了性能优化建议和常见问题的解决方案

通过合理使用这些工具，您可以构建出高效、稳定的并发处理和系统监控应用。

.. note::
   在实际应用中，请根据具体需求选择合适的并发模式和监控策略，
   并注意处理异常情况和资源清理，确保系统的稳定性和可靠性。