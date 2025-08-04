liberprocess 文档
==================

欢迎使用 liberprocess，一个强大的跨平台进程管理Python库。

.. image:: https://img.shields.io/badge/python-3.7+-blue.svg
   :target: https://www.python.org/downloads/
   :alt: Python Version

.. image:: https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg
   :alt: Platform Support

.. image:: https://img.shields.io/badge/license-MIT-green.svg
   :target: https://opensource.org/licenses/MIT
   :alt: License

.. image:: https://img.shields.io/badge/GitHub-liberalchang-blue.svg
   :target: https://github.com/liberalchang/liberprocess
   :alt: GitHub Repository

概述
----

liberprocess 是一个基于 multiprocessing 和 psutil 的跨平台进程管理库，提供了简单易用的API来创建、管理和监控进程。

主要特性
--------

* **跨平台支持**: 支持 Windows、Linux 和 macOS
* **多种IPC机制**: 队列(Queue)、管道(Pipe)、共享管理器(Manager)
* **进程池管理**: 高效的进程池实现
* **实时监控**: 基于 psutil 的进程监控
* **数据序列化**: 支持多种序列化格式
* **日志记录**: 完整的日志系统
* **数据验证**: 内置数据验证器
* **性能优化**: 高性能的进程间通信

快速开始
--------

安装
~~~~

.. code-block:: bash

   pip install liberprocess

基本使用
~~~~~~~~

.. code-block:: python

   import liberprocess as lp

   # 创建进程管理器
   manager = lp.ProcessManager()

   # 定义工作函数
   def worker_task(name, duration):
       import time
       print(f"Worker {name} starting...")
       time.sleep(duration)
       return f"Worker {name} completed"

   # 创建和启动进程
   manager.create_process(
       name="worker1",
       target=worker_task,
       args=("Alice", 2)
   )
   
   manager.start_process("worker1")
   
   # 等待进程完成
   result = manager.wait_for_process("worker1")
   print(f"Result: {result}")
   
   # 清理资源
   manager.cleanup()

进程池示例
~~~~~~~~~~

.. code-block:: python

   import liberprocess as lp

   # 创建进程池
   pool = lp.ProcessPool(processes=4)

   # 提交任务
   def compute_square(x):
       return x * x

   # 批量提交任务
   futures = []
   for i in range(10):
       future = pool.submit(compute_square, i)
       futures.append(future)

   # 获取结果
   results = [future.result() for future in futures]
   print(f"Results: {results}")

   # 关闭进程池
   pool.close()

通信示例
~~~~~~~~

.. code-block:: python

   import liberprocess as lp

   # 队列通信
   queue_comm = lp.QueueCommunication(maxsize=100)
   
   # 发送消息
   queue_comm.send("Hello, World!")
   
   # 接收消息
   message = queue_comm.receive(timeout=5.0)
   print(f"Received: {message}")
   
   # 关闭通信
   queue_comm.close()

目录
----

.. toctree::
   :maxdepth: 2
   :caption: 用户指南

   installation
   quickstart
   tutorial
   multiprocessing_psutil
   examples

.. toctree::
   :maxdepth: 2
   :caption: API 参考

   api/core
   api/communication
   api/monitoring
   api/utilities

.. toctree::
   :maxdepth: 2
   :caption: 开发者指南

   development/contributing
   development/testing
   development/architecture

.. toctree::
   :maxdepth: 1
   :caption: 其他

   changelog
   license
   faq

索引和表格
----------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`

许可证
------

liberprocess 使用 MIT 许可证。详情请参见 :doc:`license`。

贡献
----

我们欢迎社区贡献！请访问我们的 `GitHub 仓库 <https://github.com/liberalchang/liberprocess>`_ 并参阅 :doc:`development/contributing` 了解如何参与项目开发。

支持
----

如果您遇到问题或有疑问，请：

1. 查看 :doc:`faq`
2. 访问我们的 `GitHub 仓库 <https://github.com/liberalchang/liberprocess>`_
3. 搜索现有的 GitHub Issues
4. 创建新的 Issue 描述您的问题

版本历史
--------

当前版本: **1.0.0**

详细的版本历史请参见 :doc:`changelog`。