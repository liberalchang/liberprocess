监控模块 API
=============

本节介绍 liberprocess 的监控模块，包括进程监控、性能收集和资源管理。

进程监控器 (ProcessMonitor)
---------------------------

.. automodule:: liberprocess.monitoring.process_monitor
   :members:
   :undoc-members:
   :show-inheritance:

进程监控器提供了实时监控进程状态、资源使用和性能指标的功能。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import os

   def cpu_intensive_task():
       """CPU密集型任务"""
       start = time.time()
       while time.time() - start < 5:
           # 模拟CPU密集型计算
           sum(i * i for i in range(1000))

   def main():
       # 创建进程监控器
       monitor = lp.ProcessMonitor()
       
       # 启动一个进程
       process = mp.Process(target=cpu_intensive_task)
       process.start()
       
       # 监控进程
       print(f"Monitoring process {process.pid}")
       
       while process.is_alive():
           # 获取进程信息
           info = monitor.get_process_info(process.pid)
           if info:
               print(f"CPU: {info['cpu_percent']:.1f}%")
               print(f"Memory: {info['memory_info']['rss'] / 1024 / 1024:.1f}MB")
               print(f"Status: {info['status']}")
               print("-" * 30)
           
           time.sleep(1)
       
       process.join()
       print("Process completed")

   if __name__ == '__main__':
       main()

主要方法
~~~~~~~~

.. automethod:: liberprocess.monitoring.process_monitor.ProcessMonitor.get_process_info
.. automethod:: liberprocess.monitoring.process_monitor.ProcessMonitor.get_monitored_processes
.. automethod:: liberprocess.monitoring.process_monitor.ProcessMonitor.is_monitoring
.. automethod:: liberprocess.monitoring.process_monitor.ProcessMonitor.add_process
.. automethod:: liberprocess.monitoring.process_monitor.ProcessMonitor.remove_process
.. automethod:: liberprocess.monitoring.process_monitor.ProcessMonitor.start_monitoring

高级监控
~~~~~~~~

**连续监控**

.. code-block:: python

   import liberprocess as lp
   import threading
   import time

   class ProcessWatcher:
       def __init__(self, pid, interval=1.0):
           self.pid = pid
           self.interval = interval
           self.monitor = lp.ProcessMonitor()
           self.running = False
           self.thread = None
           self.data_history = []
       
       def start_monitoring(self):
           """开始监控"""
           self.running = True
           self.thread = threading.Thread(target=self._monitor_loop)
           self.thread.start()
       
       def stop_monitoring(self):
           """停止监控"""
           self.running = False
           if self.thread:
               self.thread.join()
       
       def _monitor_loop(self):
           """监控循环"""
           while self.running:
               info = self.monitor.get_process_info(self.pid)
               if info:
                   timestamp = time.time()
                   self.data_history.append({
                       'timestamp': timestamp,
                       'cpu_percent': info['cpu_percent'],
                       'memory_rss': info['memory_info']['rss'],
                       'memory_vms': info['memory_info']['vms'],
                       'num_threads': info['num_threads']
                   })
                   
                   # 保持最近100个数据点
                   if len(self.data_history) > 100:
                       self.data_history.pop(0)
               
               time.sleep(self.interval)
       
       def get_statistics(self):
           """获取统计信息"""
           if not self.data_history:
               return None
           
           cpu_values = [d['cpu_percent'] for d in self.data_history]
           memory_values = [d['memory_rss'] for d in self.data_history]
           
           return {
               'avg_cpu': sum(cpu_values) / len(cpu_values),
               'max_cpu': max(cpu_values),
               'avg_memory': sum(memory_values) / len(memory_values),
               'max_memory': max(memory_values),
               'data_points': len(self.data_history)
           }

   # 使用示例
   def example_continuous_monitoring():
       import multiprocessing as mp
       
       def worker():
           time.sleep(10)
       
       # 启动进程
       process = mp.Process(target=worker)
       process.start()
       
       # 开始监控
       watcher = ProcessWatcher(process.pid, interval=0.5)
       watcher.start_monitoring()
       
       # 等待进程完成
       process.join()
       
       # 停止监控并获取统计
       watcher.stop_monitoring()
       stats = watcher.get_statistics()
       print(f"Monitoring statistics: {stats}")

**进程树监控**

.. code-block:: python

   import liberprocess as lp

   def monitor_process_tree(root_pid):
       """监控进程树"""
       monitor = lp.ProcessMonitor()
       
       def print_process_tree(pid, level=0):
           indent = "  " * level
           info = monitor.get_process_info(pid)
           
           if info:
               print(f"{indent}PID {pid}: {info['name']} "
                     f"(CPU: {info['cpu_percent']:.1f}%, "
                     f"Memory: {info['memory_info']['rss']/1024/1024:.1f}MB)")
               
               # 递归监控子进程
               children = monitor.get_children(pid)
               for child_pid in children:
                   print_process_tree(child_pid, level + 1)
       
       print_process_tree(root_pid)

性能收集器 (PerformanceCollector)
---------------------------------

.. automodule:: liberprocess.monitoring.performance_collector
   :members:
   :undoc-members:
   :show-inheritance:

性能收集器提供了系统级和进程级的性能数据收集功能。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   import time
   import json

   def main():
       # 创建性能收集器
       collector = lp.PerformanceCollector()
       
       # 收集系统性能数据
       system_perf = collector.collect_system_performance()
       print("System Performance:")
       print(json.dumps(system_perf, indent=2))
       
       # 收集当前进程性能数据
       import os
       current_pid = os.getpid()
       process_perf = collector.collect_process_performance(current_pid)
       print(f"\nProcess {current_pid} Performance:")
       print(json.dumps(process_perf, indent=2))
       
       # 持续收集性能数据
       print("\nContinuous monitoring for 10 seconds...")
       for i in range(10):
           perf_data = collector.collect_system_performance()
           cpu_percent = perf_data.get('cpu_percent', 0)
           memory_percent = perf_data.get('memory_percent', 0)
           
           print(f"Time {i+1:2d}: CPU {cpu_percent:5.1f}%, "
                 f"Memory {memory_percent:5.1f}%")
           time.sleep(1)

   if __name__ == '__main__':
       main()

主要方法
~~~~~~~~

.. automethod:: liberprocess.monitoring.performance_collector.PerformanceCollector.collect_process_metrics
.. automethod:: liberprocess.monitoring.performance_collector.PerformanceCollector.start_collection
.. automethod:: liberprocess.monitoring.performance_collector.PerformanceCollector.stop_collection
.. automethod:: liberprocess.monitoring.performance_collector.PerformanceCollector.add_process
.. automethod:: liberprocess.monitoring.performance_collector.PerformanceCollector.remove_process
.. automethod:: liberprocess.monitoring.performance_collector.PerformanceCollector.get_metric_history
.. automethod:: liberprocess.monitoring.performance_collector.PerformanceCollector.get_snapshot_history
.. automethod:: liberprocess.monitoring.performance_collector.PerformanceCollector.get_metric_stats

高级用法
~~~~~~~~

**性能基准测试**

.. code-block:: python

   import liberprocess as lp
   import time
   import statistics

   class PerformanceBenchmark:
       def __init__(self):
           self.collector = lp.PerformanceCollector()
           self.baseline_data = None
           self.test_data = []
       
       def establish_baseline(self, duration=10):
           """建立性能基线"""
           print(f"Establishing baseline for {duration} seconds...")
           
           samples = []
           start_time = time.time()
           
           while time.time() - start_time < duration:
               perf_data = self.collector.collect_system_performance()
               samples.append(perf_data)
               time.sleep(0.5)
           
           # 计算基线统计
           cpu_values = [s['cpu_percent'] for s in samples]
           memory_values = [s['memory_percent'] for s in samples]
           
           self.baseline_data = {
               'avg_cpu': statistics.mean(cpu_values),
               'std_cpu': statistics.stdev(cpu_values) if len(cpu_values) > 1 else 0,
               'avg_memory': statistics.mean(memory_values),
               'std_memory': statistics.stdev(memory_values) if len(memory_values) > 1 else 0,
               'sample_count': len(samples)
           }
           
           print(f"Baseline established: {self.baseline_data}")
       
       def run_test(self, test_function, *args, **kwargs):
           """运行性能测试"""
           if not self.baseline_data:
               raise ValueError("Baseline not established")
           
           print("Starting performance test...")
           
           # 开始监控
           start_time = time.time()
           start_perf = self.collector.collect_system_performance()
           
           # 运行测试函数
           result = test_function(*args, **kwargs)
           
           # 结束监控
           end_time = time.time()
           end_perf = self.collector.collect_system_performance()
           
           # 记录测试数据
           test_data = {
               'duration': end_time - start_time,
               'start_perf': start_perf,
               'end_perf': end_perf,
               'result': result
           }
           
           self.test_data.append(test_data)
           return result
       
       def analyze_performance(self):
           """分析性能结果"""
           if not self.test_data:
               return None
           
           analysis = {
               'baseline': self.baseline_data,
               'tests': [],
               'summary': {}
           }
           
           for i, test in enumerate(self.test_data):
               cpu_increase = (test['end_perf']['cpu_percent'] - 
                             test['start_perf']['cpu_percent'])
               memory_increase = (test['end_perf']['memory_percent'] - 
                                test['start_perf']['memory_percent'])
               
               test_analysis = {
                   'test_id': i,
                   'duration': test['duration'],
                   'cpu_increase': cpu_increase,
                   'memory_increase': memory_increase,
                   'cpu_vs_baseline': cpu_increase - self.baseline_data['avg_cpu'],
                   'memory_vs_baseline': memory_increase - self.baseline_data['avg_memory']
               }
               
               analysis['tests'].append(test_analysis)
           
           return analysis

   # 使用示例
   def cpu_intensive_task():
       """CPU密集型任务"""
       result = 0
       for i in range(1000000):
           result += i * i
       return result

   def benchmark_example():
       benchmark = PerformanceBenchmark()
       
       # 建立基线
       benchmark.establish_baseline(duration=5)
       
       # 运行测试
       result = benchmark.run_test(cpu_intensive_task)
       print(f"Test result: {result}")
       
       # 分析性能
       analysis = benchmark.analyze_performance()
       print(f"Performance analysis: {analysis}")

资源管理器 (ResourceManager)
----------------------------

.. automodule:: liberprocess.monitoring.resource_manager
   :members:
   :undoc-members:
   :show-inheritance:

资源管理器提供了系统资源的监控和管理功能，包括内存、CPU和磁盘资源。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   import time

   def main():
       # 创建资源管理器
       resource_manager = lp.ResourceManager()
       
       # 获取系统资源信息
       resources = resource_manager.get_system_resources()
       print("System Resources:")
       print(f"  CPU cores: {resources['cpu_count']}")
       print(f"  Total memory: {resources['total_memory'] / 1024**3:.1f} GB")
       print(f"  Available memory: {resources['available_memory'] / 1024**3:.1f} GB")
       print(f"  Disk usage: {resources['disk_usage']['percent']:.1f}%")
       
       # 监控资源使用
       print("\nMonitoring resource usage...")
       for i in range(5):
           usage = resource_manager.get_resource_usage()
           print(f"CPU: {usage['cpu_percent']:5.1f}%, "
                 f"Memory: {usage['memory_percent']:5.1f}%, "
                 f"Disk I/O: {usage['disk_io']['read_bytes']/1024/1024:.1f}MB read")
           time.sleep(1)
       
       # 检查资源限制
       limits = {
           'max_cpu_percent': 80.0,
           'max_memory_percent': 90.0,
           'max_disk_percent': 95.0
       }
       
       violations = resource_manager.check_resource_limits(limits)
       if violations:
           print(f"\nResource limit violations: {violations}")
       else:
           print("\nAll resource usage within limits")

   if __name__ == '__main__':
       main()

主要方法
~~~~~~~~

.. automethod:: liberprocess.monitoring.resource_manager.ResourceManager.get_system_resource_info
.. automethod:: liberprocess.monitoring.resource_manager.ResourceManager.get_current_resource_usage
.. automethod:: liberprocess.monitoring.resource_manager.ResourceManager.check_resource_limits
.. automethod:: liberprocess.monitoring.resource_manager.ResourceManager.add_resource_limit
.. automethod:: liberprocess.monitoring.resource_manager.ResourceManager.remove_resource_limit
.. automethod:: liberprocess.monitoring.resource_manager.ResourceManager.start_monitoring

高级用法
~~~~~~~~

**资源警报系统**

.. code-block:: python

   import liberprocess as lp
   import threading
   import time
   from datetime import datetime

   class ResourceAlertSystem:
       def __init__(self, thresholds=None):
           self.resource_manager = lp.ResourceManager()
           self.thresholds = thresholds or {
               'cpu_percent': 80.0,
               'memory_percent': 85.0,
               'disk_percent': 90.0
           }
           self.alerts = []
           self.monitoring = False
           self.monitor_thread = None
       
       def start_monitoring(self, interval=5.0):
           """开始资源监控"""
           self.monitoring = True
           self.monitor_thread = threading.Thread(
               target=self._monitor_loop,
               args=(interval,)
           )
           self.monitor_thread.start()
           print("Resource monitoring started")
       
       def stop_monitoring(self):
           """停止资源监控"""
           self.monitoring = False
           if self.monitor_thread:
               self.monitor_thread.join()
           print("Resource monitoring stopped")
       
       def _monitor_loop(self, interval):
           """监控循环"""
           while self.monitoring:
               try:
                   usage = self.resource_manager.get_resource_usage()
                   self._check_thresholds(usage)
                   time.sleep(interval)
               except Exception as e:
                   print(f"Monitoring error: {e}")
       
       def _check_thresholds(self, usage):
           """检查阈值"""
           timestamp = datetime.now()
           
           # 检查CPU使用率
           if usage['cpu_percent'] > self.thresholds['cpu_percent']:
               alert = {
                   'timestamp': timestamp,
                   'type': 'cpu_high',
                   'value': usage['cpu_percent'],
                   'threshold': self.thresholds['cpu_percent']
               }
               self.alerts.append(alert)
               self._trigger_alert(alert)
           
           # 检查内存使用率
           if usage['memory_percent'] > self.thresholds['memory_percent']:
               alert = {
                   'timestamp': timestamp,
                   'type': 'memory_high',
                   'value': usage['memory_percent'],
                   'threshold': self.thresholds['memory_percent']
               }
               self.alerts.append(alert)
               self._trigger_alert(alert)
       
       def _trigger_alert(self, alert):
           """触发警报"""
           print(f"ALERT [{alert['timestamp']}]: "
                 f"{alert['type']} - {alert['value']:.1f}% "
                 f"(threshold: {alert['threshold']:.1f}%)")
       
       def get_alert_summary(self):
           """获取警报摘要"""
           if not self.alerts:
               return "No alerts"
           
           alert_counts = {}
           for alert in self.alerts:
               alert_type = alert['type']
               alert_counts[alert_type] = alert_counts.get(alert_type, 0) + 1
           
           return {
               'total_alerts': len(self.alerts),
               'alert_counts': alert_counts,
               'latest_alert': self.alerts[-1] if self.alerts else None
           }

   # 使用示例
   def alert_system_example():
       # 创建警报系统
       alert_system = ResourceAlertSystem({
           'cpu_percent': 50.0,  # 降低阈值用于演示
           'memory_percent': 70.0,
           'disk_percent': 90.0
       })
       
       # 开始监控
       alert_system.start_monitoring(interval=2.0)
       
       # 模拟高CPU使用
       def cpu_stress():
           start = time.time()
           while time.time() - start < 10:
               sum(i * i for i in range(10000))
       
       import threading
       stress_thread = threading.Thread(target=cpu_stress)
       stress_thread.start()
       
       # 等待一段时间
       time.sleep(15)
       
       # 停止监控
       alert_system.stop_monitoring()
       stress_thread.join()
       
       # 获取警报摘要
       summary = alert_system.get_alert_summary()
       print(f"Alert summary: {summary}")

**进程资源限制**

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import os

   def memory_intensive_task():
       """内存密集型任务"""
       # 分配大量内存
       data = []
       for i in range(1000):
           data.append([0] * 100000)  # 约400MB
           time.sleep(0.1)
       return len(data)

   def resource_limit_example():
       resource_manager = lp.ResourceManager()
       
       # 启动内存密集型进程
       process = mp.Process(target=memory_intensive_task)
       process.start()
       
       # 设置进程优先级（降低优先级）
       try:
           resource_manager.set_process_priority(process.pid, priority='low')
           print(f"Set low priority for process {process.pid}")
       except Exception as e:
           print(f"Failed to set priority: {e}")
       
       # 监控进程资源使用
       monitor = lp.ProcessMonitor()
       
       while process.is_alive():
           info = monitor.get_process_info(process.pid)
           if info:
               memory_mb = info['memory_info']['rss'] / 1024 / 1024
               print(f"Process {process.pid}: {memory_mb:.1f}MB memory")
               
               # 如果内存使用过高，终止进程
               if memory_mb > 500:  # 500MB限制
                   print("Memory limit exceeded, terminating process")
                   process.terminate()
                   break
           
           time.sleep(1)
       
       process.join()
       print("Process completed")

监控最佳实践
------------

1. **监控策略**
   - 选择合适的监控间隔
   - 避免过度监控影响性能
   - 实现分层监控（系统级、进程级）

2. **数据存储**
   - 使用时间序列数据库
   - 实现数据压缩和归档
   - 设置数据保留策略

3. **警报机制**
   - 设置合理的阈值
   - 实现警报去重
   - 提供多种通知方式

4. **性能优化**
   - 批量收集数据
   - 使用异步监控
   - 缓存频繁访问的数据

错误处理
--------

.. code-block:: python

   import liberprocess as lp
   import psutil

   def safe_monitoring_example():
       monitor = lp.ProcessMonitor()
       collector = lp.PerformanceCollector()
       
       try:
           # 监控不存在的进程
           info = monitor.get_process_info(99999)
           if info is None:
               print("Process not found")
       
       except psutil.NoSuchProcess:
           print("Process does not exist")
       
       except psutil.AccessDenied:
           print("Access denied to process")
       
       except Exception as e:
           print(f"Monitoring error: {e}")
       
       try:
           # 收集性能数据
           perf_data = collector.collect_system_performance()
           if not perf_data:
               print("Failed to collect performance data")
       
       except Exception as e:
           print(f"Performance collection error: {e}")

跨平台注意事项
--------------

不同操作系统的监控功能差异：

**Windows**
  - 某些进程信息可能需要管理员权限
  - 进程优先级设置有限制
  - 网络统计信息格式不同

**Linux**
  - 支持更详细的进程信息
  - 可以访问 /proc 文件系统
  - 支持 cgroups 资源限制

**macOS**
  - 某些系统调用需要特殊权限
  - 进程监控功能与Linux类似
  - 资源限制实现方式不同