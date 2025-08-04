测试指南
========

本文档介绍 liberprocess 项目的测试策略、测试框架和测试最佳实践。

测试框架
--------

liberprocess 使用 Python 标准库的 unittest 框架进行测试，结合 pytest 提供更好的测试体验。

测试结构
--------

测试文件位于 ``testcase/`` 目录下，按功能模块组织：

.. code-block:: text

   testcase/
   ├── test_basic.py                    # 基础功能测试
   ├── test_process_creation.py         # 进程创建测试
   ├── test_process_management.py       # 进程管理测试
   ├── test_process_pool.py             # 进程池测试
   ├── test_process_communication.py    # 进程通信测试
   ├── test_process_monitoring.py       # 进程监控测试
   ├── test_data_processing.py          # 数据处理测试
   ├── test_performance.py              # 性能测试
   ├── test_error_handling.py           # 错误处理测试
   ├── test_compatibility.py            # 兼容性测试
   ├── test_integration.py              # 集成测试
   ├── test_comprehensive_integration.py # 综合集成测试
   ├── test_utils.py                    # 工具类测试
   └── run_all_tests.py                 # 测试运行器

运行测试
--------

**运行所有测试**

.. code-block:: bash

   # 使用项目提供的测试运行器
   cd testcase
   python run_all_tests.py

   # 或使用 pytest
   pytest testcase/

   # 或使用 unittest
   python -m unittest discover testcase/

**运行特定测试**

.. code-block:: bash

   # 运行单个测试文件
   python -m unittest testcase.test_basic
   
   # 运行特定测试类
   python -m unittest testcase.test_basic.BasicFunctionalityTest
   
   # 运行特定测试方法
   python -m unittest testcase.test_basic.BasicFunctionalityTest.test_process_creation

**生成测试报告**

.. code-block:: bash

   # 生成覆盖率报告
   pip install coverage
   coverage run -m unittest discover testcase/
   coverage report
   coverage html

测试类型
--------

**单元测试**

测试单个函数或方法的功能：

.. code-block:: python

   import unittest
   import liberprocess as lp

   class TestProcessCreator(unittest.TestCase):
       def setUp(self):
           self.creator = lp.ProcessCreator()
       
       def test_create_process(self):
           """测试进程创建功能"""
           def target_func():
               return "Hello World"
           
           process = self.creator.create_process(target_func)
           self.assertIsNotNone(process)
           self.assertTrue(hasattr(process, 'start'))

**集成测试**

测试多个组件之间的交互：

.. code-block:: python

   import unittest
   import liberprocess as lp
   import time

   class TestProcessIntegration(unittest.TestCase):
       def test_process_pool_with_monitoring(self):
           """测试进程池与监控的集成"""
           # 创建进程池
           pool = lp.ProcessPool(processes=2)
           
           # 创建监控器
           monitor = lp.ProcessMonitor()
           
           # 提交任务并监控
           def cpu_task(n):
               return sum(i*i for i in range(n))
           
           futures = []
           for i in range(5):
               future = pool.submit(cpu_task, 1000)
               futures.append(future)
           
           # 等待完成并验证结果
           results = [f.result() for f in futures]
           self.assertEqual(len(results), 5)
           
           pool.shutdown()

**性能测试**

测试系统性能和资源使用：

.. code-block:: python

   import unittest
   import liberprocess as lp
   import time
   import psutil

   class TestPerformance(unittest.TestCase):
       def test_process_pool_performance(self):
           """测试进程池性能"""
           pool = lp.ProcessPool(processes=4)
           
           def cpu_intensive_task(n):
               return sum(i*i for i in range(n))
           
           # 记录开始时间和内存
           start_time = time.time()
           start_memory = psutil.Process().memory_info().rss
           
           # 执行任务
           futures = [pool.submit(cpu_intensive_task, 10000) for _ in range(20)]
           results = [f.result() for f in futures]
           
           # 记录结束时间和内存
           end_time = time.time()
           end_memory = psutil.Process().memory_info().rss
           
           # 性能断言
           execution_time = end_time - start_time
           memory_usage = end_memory - start_memory
           
           self.assertLess(execution_time, 30)  # 应在30秒内完成
           self.assertLess(memory_usage, 100 * 1024 * 1024)  # 内存增长不超过100MB
           
           pool.shutdown()

测试最佳实践
------------

**1. 测试隔离**

每个测试应该独立运行，不依赖其他测试的状态：

.. code-block:: python

   class TestExample(unittest.TestCase):
       def setUp(self):
           """每个测试前的准备工作"""
           self.temp_files = []
           self.processes = []
       
       def tearDown(self):
           """每个测试后的清理工作"""
           # 清理临时文件
           for file_path in self.temp_files:
               if os.path.exists(file_path):
                   os.remove(file_path)
           
           # 终止进程
           for process in self.processes:
               if process.is_alive():
                   process.terminate()
                   process.join()

**2. 异常测试**

测试异常情况和错误处理：

.. code-block:: python

   def test_invalid_process_creation(self):
       """测试无效进程创建"""
       creator = lp.ProcessCreator()
       
       # 测试无效目标函数
       with self.assertRaises(TypeError):
           creator.create_process(None)
       
       # 测试无效参数
       with self.assertRaises(ValueError):
           creator.create_process(lambda: None, invalid_param=True)

**3. 模拟和存根**

使用模拟对象测试复杂依赖：

.. code-block:: python

   from unittest.mock import Mock, patch

   class TestWithMocks(unittest.TestCase):
       @patch('liberprocess.utils.logger.Logger')
       def test_with_mocked_logger(self, mock_logger):
           """使用模拟日志器测试"""
           mock_logger.info.return_value = None
           
           # 执行测试逻辑
           component = SomeComponent(logger=mock_logger)
           component.do_something()
           
           # 验证日志调用
           mock_logger.info.assert_called_once()

**4. 参数化测试**

使用参数化测试减少重复代码：

.. code-block:: python

   import unittest
   from parameterized import parameterized

   class TestParameterized(unittest.TestCase):
       @parameterized.expand([
           (1, 1),
           (2, 4),
           (3, 9),
           (4, 16),
       ])
       def test_square_function(self, input_val, expected):
           """参数化测试平方函数"""
           result = input_val ** 2
           self.assertEqual(result, expected)

持续集成
--------

**GitHub Actions 配置**

.. code-block:: yaml

   name: Tests
   
   on: [push, pull_request]
   
   jobs:
     test:
       runs-on: ubuntu-latest
       strategy:
         matrix:
           python-version: [3.8, 3.9, '3.10', 3.11]
       
       steps:
       - uses: actions/checkout@v3
       - name: Set up Python ${{ matrix.python-version }}
         uses: actions/setup-python@v3
         with:
           python-version: ${{ matrix.python-version }}
       
       - name: Install dependencies
         run: |
           python -m pip install --upgrade pip
           pip install -r requirements.txt
           pip install pytest coverage
       
       - name: Run tests
         run: |
           coverage run -m pytest testcase/
           coverage report

测试数据管理
------------

**测试数据文件**

将测试数据存储在专门的目录中：

.. code-block:: text

   testcase/
   ├── data/
   │   ├── sample_data.json
   │   ├── test_config.yaml
   │   └── performance_baseline.json
   └── fixtures/
       ├── mock_processes.py
       └── test_helpers.py

**数据生成器**

.. code-block:: python

   class TestDataGenerator:
       @staticmethod
       def generate_process_data(count=10):
           """生成测试用进程数据"""
           return [
               {
                   'pid': i,
                   'name': f'test_process_{i}',
                   'cpu_percent': random.uniform(0, 100),
                   'memory_percent': random.uniform(0, 50)
               }
               for i in range(count)
           ]

调试测试
--------

**详细输出**

.. code-block:: bash

   # 显示详细测试输出
   python -m unittest -v testcase.test_basic
   
   # 使用 pytest 的详细模式
   pytest -v testcase/

**调试特定测试**

.. code-block:: python

   import unittest
   import pdb

   class TestDebug(unittest.TestCase):
       def test_with_debugger(self):
           """带调试器的测试"""
           # 设置断点
           pdb.set_trace()
           
           # 测试逻辑
           result = some_function()
           self.assertEqual(result, expected_value)

测试覆盖率
----------

**生成覆盖率报告**

.. code-block:: bash

   # 安装覆盖率工具
   pip install coverage
   
   # 运行测试并收集覆盖率
   coverage run -m unittest discover testcase/
   
   # 生成报告
   coverage report
   coverage html
   
   # 查看HTML报告
   open htmlcov/index.html

**覆盖率配置**

创建 ``.coveragerc`` 文件：

.. code-block:: ini

   [run]
   source = liberprocess
   omit = 
       */tests/*
       */testcase/*
       setup.py
   
   [report]
   exclude_lines =
       pragma: no cover
       def __repr__
       raise AssertionError
       raise NotImplementedError

故障排除
--------

**常见测试问题**

1. **进程未正确清理**
   
   .. code-block:: python
   
      def tearDown(self):
          for process in self.processes:
              if process.is_alive():
                  process.terminate()
                  process.join(timeout=5)

2. **资源泄漏**
   
   .. code-block:: python
   
      def test_with_resource_cleanup(self):
          with lp.ProcessPool() as pool:
              # 测试逻辑
              pass
          # 自动清理

3. **时间相关的测试不稳定**
   
   .. code-block:: python
   
      import time
      
      def test_timing_with_tolerance(self):
          start = time.time()
          # 执行操作
          duration = time.time() - start
          
          # 使用容差而不是精确值
          self.assertAlmostEqual(duration, 1.0, delta=0.1)

总结
----

良好的测试实践包括：

- 编写清晰、独立的测试
- 覆盖正常和异常情况
- 使用适当的测试工具和框架
- 维护高测试覆盖率
- 集成到持续集成流程中
- 定期审查和更新测试

通过遵循这些指南，可以确保 liberprocess 项目的质量和稳定性。