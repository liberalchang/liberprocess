详细教程
========

本教程将深入介绍 liberprocess 库的各个组件，通过实际示例帮助您掌握高级用法。

.. contents:: 目录
   :local:
   :depth: 2

进程管理深入
------------

进程生命周期管理
~~~~~~~~~~~~~~~~

liberprocess 提供了完整的进程生命周期管理功能：

.. code-block:: python

   import liberprocess as lp
   import time
   import signal
   import os

   def long_running_task(name, duration):
       """长时间运行的任务"""
       print(f"Task {name} started (PID: {os.getpid()})")
       
       # 设置信号处理
       def signal_handler(signum, frame):
           print(f"Task {name} received signal {signum}")
           raise KeyboardInterrupt("Task interrupted")
       
       signal.signal(signal.SIGTERM, signal_handler)
       
       try:
           for i in range(duration):
               print(f"Task {name} working... {i+1}/{duration}")
               time.sleep(1)
           print(f"Task {name} completed successfully")
           return f"Result from {name}"
       except KeyboardInterrupt:
           print(f"Task {name} was interrupted")
           return f"Interrupted result from {name}"

   def main():
       manager = lp.ProcessManager()
       
       try:
           # 创建进程
           manager.create_process(
               name="long_task",
               target=long_running_task,
               args=("LongTask", 10)
           )
           
           # 启动进程
           manager.start_process("long_task")
           
           # 等待一段时间后终止进程
           time.sleep(3)
           print("Terminating process...")
           manager.terminate_process("long_task")
           
           # 等待进程结束
           result = manager.wait_for_process("long_task", timeout=5)
           print(f"Process result: {result}")
           
       finally:
           manager.cleanup()

   if __name__ == '__main__':
       main()

进程状态监控
~~~~~~~~~~~~

监控进程状态和健康状况：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import random

   def unstable_worker(worker_id):
       """不稳定的工作进程"""
       print(f"Worker {worker_id} started")
       
       # 随机决定是否崩溃
       if random.random() < 0.3:
           print(f"Worker {worker_id} crashed!")
           raise Exception(f"Worker {worker_id} encountered an error")
       
       # 正常工作
       for i in range(5):
           print(f"Worker {worker_id} processing item {i}")
           time.sleep(1)
       
       print(f"Worker {worker_id} completed")
       return f"Success from worker {worker_id}"

   def main():
       manager = lp.ProcessManager()
       monitor = lp.ProcessMonitor()
       
       worker_count = 3
       
       try:
           # 创建多个工作进程
           for i in range(worker_count):
               manager.create_process(
                   name=f"worker_{i}",
                   target=unstable_worker,
                   args=(i,)
               )
           
           # 启动所有进程
           for i in range(worker_count):
               manager.start_process(f"worker_{i}")
           
           # 监控进程状态
           while True:
               active_processes = 0
               
               for i in range(worker_count):
                   process_name = f"worker_{i}"
                   status = manager.get_process_status(process_name)
                   
                   if status == 'running':
                       active_processes += 1
                       # 获取进程信息
                       process = manager.get_process(process_name)
                       if process:
                           info = monitor.get_process_info(process.pid)
                           if info:
                               print(f"Worker {i}: CPU {info['cpu_percent']:.1f}%, "
                                     f"Memory {info['memory_info']['rss']/1024/1024:.1f}MB")
                   elif status == 'terminated':
                       print(f"Worker {i} has terminated")
                   elif status == 'failed':
                       print(f"Worker {i} has failed")
               
               if active_processes == 0:
                   break
               
               time.sleep(1)
           
           # 收集结果
           for i in range(worker_count):
               try:
                   result = manager.wait_for_process(f"worker_{i}", timeout=1)
                   print(f"Worker {i} result: {result}")
               except Exception as e:
                   print(f"Worker {i} error: {e}")
           
       finally:
           manager.cleanup()

   if __name__ == '__main__':
       main()

高级进程池用法
--------------

动态进程池
~~~~~~~~~~

根据负载动态调整进程池大小：

.. code-block:: python

   import liberprocess as lp
   import time
   import random
   from concurrent.futures import as_completed

   def cpu_intensive_task(task_id, complexity):
       """CPU密集型任务"""
       start_time = time.time()
       
       # 模拟不同复杂度的计算
       result = 0
       for i in range(complexity * 1000000):
           result += i * i
       
       end_time = time.time()
       return {
           'task_id': task_id,
           'result': result % 1000000,
           'duration': end_time - start_time,
           'complexity': complexity
       }

   class DynamicProcessPool:
       def __init__(self, min_processes=2, max_processes=8):
           self.min_processes = min_processes
           self.max_processes = max_processes
           self.current_processes = min_processes
           self.pool = lp.ProcessPool(processes=self.current_processes)
           self.task_queue = []
           self.active_tasks = 0
           
       def submit_task(self, func, *args, **kwargs):
           """提交任务"""
           future = self.pool.submit(func, *args, **kwargs)
           self.active_tasks += 1
           return future
       
       def adjust_pool_size(self):
           """根据负载调整池大小"""
           queue_size = len(self.task_queue)
           
           # 如果队列积压严重且未达到最大进程数，增加进程
           if (queue_size > self.current_processes * 2 and 
               self.current_processes < self.max_processes):
               
               new_size = min(self.current_processes + 1, self.max_processes)
               print(f"Scaling up pool from {self.current_processes} to {new_size}")
               
               # 重新创建进程池
               self.pool.close()
               self.current_processes = new_size
               self.pool = lp.ProcessPool(processes=self.current_processes)
           
           # 如果负载较轻且超过最小进程数，减少进程
           elif (queue_size == 0 and self.active_tasks < self.current_processes // 2 and
                 self.current_processes > self.min_processes):
               
               new_size = max(self.current_processes - 1, self.min_processes)
               print(f"Scaling down pool from {self.current_processes} to {new_size}")
               
               # 重新创建进程池
               self.pool.close()
               self.current_processes = new_size
               self.pool = lp.ProcessPool(processes=self.current_processes)
       
       def close(self):
           """关闭进程池"""
           self.pool.close()

   def main():
       dynamic_pool = DynamicProcessPool(min_processes=2, max_processes=6)
       
       try:
           # 提交不同复杂度的任务
           futures = []
           
           # 第一批：轻量任务
           print("Submitting light tasks...")
           for i in range(5):
               future = dynamic_pool.submit_task(
                   cpu_intensive_task, 
                   i, 
                   random.randint(1, 3)
               )
               futures.append(future)
           
           time.sleep(2)
           dynamic_pool.adjust_pool_size()
           
           # 第二批：重量任务
           print("Submitting heavy tasks...")
           for i in range(5, 15):
               future = dynamic_pool.submit_task(
                   cpu_intensive_task, 
                   i, 
                   random.randint(5, 10)
               )
               futures.append(future)
           
           time.sleep(2)
           dynamic_pool.adjust_pool_size()
           
           # 收集结果
           results = []
           for future in as_completed(futures):
               result = future.result()
               results.append(result)
               dynamic_pool.active_tasks -= 1
               print(f"Task {result['task_id']} completed in {result['duration']:.2f}s")
           
           # 最终调整
           dynamic_pool.adjust_pool_size()
           
           print(f"All tasks completed. Total results: {len(results)}")
           
       finally:
           dynamic_pool.close()

   if __name__ == '__main__':
       main()

进程池错误处理
~~~~~~~~~~~~~~

处理进程池中的异常和错误：

.. code-block:: python

   import liberprocess as lp
   import random
   import time
   from concurrent.futures import as_completed, TimeoutError

   def unreliable_task(task_id):
       """不可靠的任务，可能失败"""
       print(f"Task {task_id} started")
       
       # 随机延迟
       delay = random.uniform(0.5, 3.0)
       time.sleep(delay)
       
       # 随机失败
       failure_chance = random.random()
       if failure_chance < 0.2:
           raise ValueError(f"Task {task_id} failed with random error")
       elif failure_chance < 0.3:
           raise TimeoutError(f"Task {task_id} timed out")
       elif failure_chance < 0.4:
           raise RuntimeError(f"Task {task_id} encountered runtime error")
       
       result = task_id * task_id
       print(f"Task {task_id} completed successfully")
       return result

   def robust_task_executor(task_ids, max_retries=3, timeout=5.0):
       """健壮的任务执行器"""
       pool = lp.ProcessPool(processes=4)
       
       successful_results = {}
       failed_tasks = {}
       
       try:
           for task_id in task_ids:
               retries = 0
               success = False
               
               while retries < max_retries and not success:
                   try:
                       print(f"Attempting task {task_id} (attempt {retries + 1})")
                       
                       # 提交任务
                       future = pool.submit(unreliable_task, task_id)
                       
                       # 等待结果（带超时）
                       result = future.result(timeout=timeout)
                       
                       successful_results[task_id] = result
                       success = True
                       print(f"Task {task_id} succeeded on attempt {retries + 1}")
                       
                   except TimeoutError:
                       retries += 1
                       print(f"Task {task_id} timed out (attempt {retries})")
                       if retries >= max_retries:
                           failed_tasks[task_id] = "Timeout after max retries"
                   
                   except (ValueError, RuntimeError) as e:
                       retries += 1
                       print(f"Task {task_id} failed: {e} (attempt {retries})")
                       if retries >= max_retries:
                           failed_tasks[task_id] = str(e)
                   
                   except Exception as e:
                       retries += 1
                       print(f"Task {task_id} unexpected error: {e} (attempt {retries})")
                       if retries >= max_retries:
                           failed_tasks[task_id] = f"Unexpected error: {e}"
           
           return successful_results, failed_tasks
           
       finally:
           pool.close()

   def main():
       task_ids = list(range(1, 11))
       
       print("Starting robust task execution...")
       successful, failed = robust_task_executor(task_ids)
       
       print("\nExecution Summary:")
       print(f"Successful tasks: {len(successful)}")
       for task_id, result in successful.items():
           print(f"  Task {task_id}: {result}")
       
       print(f"\nFailed tasks: {len(failed)}")
       for task_id, error in failed.items():
           print(f"  Task {task_id}: {error}")
       
       success_rate = len(successful) / len(task_ids) * 100
       print(f"\nSuccess rate: {success_rate:.1f}%")

   if __name__ == '__main__':
       main()

高级通信模式
------------

发布-订阅模式
~~~~~~~~~~~~~

实现发布-订阅通信模式：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import json
   from typing import Dict, List

   class PubSubBroker:
       """发布-订阅代理"""
       
       def __init__(self):
           self.subscribers: Dict[str, List] = {}
           self.message_queue = lp.QueueCommunication(maxsize=100)
           self.running = mp.Value('b', True)
       
       def subscribe(self, topic: str, subscriber_queue):
           """订阅主题"""
           if topic not in self.subscribers:
               self.subscribers[topic] = []
           self.subscribers[topic].append(subscriber_queue)
       
       def publish(self, topic: str, message):
           """发布消息"""
           pub_message = {
               'topic': topic,
               'message': message,
               'timestamp': time.time()
           }
           self.message_queue.send(pub_message)
       
       def run_broker(self):
           """运行代理"""
           print("PubSub broker started")
           
           while self.running.value:
               try:
                   # 接收发布的消息
                   pub_message = self.message_queue.receive(timeout=1.0)
                   if pub_message is None:
                       continue
                   
                   topic = pub_message['topic']
                   message = pub_message['message']
                   
                   print(f"Broadcasting message to topic '{topic}': {message}")
                   
                   # 分发给订阅者
                   if topic in self.subscribers:
                       for subscriber_queue in self.subscribers[topic]:
                           try:
                               subscriber_queue.send(pub_message)
                           except Exception as e:
                               print(f"Failed to send to subscriber: {e}")
               
               except Exception as e:
                   if self.running.value:
                       print(f"Broker error: {e}")
           
           print("PubSub broker stopped")
       
       def stop(self):
           """停止代理"""
           self.running.value = False

   def publisher_process(broker, publisher_id):
       """发布者进程"""
       topics = ['news', 'sports', 'weather']
       
       for i in range(10):
           topic = topics[i % len(topics)]
           message = f"Message {i} from Publisher {publisher_id}"
           
           broker.publish(topic, message)
           print(f"Publisher {publisher_id} published to {topic}: {message}")
           
           time.sleep(1)

   def subscriber_process(subscriber_queue, subscriber_id, topics):
       """订阅者进程"""
       print(f"Subscriber {subscriber_id} started, listening to: {topics}")
       
       while True:
           try:
               message = subscriber_queue.receive(timeout=5.0)
               if message is None:
                   break
               
               topic = message['topic']
               content = message['message']
               timestamp = message['timestamp']
               
               if topic in topics:
                   print(f"Subscriber {subscriber_id} received from {topic}: {content}")
           
           except Exception as e:
               print(f"Subscriber {subscriber_id} error: {e}")
               break
       
       print(f"Subscriber {subscriber_id} stopped")

   def main():
       # 创建代理
       broker = PubSubBroker()
       
       # 创建订阅者队列
       news_subscriber = lp.QueueCommunication(maxsize=20)
       sports_subscriber = lp.QueueCommunication(maxsize=20)
       all_subscriber = lp.QueueCommunication(maxsize=20)
       
       # 订阅主题
       broker.subscribe('news', news_subscriber)
       broker.subscribe('sports', sports_subscriber)
       broker.subscribe('news', all_subscriber)
       broker.subscribe('sports', all_subscriber)
       broker.subscribe('weather', all_subscriber)
       
       try:
           # 启动代理进程
           broker_process = mp.Process(target=broker.run_broker)
           broker_process.start()
           
           # 启动订阅者进程
           subscriber1 = mp.Process(
               target=subscriber_process,
               args=(news_subscriber, 1, ['news'])
           )
           
           subscriber2 = mp.Process(
               target=subscriber_process,
               args=(sports_subscriber, 2, ['sports'])
           )
           
           subscriber3 = mp.Process(
               target=subscriber_process,
               args=(all_subscriber, 3, ['news', 'sports', 'weather'])
           )
           
           subscriber1.start()
           subscriber2.start()
           subscriber3.start()
           
           # 等待一下让订阅者准备好
           time.sleep(1)
           
           # 启动发布者进程
           publisher1 = mp.Process(
               target=publisher_process,
               args=(broker, 1)
           )
           
           publisher2 = mp.Process(
               target=publisher_process,
               args=(broker, 2)
           )
           
           publisher1.start()
           publisher2.start()
           
           # 等待发布者完成
           publisher1.join()
           publisher2.join()
           
           # 等待一下让消息处理完
           time.sleep(2)
           
           # 停止代理
           broker.stop()
           broker_process.join()
           
           # 停止订阅者
           subscriber1.terminate()
           subscriber2.terminate()
           subscriber3.terminate()
           
           subscriber1.join()
           subscriber2.join()
           subscriber3.join()
           
       finally:
           # 清理资源
           news_subscriber.close()
           sports_subscriber.close()
           all_subscriber.close()
           broker.message_queue.close()

   if __name__ == '__main__':
       main()

请求-响应模式
~~~~~~~~~~~~~

实现请求-响应通信模式：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import uuid
   import json
   from typing import Dict, Any

   class RequestResponseServer:
       """请求-响应服务器"""
       
       def __init__(self):
           self.request_queue = lp.QueueCommunication(maxsize=50)
           self.response_queues: Dict[str, Any] = {}
           self.handlers = {}
           self.running = mp.Value('b', True)
       
       def register_handler(self, command: str, handler_func):
           """注册命令处理器"""
           self.handlers[command] = handler_func
       
       def send_request(self, command: str, data: Any = None, timeout: float = 10.0):
           """发送请求"""
           request_id = str(uuid.uuid4())
           response_queue = lp.QueueCommunication(maxsize=1)
           
           # 注册响应队列
           self.response_queues[request_id] = response_queue
           
           # 发送请求
           request = {
               'id': request_id,
               'command': command,
               'data': data,
               'timestamp': time.time()
           }
           
           self.request_queue.send(request)
           
           try:
               # 等待响应
               response = response_queue.receive(timeout=timeout)
               return response
           finally:
               # 清理响应队列
               if request_id in self.response_queues:
                   del self.response_queues[request_id]
               response_queue.close()
       
       def run_server(self):
           """运行服务器"""
           print("Request-Response server started")
           
           while self.running.value:
               try:
                   # 接收请求
                   request = self.request_queue.receive(timeout=1.0)
                   if request is None:
                       continue
                   
                   request_id = request['id']
                   command = request['command']
                   data = request['data']
                   
                   print(f"Processing request {request_id}: {command}")
                   
                   # 处理请求
                   if command in self.handlers:
                       try:
                           result = self.handlers[command](data)
                           response = {
                               'id': request_id,
                               'success': True,
                               'result': result,
                               'timestamp': time.time()
                           }
                       except Exception as e:
                           response = {
                               'id': request_id,
                               'success': False,
                               'error': str(e),
                               'timestamp': time.time()
                           }
                   else:
                       response = {
                           'id': request_id,
                           'success': False,
                           'error': f"Unknown command: {command}",
                           'timestamp': time.time()
                       }
                   
                   # 发送响应
                   if request_id in self.response_queues:
                       self.response_queues[request_id].send(response)
               
               except Exception as e:
                   if self.running.value:
                       print(f"Server error: {e}")
           
           print("Request-Response server stopped")
       
       def stop(self):
           """停止服务器"""
           self.running.value = False

   # 命令处理器
   def calculate_handler(data):
       """计算处理器"""
       operation = data.get('operation')
       a = data.get('a', 0)
       b = data.get('b', 0)
       
       if operation == 'add':
           return a + b
       elif operation == 'multiply':
           return a * b
       elif operation == 'power':
           return a ** b
       else:
           raise ValueError(f"Unknown operation: {operation}")

   def string_handler(data):
       """字符串处理器"""
       text = data.get('text', '')
       operation = data.get('operation')
       
       if operation == 'upper':
           return text.upper()
       elif operation == 'lower':
           return text.lower()
       elif operation == 'reverse':
           return text[::-1]
       elif operation == 'length':
           return len(text)
       else:
           raise ValueError(f"Unknown string operation: {operation}")

   def data_handler(data):
       """数据处理器"""
       items = data.get('items', [])
       operation = data.get('operation')
       
       if operation == 'sum':
           return sum(items)
       elif operation == 'average':
           return sum(items) / len(items) if items else 0
       elif operation == 'max':
           return max(items) if items else None
       elif operation == 'min':
           return min(items) if items else None
       else:
           raise ValueError(f"Unknown data operation: {operation}")

   def client_process(server, client_id):
       """客户端进程"""
       print(f"Client {client_id} started")
       
       requests = [
           ('calculate', {'operation': 'add', 'a': 10, 'b': 5}),
           ('calculate', {'operation': 'multiply', 'a': 3, 'b': 4}),
           ('string', {'operation': 'upper', 'text': 'hello world'}),
           ('string', {'operation': 'reverse', 'text': 'liberprocess'}),
           ('data', {'operation': 'sum', 'items': [1, 2, 3, 4, 5]}),
           ('data', {'operation': 'average', 'items': [10, 20, 30]}),
       ]
       
       for i, (command, data) in enumerate(requests):
           try:
               print(f"Client {client_id} sending request {i+1}: {command}")
               response = server.send_request(command, data, timeout=5.0)
               
               if response['success']:
                   print(f"Client {client_id} received result: {response['result']}")
               else:
                   print(f"Client {client_id} received error: {response['error']}")
           
           except Exception as e:
               print(f"Client {client_id} request failed: {e}")
           
           time.sleep(0.5)
       
       print(f"Client {client_id} finished")

   def main():
       # 创建服务器
       server = RequestResponseServer()
       
       # 注册处理器
       server.register_handler('calculate', calculate_handler)
       server.register_handler('string', string_handler)
       server.register_handler('data', data_handler)
       
       try:
           # 启动服务器进程
           server_process = mp.Process(target=server.run_server)
           server_process.start()
           
           # 等待服务器启动
           time.sleep(1)
           
           # 启动客户端进程
           clients = []
           for i in range(3):
               client = mp.Process(
                   target=client_process,
                   args=(server, i+1)
               )
               client.start()
               clients.append(client)
           
           # 等待客户端完成
           for client in clients:
               client.join()
           
           # 停止服务器
           server.stop()
           server_process.join()
           
       finally:
           # 清理资源
           server.request_queue.close()
           for queue in server.response_queues.values():
               queue.close()

   if __name__ == '__main__':
       main()

性能优化技巧
------------

内存优化
~~~~~~~~

优化内存使用和避免内存泄漏：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import gc
   import psutil
   import os

   def memory_intensive_task(data_size_mb, task_id):
       """内存密集型任务"""
       print(f"Task {task_id} allocating {data_size_mb}MB")
       
       # 分配大量内存
       data = [0] * (data_size_mb * 1024 * 1024 // 8)  # 8 bytes per int
       
       # 模拟处理
       for i in range(0, len(data), 1000000):
           data[i] = i
       
       # 获取内存使用情况
       process = psutil.Process(os.getpid())
       memory_info = process.memory_info()
       
       result = {
           'task_id': task_id,
           'data_size_mb': data_size_mb,
           'memory_rss_mb': memory_info.rss / 1024 / 1024,
           'memory_vms_mb': memory_info.vms / 1024 / 1024,
           'checksum': sum(data[::1000000])  # 简单校验和
       }
       
       # 显式清理内存
       del data
       gc.collect()
       
       print(f"Task {task_id} completed, peak memory: {result['memory_rss_mb']:.1f}MB")
       return result

   def monitor_system_memory():
       """监控系统内存"""
       memory = psutil.virtual_memory()
       return {
           'total_gb': memory.total / 1024 / 1024 / 1024,
           'available_gb': memory.available / 1024 / 1024 / 1024,
           'used_percent': memory.percent
       }

   def main():
       print("Memory Optimization Demo")
       print("=" * 40)
       
       # 初始内存状态
       initial_memory = monitor_system_memory()
       print(f"Initial memory: {initial_memory['used_percent']:.1f}% used, "
             f"{initial_memory['available_gb']:.1f}GB available")
       
       # 创建资源管理器
       resource_manager = lp.ResourceManager()
       
       # 设置内存限制（每个进程最大500MB）
       memory_limit_mb = 500
       
       # 创建进程池（较小的池大小以控制总内存使用）
       pool = lp.ProcessPool(processes=2)
       
       try:
           # 提交内存密集型任务
           tasks = [
               (100, 1),   # 100MB
               (200, 2),   # 200MB
               (150, 3),   # 150MB
               (300, 4),   # 300MB
           ]
           
           futures = []
           for data_size, task_id in tasks:
               # 检查系统内存
               current_memory = monitor_system_memory()
               if current_memory['available_gb'] < 1.0:  # 少于1GB可用内存
                   print(f"Warning: Low memory ({current_memory['available_gb']:.1f}GB), "
                         "skipping task {task_id}")
                   continue
               
               future = pool.submit(memory_intensive_task, data_size, task_id)
               futures.append(future)
               
               # 在任务之间稍作等待，避免内存峰值
               time.sleep(1)
           
           # 收集结果
           results = []
           for future in futures:
               try:
                   result = future.result(timeout=30)
                   results.append(result)
                   
                   # 监控内存使用
                   current_memory = monitor_system_memory()
                   print(f"System memory after task {result['task_id']}: "
                         f"{current_memory['used_percent']:.1f}% used")
               
               except Exception as e:
                   print(f"Task failed: {e}")
           
           # 分析结果
           print("\nMemory Usage Analysis:")
           print("-" * 30)
           
           total_allocated = sum(r['data_size_mb'] for r in results)
           peak_memory = max(r['memory_rss_mb'] for r in results)
           
           print(f"Total data allocated: {total_allocated}MB")
           print(f"Peak process memory: {peak_memory:.1f}MB")
           print(f"Memory efficiency: {total_allocated/peak_memory:.2f}x" 
                 if peak_memory > 0 else "N/A")
           
       finally:
           pool.close()
           
           # 强制垃圾回收
           gc.collect()
           
           # 最终内存状态
           final_memory = monitor_system_memory()
           print(f"\nFinal memory: {final_memory['used_percent']:.1f}% used, "
                 f"{final_memory['available_gb']:.1f}GB available")

   if __name__ == '__main__':
       main()

CPU优化
~~~~~~~

优化CPU使用和任务调度：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import math
   import psutil
   import os
   from concurrent.futures import as_completed

   def cpu_bound_task(task_type, iterations, task_id):
       """CPU密集型任务"""
       start_time = time.time()
       process = psutil.Process(os.getpid())
       
       if task_type == 'prime':
           # 计算质数
           primes = []
           for num in range(2, iterations):
               is_prime = True
               for i in range(2, int(math.sqrt(num)) + 1):
                   if num % i == 0:
                       is_prime = False
                       break
               if is_prime:
                   primes.append(num)
           result = len(primes)
       
       elif task_type == 'fibonacci':
           # 计算斐波那契数列
           a, b = 0, 1
           for _ in range(iterations):
               a, b = b, a + b
           result = a
       
       elif task_type == 'matrix':
           # 矩阵运算
           size = int(math.sqrt(iterations))
           matrix_a = [[i * j for j in range(size)] for i in range(size)]
           matrix_b = [[j * i for j in range(size)] for i in range(size)]
           
           # 矩阵乘法
           result_matrix = [[0] * size for _ in range(size)]
           for i in range(size):
               for j in range(size):
                   for k in range(size):
                       result_matrix[i][j] += matrix_a[i][k] * matrix_b[k][j]
           
           result = sum(sum(row) for row in result_matrix)
       
       else:
           # 默认：简单计算
           result = sum(i * i for i in range(iterations))
       
       end_time = time.time()
       
       # 获取CPU使用情况
       cpu_percent = process.cpu_percent()
       
       return {
           'task_id': task_id,
           'task_type': task_type,
           'iterations': iterations,
           'result': result,
           'duration': end_time - start_time,
           'cpu_percent': cpu_percent
       }

   class AdaptiveProcessPool:
       """自适应进程池"""
       
       def __init__(self):
           self.cpu_count = mp.cpu_count()
           self.current_processes = self.cpu_count
           self.pool = lp.ProcessPool(processes=self.current_processes)
           self.task_history = []
       
       def submit_task(self, func, *args, **kwargs):
           """提交任务"""
           return self.pool.submit(func, *args, **kwargs)
       
       def analyze_performance(self):
           """分析性能并调整池大小"""
           if len(self.task_history) < 5:
               return
           
           # 分析最近的任务性能
           recent_tasks = self.task_history[-5:]
           avg_cpu = sum(task['cpu_percent'] for task in recent_tasks) / len(recent_tasks)
           avg_duration = sum(task['duration'] for task in recent_tasks) / len(recent_tasks)
           
           # 获取系统CPU使用率
           system_cpu = psutil.cpu_percent(interval=1)
           
           print(f"Performance analysis: avg_cpu={avg_cpu:.1f}%, "
                 f"avg_duration={avg_duration:.2f}s, system_cpu={system_cpu:.1f}%")
           
           # 调整策略
           if system_cpu < 70 and avg_cpu < 80 and self.current_processes < self.cpu_count * 2:
               # CPU使用率较低，可以增加进程
               new_size = min(self.current_processes + 1, self.cpu_count * 2)
               self._resize_pool(new_size)
           elif system_cpu > 90 and self.current_processes > 1:
               # CPU使用率过高，减少进程
               new_size = max(self.current_processes - 1, 1)
               self._resize_pool(new_size)
       
       def _resize_pool(self, new_size):
           """调整池大小"""
           if new_size != self.current_processes:
               print(f"Resizing pool from {self.current_processes} to {new_size}")
               self.pool.close()
               self.current_processes = new_size
               self.pool = lp.ProcessPool(processes=self.current_processes)
       
       def add_task_result(self, result):
           """添加任务结果到历史记录"""
           self.task_history.append(result)
           if len(self.task_history) > 20:
               self.task_history = self.task_history[-20:]  # 保留最近20个结果
       
       def close(self):
           """关闭池"""
           self.pool.close()

   def main():
       print("CPU Optimization Demo")
       print("=" * 40)
       
       # 获取系统信息
       cpu_count = mp.cpu_count()
       print(f"System CPU cores: {cpu_count}")
       print(f"Initial CPU usage: {psutil.cpu_percent(interval=1):.1f}%")
       
       # 创建自适应进程池
       adaptive_pool = AdaptiveProcessPool()
       
       try:
           # 定义不同类型的任务
           tasks = [
               ('prime', 1000, 1),
               ('fibonacci', 100000, 2),
               ('matrix', 10000, 3),
               ('prime', 2000, 4),
               ('fibonacci', 200000, 5),
               ('matrix', 15000, 6),
               ('prime', 1500, 7),
               ('fibonacci', 150000, 8),
           ]
           
           futures = []
           
           # 提交任务
           for task_type, iterations, task_id in tasks:
               future = adaptive_pool.submit_task(
                   cpu_bound_task, task_type, iterations, task_id
               )
               futures.append(future)
               
               # 每提交几个任务后分析性能
               if len(futures) % 3 == 0:
                   time.sleep(2)  # 让任务运行一会儿
                   adaptive_pool.analyze_performance()
           
           # 收集结果
           results = []
           for future in as_completed(futures):
               try:
                   result = future.result()
                   results.append(result)
                   adaptive_pool.add_task_result(result)
                   
                   print(f"Task {result['task_id']} ({result['task_type']}) completed: "
                         f"{result['duration']:.2f}s, CPU: {result['cpu_percent']:.1f}%")
                   
                   # 定期分析性能
                   if len(results) % 2 == 0:
                       adaptive_pool.analyze_performance()
               
               except Exception as e:
                   print(f"Task failed: {e}")
           
           # 性能总结
           print("\nPerformance Summary:")
           print("-" * 30)
           
           total_duration = sum(r['duration'] for r in results)
           avg_duration = total_duration / len(results)
           avg_cpu = sum(r['cpu_percent'] for r in results) / len(results)
           
           print(f"Total tasks: {len(results)}")
           print(f"Total duration: {total_duration:.2f}s")
           print(f"Average task duration: {avg_duration:.2f}s")
           print(f"Average CPU usage: {avg_cpu:.1f}%")
           
           # 按任务类型分析
           task_types = {}
           for result in results:
               task_type = result['task_type']
               if task_type not in task_types:
                   task_types[task_type] = []
               task_types[task_type].append(result)
           
           print("\nBy task type:")
           for task_type, type_results in task_types.items():
               avg_type_duration = sum(r['duration'] for r in type_results) / len(type_results)
               print(f"  {task_type}: {len(type_results)} tasks, "
                     f"avg duration: {avg_type_duration:.2f}s")
           
       finally:
           adaptive_pool.close()
           
           print(f"\nFinal CPU usage: {psutil.cpu_percent(interval=1):.1f}%")

   if __name__ == '__main__':
       main()

下一步
------

完成本教程后，您可以：

1. 查看 :doc:`examples` 了解更多实际应用场景
2. 阅读 :doc:`api/core` 深入了解API细节
3. 参考 :doc:`development/contributing` 参与项目开发
4. 查看 :doc:`faq` 解决常见问题

如果您在使用过程中遇到问题，欢迎在 GitHub 上提交 Issue 或参与讨论。