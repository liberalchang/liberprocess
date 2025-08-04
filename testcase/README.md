# liberprocess 测试用例

这个目录包含了 `liberprocess` 库的完整测试套件，涵盖了库的所有核心功能和高级特性。

## 📁 测试文件结构

### 核心功能测试
- **`test_process_creation.py`** - 进程创建和基本操作测试
- **`test_process_communication.py`** - 进程间通信机制测试
- **`test_process_management.py`** - 进程生命周期管理测试
- **`test_process_monitoring.py`** - 进程监控和性能收集测试

### 高级功能测试
- **`test_advanced_features.py`** - 守护进程、锁机制、共享内存等高级功能测试
- **`test_data_processing.py`** - 数据序列化、验证和处理功能测试

### 集成和性能测试
- **`test_comprehensive_integration.py`** - 多组件协作和端到端工作流测试
- **`test_performance_benchmark.py`** - 性能基准测试和优化验证

### 稳定性和兼容性测试
- **`test_error_handling.py`** - 异常情况下的错误处理和恢复机制测试
- **`test_compatibility.py`** - 不同环境下的兼容性测试

### 测试工具和配置
- **`run_all_tests.py`** - 测试运行器，统一运行所有测试并生成报告
- **`test_config.py`** - 测试配置文件，定义各种测试参数
- **`test_utils.py`** - 测试工具模块，提供辅助函数和工具类
- **`README.md`** - 本文件，测试用例说明文档

## 🚀 快速开始

### 运行所有测试

```bash
# 运行完整测试套件
python run_all_tests.py

# 运行特定类别的测试
python run_all_tests.py --categories core communication

# 运行特定的测试模块
python run_all_tests.py --modules test_process_creation.py test_communication.py

# 详细输出模式
python run_all_tests.py --verbose
```

### 运行单个测试文件

```bash
# 运行进程创建测试
python test_process_creation.py

# 运行性能基准测试
python test_performance_benchmark.py

# 运行兼容性测试
python test_compatibility.py
```

## 📊 测试报告

测试运行器会自动生成以下报告：

- **HTML报告** - 可视化的测试结果报告，包含图表和详细信息
- **JSON报告** - 机器可读的测试结果数据，便于CI/CD集成
- **控制台输出** - 实时的测试进度和结果摘要

报告文件命名格式：`test_report_YYYYMMDD_HHMMSS.html/json`

## ⚙️ 测试配置

### 配置类型

测试配置定义在 `test_config.py` 中，包含以下预设配置：

- **`DEFAULT_CONFIG`** - 默认配置，平衡测试覆盖度和执行时间
- **`QUICK_CONFIG`** - 快速配置，用于开发和调试
- **`FULL_CONFIG`** - 完整配置，用于CI/CD和发布前测试
- **`STRESS_CONFIG`** - 压力测试配置，用于极限情况测试

### 环境变量配置

可以通过环境变量覆盖默认配置：

```bash
# 设置测试超时时间
export TEST_TIMEOUT=600

# 设置最大工作进程数
export MAX_WORKERS=8

# 设置性能测试迭代次数
export PERFORMANCE_ITERATIONS=1000

# 设置日志级别
export LOG_LEVEL=DEBUG
```

## 🧪 测试类别说明

### Core (核心功能)
- 进程创建、启动、停止
- 基本进程操作和状态查询
- 进程生命周期管理

### Communication (通信机制)
- Queue通信
- Pipe通信
- Manager通信
- 共享内存通信

### Management (进程管理)
- 进程池管理
- 批量进程操作
- 进程树分析
- 资源管理

### Monitoring (监控功能)
- 实时性能监控
- 资源使用统计
- 告警机制
- 数据收集和分析

### Advanced (高级功能)
- 守护进程
- 锁机制（Lock, RLock, Semaphore）
- 信号处理
- 高级IPC机制

### Data (数据处理)
- 数据序列化/反序列化
- 数据验证
- 压缩和安全
- 复杂数据结构处理

### Integration (集成测试)
- 多组件协作
- 端到端工作流
- 高负载集成
- 故障恢复

### Performance (性能测试)
- 进程创建性能
- 通信性能
- 内存和CPU使用
- 大规模并发

### Error Handling (错误处理)
- 异常处理
- 超时处理
- 资源耗尽处理
- 死锁检测和恢复

### Compatibility (兼容性)
- Python版本兼容性
- 操作系统兼容性
- 多进程启动方法兼容性
- 第三方库兼容性

## 🛠️ 测试工具

### 性能测量工具

```python
from test_utils import PerformanceTimer, performance_test

# 使用性能计时器
with PerformanceTimer("操作名称") as timer:
    # 执行操作
    timer.add_operation()  # 记录操作次数

print(timer.get_summary())

# 使用性能测试装饰器
@performance_test(name="测试名称", iterations=100)
def my_test_function():
    # 测试代码
    pass
```

### 资源监控工具

```python
from test_utils import resource_monitoring

# 使用资源监控
with resource_monitoring(interval=1.0) as monitor:
    # 执行测试代码
    pass

# 获取监控摘要
summary = monitor.get_summary()
monitor.save_metrics("metrics.json")
```

### 测试环境管理

```python
from test_utils import TestEnvironment

# 使用测试环境
with TestEnvironment("my_test") as env:
    # 创建临时文件
    temp_file = env.create_temp_file("test.txt", "内容")
    
    # 注册进程和线程以便自动清理
    env.register_process(process)
    env.register_thread(thread)
    
    # 测试代码
    pass
# 环境会自动清理
```

### 数据生成工具

```python
from test_utils import DataGenerator

# 生成测试数据
random_string = DataGenerator.random_string(100)
random_dict = DataGenerator.random_dict(depth=3, width=5)
random_list = DataGenerator.random_list(1000, "mixed")

# 创建测试文件
DataGenerator.create_test_file("test.dat", size_mb=10, content_type="random")
```

### 断言辅助函数

```python
from test_utils import assert_performance, assert_eventually, assert_process_alive

# 性能断言
assert_performance(metrics, max_duration=5.0, min_throughput=100)

# 最终断言（等待条件满足）
assert_eventually(lambda: process.is_alive(), timeout=10.0)

# 进程状态断言
assert_process_alive(process, timeout=5.0)
```

## 📈 性能基准

测试套件包含以下性能基准：

### 进程创建性能
- 最小进程创建速度：10 进程/秒
- 最大创建时间：100ms
- 最大启动时间：500ms

### 通信性能
- 最小消息传输速度：1000 消息/秒
- 最大延迟：10ms
- 最小吞吐量：10 MB/s

### 内存使用
- 最大内存开销：50MB
- 最大内存增长率：10%
- 最大内存碎片率：20%

### CPU使用
- 最大CPU开销：5%
- 最大空闲CPU使用：1%
- 最小CPU效率：80%

## 🔧 自定义测试

### 添加新的测试模块

1. 创建新的测试文件，例如 `test_my_feature.py`
2. 继承 `unittest.TestCase` 或使用测试工具
3. 在 `run_all_tests.py` 中添加模块信息
4. 运行测试验证功能

### 测试模板

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
我的功能测试

测试 liberprocess 的特定功能。
"""

import os
import sys
import time
import unittest

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import ProcessManager, Logger
from test_utils import TestEnvironment, PerformanceTimer
from test_config import DEFAULT_CONFIG


class TestMyFeature(unittest.TestCase):
    """我的功能测试类"""
    
    def setUp(self):
        """测试前设置"""
        self.logger = Logger(name="test_my_feature")
        self.config = DEFAULT_CONFIG
    
    def tearDown(self):
        """测试后清理"""
        pass
    
    def test_basic_functionality(self):
        """测试基本功能"""
        with TestEnvironment("basic_test") as env:
            # 测试代码
            pass
    
    def test_performance(self):
        """测试性能"""
        with PerformanceTimer("性能测试") as timer:
            # 性能测试代码
            timer.add_operation()
        
        # 验证性能指标
        self.assertLess(timer.metrics.duration, 5.0)


if __name__ == "__main__":
    unittest.main()
```

## 🚨 注意事项

### 测试环境要求
- Python 3.7+
- 支持多进程的操作系统
- 足够的内存和CPU资源（建议至少4GB内存，4核CPU）
- 网络访问（某些测试可能需要）

### 常见问题

1. **测试超时**
   - 检查系统资源是否充足
   - 调整 `TEST_TIMEOUT` 环境变量
   - 使用 `QUICK_CONFIG` 进行快速测试

2. **进程创建失败**
   - 检查系统进程限制
   - 确保有足够的内存
   - 检查防火墙和安全软件设置

3. **通信测试失败**
   - 检查网络配置
   - 确保端口未被占用
   - 检查多进程启动方法兼容性

4. **性能测试不稳定**
   - 关闭其他占用资源的程序
   - 多次运行取平均值
   - 调整性能基准阈值

### 最佳实践

1. **开发阶段**：使用 `QUICK_CONFIG` 进行快速验证
2. **集成测试**：使用 `DEFAULT_CONFIG` 进行常规测试
3. **发布前**：使用 `FULL_CONFIG` 进行完整测试
4. **压力测试**：使用 `STRESS_CONFIG` 进行极限测试

## 📞 支持

如果在运行测试时遇到问题，请：

1. 检查系统要求和环境配置
2. 查看测试日志和错误信息
3. 尝试使用不同的配置
4. 参考本文档的故障排除部分
5. 提交问题报告时请包含详细的环境信息和错误日志

---

**测试愉快！** 🎉