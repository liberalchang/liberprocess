核心模块 API
=============

本节介绍 liberprocess 的核心模块，包括进程管理、进程池和进程创建器。

进程管理器 (ProcessManager)
---------------------------

.. automodule:: liberprocess.core.process_manager
   :members:
   :undoc-members:
   :show-inheritance:

进程管理器是 liberprocess 的核心组件，提供了创建、启动、停止和监控进程的功能。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp

   # 创建进程管理器
   manager = lp.ProcessManager()

   # 定义工作函数
   def worker_function(name, data):
       print(f"Worker {name} processing {data}")
       return f"Processed {data}"

   # 创建进程
   manager.create_process(
       name="worker1",
       target=worker_function,
       args=("Alice", "task_data")
   )

   # 启动进程
   manager.start_process("worker1")

   # 等待完成
   result = manager.wait_for_process("worker1")
   print(result)

   # 清理资源
   manager.cleanup()

主要方法
~~~~~~~~

.. automethod:: liberprocess.core.process_manager.ProcessManager.create_process
.. automethod:: liberprocess.core.process_manager.ProcessManager.start_process
.. automethod:: liberprocess.core.process_manager.ProcessManager.stop_process
.. automethod:: liberprocess.core.process_manager.ProcessManager.join_process
.. automethod:: liberprocess.core.process_manager.ProcessManager.get_process_info
.. automethod:: liberprocess.core.process_manager.ProcessManager.list_processes
.. automethod:: liberprocess.core.process_manager.ProcessManager.cleanup

进程池 (ProcessPool)
--------------------

.. automodule:: liberprocess.core.process_pool
   :members:
   :undoc-members:
   :show-inheritance:

进程池提供了高效的并行任务执行能力，支持任务提交、结果获取和资源管理。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   from concurrent.futures import as_completed

   # 创建进程池
   pool = lp.ProcessPool(processes=4)

   # 定义任务函数
   def compute_task(x):
       return x ** 2

   # 提交任务
   futures = []
   for i in range(10):
       future = pool.submit(compute_task, i)
       futures.append(future)

   # 获取结果
   results = []
   for future in as_completed(futures):
       result = future.result()
       results.append(result)

   print(f"Results: {results}")

   # 关闭进程池
   pool.close()

主要方法
~~~~~~~~

.. automethod:: liberprocess.core.process_pool.ProcessPool.submit
.. automethod:: liberprocess.core.process_pool.ProcessPool.map
.. automethod:: liberprocess.core.process_pool.ProcessPool.terminate
.. automethod:: liberprocess.core.process_pool.ProcessPool.close

进程创建器 (ProcessCreator)
---------------------------

.. automodule:: liberprocess.core.process_creator
   :members:
   :undoc-members:
   :show-inheritance:

进程创建器负责实际的进程创建逻辑，支持不同的进程启动方法和配置选项。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp

   # 创建进程创建器
   creator = lp.ProcessCreator()

   # 定义目标函数
   def target_function(arg1, arg2):
       return arg1 + arg2

   # 创建进程
   process = creator.create_process(
       target=target_function,
       args=(10, 20),
       name="calculator"
   )

   # 启动进程
   process.start()

   # 等待完成
   process.join()

   print(f"Process completed with exit code: {process.exitcode}")

主要方法
~~~~~~~~

.. automethod:: liberprocess.core.process_creator.ProcessCreator.create_process
.. automethod:: liberprocess.core.process_creator.ProcessCreator.start_process
.. automethod:: liberprocess.core.process_creator.ProcessCreator.stop_process

配置选项
~~~~~~~~

进程创建器支持多种配置选项：

* **start_method**: 进程启动方法 ('spawn', 'fork', 'forkserver')
* **daemon**: 是否创建守护进程
* **name**: 进程名称
* **target**: 目标函数
* **args**: 位置参数
* **kwargs**: 关键字参数

跨平台注意事项
--------------

不同操作系统对进程创建有不同的支持：

**Windows**
  - 仅支持 'spawn' 启动方法
  - 所有可序列化的对象都可以作为参数传递
  - 需要在 ``if __name__ == '__main__':`` 保护下运行

**Linux/macOS**
  - 支持 'fork', 'spawn', 'forkserver' 启动方法
  - 'fork' 是默认方法，速度最快
  - 'spawn' 最安全，但启动较慢
  - 'forkserver' 在某些情况下提供最佳性能

示例：跨平台进程创建
~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp

   def worker_task(data):
       # 处理数据的函数
       return f"Processed: {data}"

   def main():
       # 设置跨平台兼容的启动方法
       if mp.get_start_method(allow_none=True) != 'spawn':
           mp.set_start_method('spawn', force=True)
       
       # 创建进程管理器
       manager = lp.ProcessManager()
       
       try:
           # 创建和启动进程
           manager.create_process(
               name="cross_platform_worker",
               target=worker_task,
               args=("test_data",)
           )
           
           manager.start_process("cross_platform_worker")
           result = manager.wait_for_process("cross_platform_worker")
           print(result)
           
       finally:
           manager.cleanup()

   if __name__ == '__main__':
       main()

错误处理
--------

核心模块提供了完善的错误处理机制：

.. code-block:: python

   import liberprocess as lp

   manager = lp.ProcessManager()
   
   try:
       # 尝试启动不存在的进程
       success = manager.start_process("nonexistent")
       if not success:
           print("Failed to start process")
   
   except lp.ProcessError as e:
       print(f"Process error: {e}")
   
   except Exception as e:
       print(f"Unexpected error: {e}")
   
   finally:
       manager.cleanup()

性能优化建议
------------

1. **选择合适的启动方法**
   - 对于CPU密集型任务，使用 'fork' (Linux/macOS)
   - 对于需要隔离的任务，使用 'spawn'
   - 对于频繁创建进程，考虑使用进程池

2. **合理设置进程池大小**
   - CPU密集型：进程数 = CPU核心数
   - I/O密集型：进程数 = CPU核心数 × 2-4

3. **避免频繁创建销毁进程**
   - 使用进程池重用进程
   - 批量处理任务

4. **内存管理**
   - 及时清理不需要的进程
   - 监控内存使用情况
   - 避免内存泄漏