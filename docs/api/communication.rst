通信模块 API
=============

本节介绍 liberprocess 的进程间通信(IPC)模块，包括队列通信、管道通信和管理器通信。

队列通信 (QueueCommunication)
-----------------------------

.. automodule:: liberprocess.communication.queue_comm
   :members:
   :undoc-members:
   :show-inheritance:

队列通信提供了基于 multiprocessing.Queue 的进程间通信机制，支持多生产者多消费者模式。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp

   def producer(queue_comm, items):
       """生产者进程"""
       for item in items:
           queue_comm.send(f"Item: {item}")
           print(f"Sent: {item}")
       queue_comm.send(None)  # 结束信号

   def consumer(queue_comm):
       """消费者进程"""
       while True:
           item = queue_comm.receive(timeout=5.0)
           if item is None:
               break
           print(f"Received: {item}")

   def main():
       # 创建队列通信
       queue_comm = lp.QueueCommunication(maxsize=10)
       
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
       
       # 清理资源
       queue_comm.close()

   if __name__ == '__main__':
       main()

主要方法
~~~~~~~~

.. automethod:: liberprocess.communication.queue_comm.QueueCommunication.send
.. automethod:: liberprocess.communication.queue_comm.QueueCommunication.receive
.. automethod:: liberprocess.communication.queue_comm.QueueCommunication.empty
.. automethod:: liberprocess.communication.queue_comm.QueueCommunication.full
.. automethod:: liberprocess.communication.queue_comm.QueueCommunication.qsize
.. automethod:: liberprocess.communication.queue_comm.QueueCommunication.close

高级用法
~~~~~~~~

**批量发送和接收**

.. code-block:: python

   import liberprocess as lp

   queue_comm = lp.QueueCommunication(maxsize=100)
   
   # 批量发送
   messages = [f"Message {i}" for i in range(10)]
   for msg in messages:
       queue_comm.send(msg)
   
   # 批量接收
   received_messages = []
   while not queue_comm.empty():
       msg = queue_comm.receive(timeout=1.0)
       if msg:
           received_messages.append(msg)
   
   print(f"Sent: {len(messages)}, Received: {len(received_messages)}")
   queue_comm.close()

**优先级队列**

.. code-block:: python

   import liberprocess as lp
   from queue import PriorityQueue

   # 注意：这是概念示例，实际实现可能需要自定义
   class PriorityQueueCommunication(lp.QueueCommunication):
       def __init__(self, maxsize=0):
           super().__init__(maxsize)
           # 实际实现需要使用支持优先级的队列
   
   # 发送带优先级的消息
   # queue_comm.send((priority, message))

管道通信 (PipeCommunication)
----------------------------

.. automodule:: liberprocess.communication.pipe_comm
   :members:
   :undoc-members:
   :show-inheritance:

管道通信提供了基于 multiprocessing.Pipe 的双向通信机制，适合两个进程之间的直接通信。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp

   def worker_process(conn):
       """工作进程"""
       # 接收消息
       message = conn.recv()
       print(f"Worker received: {message}")
       
       # 发送响应
       response = f"Processed: {message}"
       conn.send(response)
       
       conn.close()

   def main():
       # 创建管道通信
       pipe_comm = lp.PipeCommunication(duplex=True)
       parent_conn, child_conn = pipe_comm.get_connections()
       
       # 创建工作进程
       worker = mp.Process(
           target=worker_process,
           args=(child_conn,)
       )
       
       # 启动进程
       worker.start()
       
       # 主进程发送消息
       pipe_comm.send(parent_conn, "Hello from parent")
       
       # 接收响应
       response = pipe_comm.receive(parent_conn, timeout=5.0)
       print(f"Parent received: {response}")
       
       # 等待进程完成
       worker.join()
       
       # 清理资源
       pipe_comm.close()

   if __name__ == '__main__':
       main()

主要方法
~~~~~~~~

.. automethod:: liberprocess.communication.pipe_comm.PipeCommunication.get_connections
.. automethod:: liberprocess.communication.pipe_comm.PipeCommunication.send
.. automethod:: liberprocess.communication.pipe_comm.PipeCommunication.receive
.. automethod:: liberprocess.communication.pipe_comm.PipeCommunication.poll
.. automethod:: liberprocess.communication.pipe_comm.PipeCommunication.close

高级用法
~~~~~~~~

**非阻塞通信**

.. code-block:: python

   import liberprocess as lp

   pipe_comm = lp.PipeCommunication(duplex=True)
   conn1, conn2 = pipe_comm.get_connections()
   
   # 检查是否有数据可读
   if pipe_comm.poll(conn1, timeout=0):
       message = pipe_comm.receive(conn1)
       print(f"Received: {message}")
   else:
       print("No data available")
   
   pipe_comm.close()

**大数据传输**

.. code-block:: python

   import liberprocess as lp
   import pickle

   def send_large_data(conn, data):
       """发送大数据"""
       # 序列化数据
       serialized = pickle.dumps(data)
       
       # 分块发送
       chunk_size = 1024 * 1024  # 1MB chunks
       for i in range(0, len(serialized), chunk_size):
           chunk = serialized[i:i + chunk_size]
           conn.send(chunk)
       
       # 发送结束标记
       conn.send(b'END')

   def receive_large_data(conn):
       """接收大数据"""
       chunks = []
       while True:
           chunk = conn.recv()
           if chunk == b'END':
               break
           chunks.append(chunk)
       
       # 重组数据
       serialized = b''.join(chunks)
       return pickle.loads(serialized)

管理器通信 (ManagerCommunication)
---------------------------------

.. automodule:: liberprocess.communication.manager_comm
   :members:
   :undoc-members:
   :show-inheritance:

管理器通信提供了基于 multiprocessing.Manager 的共享对象通信机制，支持共享字典、列表等数据结构。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time

   def worker_process(shared_dict, worker_id):
       """工作进程"""
       # 更新共享字典
       shared_dict[f'worker_{worker_id}'] = {
           'status': 'running',
           'start_time': time.time(),
           'processed_items': 0
       }
       
       # 模拟工作
       for i in range(5):
           time.sleep(0.5)
           shared_dict[f'worker_{worker_id}']['processed_items'] = i + 1
       
       # 标记完成
       shared_dict[f'worker_{worker_id}']['status'] = 'completed'
       shared_dict[f'worker_{worker_id}']['end_time'] = time.time()

   def main():
       # 创建管理器通信
       manager_comm = lp.ManagerCommunication()
       
       # 创建共享字典
       shared_dict = manager_comm.create_shared_dict()
       
       # 创建多个工作进程
       processes = []
       for i in range(3):
           p = mp.Process(
               target=worker_process,
               args=(shared_dict, i)
           )
           processes.append(p)
           p.start()
       
       # 监控进度
       while any(p.is_alive() for p in processes):
           print("\nCurrent status:")
           for key, value in shared_dict.items():
               print(f"  {key}: {value}")
           time.sleep(1)
       
       # 等待所有进程完成
       for p in processes:
           p.join()
       
       # 最终状态
       print("\nFinal status:")
       for key, value in shared_dict.items():
           print(f"  {key}: {value}")
       
       # 清理资源
       manager_comm.close()

   if __name__ == '__main__':
       main()

主要方法
~~~~~~~~

.. automethod:: liberprocess.communication.manager_comm.ManagerCommunication.create_shared_dict
.. automethod:: liberprocess.communication.manager_comm.ManagerCommunication.create_shared_list
.. automethod:: liberprocess.communication.manager_comm.ManagerCommunication.create_shared_lock
.. automethod:: liberprocess.communication.manager_comm.ManagerCommunication.create_shared_event
.. automethod:: liberprocess.communication.manager_comm.ManagerCommunication.close

高级用法
~~~~~~~~

**共享数据结构**

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp

   def producer(shared_list, shared_dict, lock):
       """生产者"""
       with lock:
           for i in range(5):
               item = f"item_{i}"
               shared_list.append(item)
               shared_dict['produced'] = shared_dict.get('produced', 0) + 1

   def consumer(shared_list, shared_dict, lock):
       """消费者"""
       while True:
           with lock:
               if shared_list:
                   item = shared_list.pop(0)
                   shared_dict['consumed'] = shared_dict.get('consumed', 0) + 1
                   print(f"Consumed: {item}")
               elif shared_dict.get('produced', 0) > 0 and not shared_list:
                   break

   def main():
       manager_comm = lp.ManagerCommunication()
       
       # 创建共享对象
       shared_list = manager_comm.create_shared_list()
       shared_dict = manager_comm.create_shared_dict()
       lock = manager_comm.create_lock()
       
       # 创建进程
       producer_proc = mp.Process(
           target=producer,
           args=(shared_list, shared_dict, lock)
       )
       consumer_proc = mp.Process(
           target=consumer,
           args=(shared_list, shared_dict, lock)
       )
       
       # 启动进程
       producer_proc.start()
       consumer_proc.start()
       
       # 等待完成
       producer_proc.join()
       consumer_proc.join()
       
       print(f"Final stats: {dict(shared_dict)}")
       manager_comm.close()

   if __name__ == '__main__':
       main()

**事件同步**

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time

   def waiter(event, name):
       """等待事件的进程"""
       print(f"{name} waiting for event...")
       event.wait()
       print(f"{name} received event!")

   def setter(event):
       """设置事件的进程"""
       time.sleep(2)
       print("Setting event...")
       event.set()

   def main():
       manager_comm = lp.ManagerCommunication()
       event = manager_comm.create_event()
       
       # 创建进程
       processes = []
       for i in range(3):
           p = mp.Process(target=waiter, args=(event, f"Waiter-{i}"))
           processes.append(p)
           p.start()
       
       setter_proc = mp.Process(target=setter, args=(event,))
       setter_proc.start()
       
       # 等待所有进程完成
       for p in processes:
           p.join()
       setter_proc.join()
       
       manager_comm.close()

   if __name__ == '__main__':
       main()

通信机制比较
------------

不同通信机制的特点和适用场景：

.. list-table:: 通信机制比较
   :header-rows: 1
   :widths: 20 25 25 30

   * - 通信方式
     - 适用场景
     - 优点
     - 缺点
   * - Queue
     - 多生产者多消费者
     - 线程安全，支持阻塞
     - 内存开销较大
   * - Pipe
     - 两进程直接通信
     - 速度快，开销小
     - 仅支持两个端点
   * - Manager
     - 共享复杂数据结构
     - 功能强大，易用
     - 性能开销最大

性能优化建议
------------

1. **选择合适的通信机制**
   - 简单数据交换：使用 Pipe
   - 生产者-消费者模式：使用 Queue
   - 复杂共享状态：使用 Manager

2. **减少通信频率**
   - 批量发送数据
   - 使用缓冲区
   - 避免频繁的小数据传输

3. **数据序列化优化**
   - 使用高效的序列化格式
   - 压缩大数据
   - 避免传输不必要的数据

4. **内存管理**
   - 及时清理通信对象
   - 避免内存泄漏
   - 监控内存使用

错误处理
--------

.. code-block:: python

   import liberprocess as lp
   from queue import Empty, Full

   queue_comm = lp.QueueCommunication(maxsize=1)
   
   try:
       # 发送数据
       queue_comm.send("data1")
       queue_comm.send("data2", timeout=1.0)  # 可能超时
   
   except Full:
       print("Queue is full")
   
   try:
       # 接收数据
       data = queue_comm.receive(timeout=1.0)
   
   except Empty:
       print("No data available")
   
   except Exception as e:
       print(f"Communication error: {e}")
   
   finally:
       queue_comm.close()

最佳实践
--------

1. **资源管理**
   - 始终在 finally 块中清理通信对象
   - 使用上下文管理器（如果支持）
   - 避免资源泄漏

2. **错误处理**
   - 处理超时异常
   - 检查通信状态
   - 实现重试机制

3. **性能监控**
   - 监控队列大小
   - 测量通信延迟
   - 分析吞吐量

4. **安全考虑**
   - 验证接收的数据
   - 避免反序列化不可信数据
   - 实现访问控制