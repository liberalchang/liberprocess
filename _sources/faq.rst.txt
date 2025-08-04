常见问题
========

安装相关
--------

**Q: 如何安装 liberprocess？**

A: 您可以通过以下方式安装：

.. code-block:: bash

    # 从 PyPI 安装（推荐）
    pip install liberprocess
    
    # 从源码安装
    git clone https://github.com/liberalchang/liberprocess.git
    cd liberprocess
    pip install -e .

**Q: 安装时遇到依赖问题怎么办？**

A: 请确保您的 Python 版本 >= 3.7，并尝试升级 pip：

.. code-block:: bash

    pip install --upgrade pip
    pip install liberprocess

使用相关
--------

**Q: 如何创建一个简单的进程池？**

A: 使用 ProcessPool 类：

.. code-block:: python

    from liberprocess.core.process_pool import ProcessPool
    
    def worker_function(data):
        return data * 2
    
    with ProcessPool(processes=4) as pool:
        results = pool.map(worker_function, [1, 2, 3, 4])
        print(results)  # [2, 4, 6, 8]

**Q: 如何在进程间传递复杂数据？**

A: 使用 DataSerializer 进行数据序列化：

.. code-block:: python

    from liberprocess.utils.serializer import DataSerializer
    
    serializer = DataSerializer()
    
    # 序列化复杂对象
    data = {'key': 'value', 'numbers': [1, 2, 3]}
    serialized = serializer.serialize(data)
    
    # 反序列化
    restored = serializer.deserialize(serialized)

**Q: 如何监控进程性能？**

A: 使用 PerformanceCollector：

.. code-block:: python

    from liberprocess.monitoring.performance_collector import PerformanceCollector
    
    collector = PerformanceCollector()
    collector.start_collection()
    
    # 您的代码
    
    metrics = collector.get_metrics()
    collector.stop_collection()

性能相关
--------

**Q: 如何优化多进程性能？**

A: 考虑以下几点：

1. **合理设置进程数量**: 通常设置为 CPU 核心数
2. **减少进程间通信**: 批量处理数据
3. **选择合适的序列化格式**: JSON 适合简单数据，Pickle 适合复杂对象
4. **使用进程池**: 避免频繁创建销毁进程

**Q: 内存使用过高怎么办？**

A: 尝试以下解决方案：

1. 减少进程数量
2. 分批处理大数据集
3. 使用 ResourceManager 监控内存使用
4. 及时清理不需要的数据

错误处理
--------

**Q: 进程意外终止怎么办？**

A: 使用 ProcessMonitor 监控进程状态：

.. code-block:: python

    from liberprocess.monitoring.process_monitor import ProcessMonitor
    
    monitor = ProcessMonitor()
    monitor.add_process(process_id)
    
    # 设置回调处理异常
    def on_process_exit(pid, exit_code):
        if exit_code != 0:
            print(f"进程 {pid} 异常退出，退出码: {exit_code}")
    
    monitor.set_exit_callback(on_process_exit)

**Q: 如何处理进程间通信错误？**

A: 使用异常处理和重试机制：

.. code-block:: python

    from liberprocess.communication.queue_comm import QueueCommunicator
    import time
    
    comm = QueueCommunicator()
    
    def safe_send(data, max_retries=3):
        for i in range(max_retries):
            try:
                comm.send(data)
                return True
            except Exception as e:
                print(f"发送失败 (尝试 {i+1}/{max_retries}): {e}")
                time.sleep(0.1)
        return False

配置相关
--------

**Q: 如何配置日志记录？**

A: 使用 Logger 类：

.. code-block:: python

    from liberprocess.utils.logger import Logger
    
    logger = Logger(name="my_app", level="INFO")
    logger.add_file_handler("app.log")
    
    logger.info("应用启动")
    logger.error("发生错误")

**Q: 如何自定义序列化格式？**

A: 添加自定义编码器：

.. code-block:: python

    from liberprocess.utils.serializer import DataSerializer
    from datetime import datetime
    
    serializer = DataSerializer()
    
    # 添加自定义类型编码器
    serializer.add_encoder(
        datetime, 
        lambda dt: dt.isoformat()
    )
    
    # 添加对应的解码器
    serializer.add_decoder(
        'datetime',
        lambda s: datetime.fromisoformat(s)
    )

兼容性
------

**Q: liberprocess 支持哪些 Python 版本？**

A: liberprocess 支持 Python 3.7 及以上版本。

**Q: 在 Windows 上使用有什么注意事项？**

A: Windows 上的多进程有一些限制：

1. 必须使用 ``if __name__ == '__main__':`` 保护主程序
2. 某些序列化格式可能有兼容性问题
3. 建议使用 spawn 启动方法

**Q: 如何在 Docker 容器中使用？**

A: 确保容器有足够的资源，并注意以下几点：

1. 设置合适的进程数量（考虑容器资源限制）
2. 配置适当的内存限制
3. 使用共享内存时注意权限设置

故障排除
--------

**Q: 如何启用调试模式？**

A: 设置日志级别为 DEBUG：

.. code-block:: python

    from liberprocess.utils.logger import Logger
    
    logger = Logger(level="DEBUG")
    logger.debug("调试信息")

**Q: 性能分析工具推荐？**

A: 可以使用以下工具：

1. **内置性能收集器**: PerformanceCollector
2. **系统监控**: psutil
3. **性能分析**: cProfile
4. **内存分析**: memory_profiler

更多帮助
--------

如果您的问题没有在此列出，请：

1. 查看 :doc:`tutorial` 获取详细教程
2. 访问 `GitHub Issues <https://github.com/liberalchang/liberprocess/issues>`_
3. 查看 :doc:`examples` 获取更多示例
4. 阅读 API 文档了解详细用法