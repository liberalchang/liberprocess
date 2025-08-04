快速开始
========

本指南将帮助您快速上手 liberprocess 库，通过简单的示例了解主要功能。

安装
----

使用 pip 安装 liberprocess：

.. code-block:: bash

   pip install liberprocess

或者从源码安装：

.. code-block:: bash

   git clone https://github.com/liberalchang/liberprocess.git
   cd liberprocess
   pip install -e .

验证安装
~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   print(f"liberprocess version: {lp.__version__}")

第一个程序
----------

让我们从一个简单的进程创建示例开始：

.. code-block:: python

   import liberprocess as lp
   import time

   def worker_function(name, duration):
       """简单的工作函数"""
       print(f"Worker {name} started")
       time.sleep(duration)
       print(f"Worker {name} finished")
       return f"Result from {name}"

   def main():
       # 创建进程管理器
       manager = lp.ProcessManager()
       
       try:
           # 创建进程
           manager.create_process(
               name="worker1",
               target=worker_function,
               args=("Alice", 2)
           )
           
           # 启动进程
           print("Starting process...")
           manager.start_process("worker1")
           
           # 等待进程完成
           result = manager.wait_for_process("worker1")
           print(f"Process result: {result}")
           
       finally:
           # 清理资源
           manager.cleanup()

   if __name__ == '__main__':
       main()

运行这个程序，您应该看到类似的输出：

.. code-block:: text

   Starting process...
   Worker Alice started
   Worker Alice finished
   Process result: Result from Alice

核心概念
--------

进程管理器 (ProcessManager)
~~~~~~~~~~~~~~~~~~~~~~~~~~~

进程管理器是 liberprocess 的核心组件，负责创建、启动、停止和监控进程。

.. code-block:: python

   import liberprocess as lp

   # 创建进程管理器
   manager = lp.ProcessManager()
   
   # 创建多个进程
   for i in range(3):
       manager.create_process(
           name=f"worker_{i}",
           target=worker_function,
           args=(f"Worker-{i}", 1)
       )
   
   # 启动所有进程
   for i in range(3):
       manager.start_process(f"worker_{i}")
   
   # 等待所有进程完成
   for i in range(3):
       result = manager.wait_for_process(f"worker_{i}")
       print(f"Worker {i} result: {result}")
   
   manager.cleanup()

进程池 (ProcessPool)
~~~~~~~~~~~~~~~~~~~~

进程池提供了更高效的并行任务执行方式：

.. code-block:: python

   import liberprocess as lp
   from concurrent.futures import as_completed

   def compute_square(x):
       """计算平方"""
       return x * x

   def main():
       # 创建进程池
       pool = lp.ProcessPool(processes=4)
       
       try:
           # 提交任务
           futures = []
           for i in range(10):
               future = pool.submit(compute_square, i)
               futures.append(future)
           
           # 获取结果
           results = []
           for future in as_completed(futures):
               result = future.result()
               results.append(result)
           
           print(f"Results: {sorted(results)}")
           
       finally:
           pool.close()

   if __name__ == '__main__':
       main()

进程间通信
----------

队列通信 (QueueCommunication)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

队列通信适合多生产者多消费者场景：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time

   def producer(queue_comm, items):
       """生产者进程"""
       for item in items:
           queue_comm.send(f"Item: {item}")
           print(f"Produced: {item}")
           time.sleep(0.5)
       queue_comm.send(None)  # 结束信号

   def consumer(queue_comm):
       """消费者进程"""
       while True:
           item = queue_comm.receive(timeout=5.0)
           if item is None:
               break
           print(f"Consumed: {item}")

   def main():
       # 创建队列通信
       queue_comm = lp.QueueCommunication(maxsize=10)
       
       try:
           # 创建进程
           producer_proc = mp.Process(
               target=producer,
               args=(queue_comm, range(5))
           )
           consumer_proc = mp.Process(
               target=consumer,
               args=(queue_comm,)
           )
           
           # 启动进程
           producer_proc.start()
           consumer_proc.start()
           
           # 等待完成
           producer_proc.join()
           consumer_proc.join()
           
       finally:
           queue_comm.close()

   if __name__ == '__main__':
       main()

管道通信 (PipeCommunication)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

管道通信适合两个进程之间的直接通信：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp

   def worker_process(conn):
       """工作进程"""
       # 接收任务
       task = conn.recv()
       print(f"Worker received task: {task}")
       
       # 处理任务
       result = task.upper() if isinstance(task, str) else str(task)
       
       # 发送结果
       conn.send(f"Processed: {result}")
       conn.close()

   def main():
       # 创建管道通信
       pipe_comm = lp.PipeCommunication(duplex=True)
       parent_conn, child_conn = pipe_comm.get_connections()
       
       try:
           # 创建工作进程
           worker = mp.Process(
               target=worker_process,
               args=(child_conn,)
           )
           worker.start()
           
           # 发送任务
           pipe_comm.send(parent_conn, "hello world")
           
           # 接收结果
           result = pipe_comm.receive(parent_conn, timeout=5.0)
           print(f"Received result: {result}")
           
           worker.join()
           
       finally:
           pipe_comm.close()

   if __name__ == '__main__':
       main()

进程监控
--------

监控进程状态和资源使用：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import os

   def cpu_intensive_task():
       """CPU密集型任务"""
       start = time.time()
       while time.time() - start < 5:
           sum(i * i for i in range(1000))

   def main():
       # 创建进程监控器
       monitor = lp.ProcessMonitor()
       
       # 启动一个进程
       process = mp.Process(target=cpu_intensive_task)
       process.start()
       
       print(f"Monitoring process {process.pid}")
       
       # 监控进程
       while process.is_alive():
           info = monitor.get_process_info(process.pid)
           if info:
               print(f"CPU: {info['cpu_percent']:5.1f}%, "
                     f"Memory: {info['memory_info']['rss']/1024/1024:5.1f}MB")
           time.sleep(1)
       
       process.join()
       print("Process monitoring completed")

   if __name__ == '__main__':
       main()

数据序列化
----------

在进程间传输复杂数据：

.. code-block:: python

   import liberprocess as lp
   from datetime import datetime

   def main():
       # 创建序列化器
       serializer = lp.DataSerializer()
       
       # 复杂数据结构
       data = {
           'user_id': 12345,
           'name': 'John Doe',
           'scores': [85, 92, 78, 96],
           'metadata': {
               'created_at': datetime.now().isoformat(),
               'version': '1.0'
           }
       }
       
       # JSON序列化
       json_data = serializer.serialize(data, format='json')
       print(f"JSON serialized: {json_data}")
       
       # 反序列化
       restored_data = serializer.deserialize(json_data, format='json')
       print(f"Data restored: {restored_data == data}")
       
       # Pickle序列化（支持更多Python对象）
       pickle_data = serializer.serialize(data, format='pickle')
       print(f"Pickle size: {len(pickle_data)} bytes")

   if __name__ == '__main__':
       main()

数据验证
--------

验证进程间传输的数据：

.. code-block:: python

   import liberprocess as lp

   def main():
       # 创建验证器
       validator = lp.DataValidator()
       
       # 定义验证规则
       user_schema = {
           'name': {'type': str, 'min_length': 1},
           'age': {'type': int, 'min': 0, 'max': 150},
           'email': {'type': str, 'pattern': r'^[\w\.-]+@[\w\.-]+\.\w+$'}
       }
       
       # 测试数据
       valid_user = {
           'name': 'Alice',
           'age': 25,
           'email': 'alice@example.com'
       }
       
       invalid_user = {
           'name': '',  # 空名称
           'age': -5,   # 负年龄
           'email': 'invalid-email'
       }
       
       # 验证数据
       print(f"Valid user: {validator.validate(valid_user, user_schema)}")
       print(f"Invalid user: {validator.validate(invalid_user, user_schema)}")

   if __name__ == '__main__':
       main()

完整示例：数据处理管道
--------------------

结合多个组件创建一个完整的数据处理管道：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import random

   def data_generator(queue_comm, count):
       """数据生成器"""
       for i in range(count):
           data = {
               'id': i,
               'value': random.randint(1, 100),
               'timestamp': time.time()
           }
           queue_comm.send(data)
           time.sleep(0.1)
       queue_comm.send(None)  # 结束信号

   def data_processor(input_queue, output_queue, validator, serializer):
       """数据处理器"""
       schema = {
           'id': {'type': int, 'min': 0},
           'value': {'type': int, 'min': 1, 'max': 100},
           'timestamp': {'type': float}
       }
       
       while True:
           data = input_queue.receive(timeout=5.0)
           if data is None:
               break
           
           # 验证数据
           if validator.validate(data, schema):
               # 处理数据
               processed_data = {
                   'id': data['id'],
                   'squared_value': data['value'] ** 2,
                   'processed_at': time.time()
               }
               
               # 序列化并发送
               serialized = serializer.serialize(processed_data, format='json')
               output_queue.send(serialized)
           else:
               print(f"Invalid data: {data}")
       
       output_queue.send(None)  # 结束信号

   def data_collector(queue_comm, serializer):
       """数据收集器"""
       results = []
       while True:
           serialized_data = queue_comm.receive(timeout=5.0)
           if serialized_data is None:
               break
           
           # 反序列化数据
           data = serializer.deserialize(serialized_data, format='json')
           results.append(data)
       
       print(f"Collected {len(results)} processed items")
       return results

   def main():
       # 创建组件
       input_queue = lp.QueueCommunication(maxsize=20)
       output_queue = lp.QueueCommunication(maxsize=20)
       validator = lp.DataValidator()
       serializer = lp.DataSerializer()
       
       try:
           # 创建进程
           generator = mp.Process(
               target=data_generator,
               args=(input_queue, 10)
           )
           
           processor = mp.Process(
               target=data_processor,
               args=(input_queue, output_queue, validator, serializer)
           )
           
           collector = mp.Process(
               target=data_collector,
               args=(output_queue, serializer)
           )
           
           # 启动进程
           print("Starting data processing pipeline...")
           generator.start()
           processor.start()
           collector.start()
           
           # 等待完成
           generator.join()
           processor.join()
           collector.join()
           
           print("Data processing pipeline completed")
           
       finally:
           input_queue.close()
           output_queue.close()

   if __name__ == '__main__':
       main()

性能监控示例
------------

监控整个应用的性能：

.. code-block:: python

   import liberprocess as lp
   import time

   def main():
       # 创建性能收集器
       collector = lp.PerformanceCollector()
       
       print("System Performance Monitoring")
       print("=" * 40)
       
       for i in range(10):
           # 收集系统性能数据
           perf_data = collector.collect_system_performance()
           
           print(f"Time {i+1:2d}: "
                 f"CPU {perf_data['cpu_percent']:5.1f}%, "
                 f"Memory {perf_data['memory_percent']:5.1f}%, "
                 f"Disk {perf_data['disk_usage']['percent']:5.1f}%")
           
           time.sleep(1)

   if __name__ == '__main__':
       main()

常见问题
--------

**Q: 为什么我的进程没有启动？**

A: 确保您的代码在 ``if __name__ == '__main__':`` 保护下运行，特别是在 Windows 上。

**Q: 如何处理进程间的异常？**

A: 使用 try-except 块包装您的工作函数，并通过通信机制传递错误信息。

**Q: 进程池的最佳大小是多少？**

A: 对于CPU密集型任务，使用CPU核心数；对于I/O密集型任务，可以使用2-4倍的CPU核心数。

**Q: 如何在不同操作系统上确保兼容性？**

A: 使用 'spawn' 启动方法，避免使用不可序列化的对象作为参数。

下一步
------

现在您已经了解了 liberprocess 的基本用法，可以：

1. 查看 :doc:`tutorial` 了解更详细的教程
2. 浏览 :doc:`examples` 查看更多实际应用示例
3. 参考 :doc:`api/core` 了解完整的API文档
4. 阅读 :doc:`development/architecture` 了解内部架构

如果遇到问题，请查看 :doc:`faq` 或在 GitHub 上提交 Issue。