实际应用示例
============

本章提供了 liberprocess 库在实际项目中的应用示例，涵盖了常见的使用场景和最佳实践。

.. contents:: 目录
   :local:
   :depth: 2

数据处理管道
------------

大规模数据处理
~~~~~~~~~~~~~~

处理大量CSV文件的并行数据处理管道：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import pandas as pd
   import os
   import time
   import glob
   from pathlib import Path

   def process_csv_file(file_path, output_dir):
       """处理单个CSV文件"""
       try:
           print(f"Processing {file_path}")
           
           # 读取CSV文件
           df = pd.read_csv(file_path)
           
           # 数据清洗
           df = df.dropna()  # 删除空值
           df = df.drop_duplicates()  # 删除重复行
           
           # 数据转换
           if 'date' in df.columns:
               df['date'] = pd.to_datetime(df['date'])
           
           # 数据聚合
           if 'amount' in df.columns:
               df['amount_normalized'] = (df['amount'] - df['amount'].mean()) / df['amount'].std()
           
           # 保存处理后的文件
           output_file = os.path.join(output_dir, f"processed_{os.path.basename(file_path)}")
           df.to_csv(output_file, index=False)
           
           return {
               'file': file_path,
               'rows_processed': len(df),
               'output_file': output_file,
               'success': True
           }
           
       except Exception as e:
           return {
               'file': file_path,
               'error': str(e),
               'success': False
           }

   def data_validator_worker(input_queue, output_queue, validator):
       """数据验证工作进程"""
       schema = {
           'file': {'type': str},
           'rows_processed': {'type': int, 'min': 0},
           'success': {'type': bool}
       }
       
       while True:
           try:
               result = input_queue.receive(timeout=5.0)
               if result is None:
                   break
               
               # 验证结果数据
               if validator.validate(result, schema):
                   output_queue.send(result)
               else:
                   print(f"Invalid result data: {result}")
           
           except Exception as e:
               print(f"Validator error: {e}")
               break
       
       output_queue.send(None)  # 结束信号

   def create_data_processing_pipeline(input_dir, output_dir, max_workers=4):
       """创建数据处理管道"""
       
       # 确保输出目录存在
       Path(output_dir).mkdir(parents=True, exist_ok=True)
       
       # 获取所有CSV文件
       csv_files = glob.glob(os.path.join(input_dir, "*.csv"))
       print(f"Found {len(csv_files)} CSV files to process")
       
       if not csv_files:
           print("No CSV files found")
           return
       
       # 创建通信队列
       result_queue = lp.QueueCommunication(maxsize=50)
       validated_queue = lp.QueueCommunication(maxsize=50)
       
       # 创建验证器
       validator = lp.DataValidator()
       
       # 创建进程池
       pool = lp.ProcessPool(processes=max_workers)
       
       try:
           # 启动验证器进程
           validator_process = mp.Process(
               target=data_validator_worker,
               args=(result_queue, validated_queue, validator)
           )
           validator_process.start()
           
           # 提交处理任务
           futures = []
           for csv_file in csv_files:
               future = pool.submit(process_csv_file, csv_file, output_dir)
               futures.append(future)
           
           # 收集结果
           processed_count = 0
           failed_count = 0
           
           for future in futures:
               try:
                   result = future.result(timeout=60)
                   result_queue.send(result)
                   
                   if result['success']:
                       processed_count += 1
                       print(f"✓ Processed {result['file']}: {result['rows_processed']} rows")
                   else:
                       failed_count += 1
                       print(f"✗ Failed {result['file']}: {result['error']}")
               
               except Exception as e:
                   failed_count += 1
                   print(f"✗ Task exception: {e}")
           
           # 结束验证器
           result_queue.send(None)
           validator_process.join()
           
           # 收集验证后的结果
           validated_results = []
           while True:
               validated_result = validated_queue.receive(timeout=5.0)
               if validated_result is None:
                   break
               validated_results.append(validated_result)
           
           print(f"\nProcessing Summary:")
           print(f"Total files: {len(csv_files)}")
           print(f"Successfully processed: {processed_count}")
           print(f"Failed: {failed_count}")
           print(f"Validated results: {len(validated_results)}")
           
       finally:
           pool.close()
           result_queue.close()
           validated_queue.close()

   def main():
       # 示例用法
       input_directory = "./data/input"
       output_directory = "./data/output"
       
       create_data_processing_pipeline(input_directory, output_directory, max_workers=4)

   if __name__ == '__main__':
       main()

实时数据流处理
~~~~~~~~~~~~~~

处理实时数据流的示例：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import random
   import json
   from datetime import datetime
   from collections import deque

   class DataStreamProcessor:
       """数据流处理器"""
       
       def __init__(self, buffer_size=1000):
           self.input_queue = lp.QueueCommunication(maxsize=buffer_size)
           self.output_queue = lp.QueueCommunication(maxsize=buffer_size)
           self.error_queue = lp.QueueCommunication(maxsize=100)
           self.running = mp.Value('b', True)
           self.stats = mp.Manager().dict({
               'processed': 0,
               'errors': 0,
               'start_time': time.time()
           })
       
       def data_generator(self, rate_per_second=10):
           """数据生成器"""
           print(f"Data generator started, rate: {rate_per_second}/s")
           
           counter = 0
           while self.running.value:
               # 生成模拟数据
               data = {
                   'id': counter,
                   'timestamp': datetime.now().isoformat(),
                   'sensor_id': random.randint(1, 10),
                   'temperature': random.uniform(20.0, 35.0),
                   'humidity': random.uniform(30.0, 80.0),
                   'pressure': random.uniform(1000.0, 1020.0)
               }
               
               try:
                   self.input_queue.send(data, timeout=1.0)
                   counter += 1
               except Exception as e:
                   print(f"Generator error: {e}")
                   break
               
               # 控制生成速率
               time.sleep(1.0 / rate_per_second)
           
           print("Data generator stopped")
       
       def data_processor(self, processor_id):
           """数据处理器"""
           print(f"Processor {processor_id} started")
           
           while self.running.value:
               try:
                   # 接收数据
                   data = self.input_queue.receive(timeout=2.0)
                   if data is None:
                       continue
                   
                   # 数据验证
                   if not self._validate_data(data):
                       self.error_queue.send({
                           'type': 'validation_error',
                           'data': data,
                           'processor_id': processor_id
                       })
                       self.stats['errors'] += 1
                       continue
                   
                   # 数据处理
                   processed_data = self._process_data(data)
                   
                   # 发送处理后的数据
                   self.output_queue.send(processed_data)
                   self.stats['processed'] += 1
               
               except Exception as e:
                   self.error_queue.send({
                       'type': 'processing_error',
                       'error': str(e),
                       'processor_id': processor_id
                   })
                   self.stats['errors'] += 1
           
           print(f"Processor {processor_id} stopped")
       
       def _validate_data(self, data):
           """验证数据"""
           required_fields = ['id', 'timestamp', 'sensor_id', 'temperature', 'humidity', 'pressure']
           
           for field in required_fields:
               if field not in data:
                   return False
           
           # 范围检查
           if not (0 <= data['temperature'] <= 50):
               return False
           if not (0 <= data['humidity'] <= 100):
               return False
           if not (900 <= data['pressure'] <= 1100):
               return False
           
           return True
       
       def _process_data(self, data):
           """处理数据"""
           # 计算热指数
           temp_c = data['temperature']
           humidity = data['humidity']
           heat_index = temp_c + 0.5 * (humidity / 100) * (temp_c - 14.5)
           
           # 添加处理时间戳
           processed_data = data.copy()
           processed_data.update({
               'heat_index': round(heat_index, 2),
               'processed_at': datetime.now().isoformat(),
               'status': 'normal' if heat_index < 30 else 'warning' if heat_index < 35 else 'alert'
           })
           
           return processed_data
       
       def data_aggregator(self, window_size=10):
           """数据聚合器"""
           print(f"Aggregator started, window size: {window_size}")
           
           window = deque(maxlen=window_size)
           
           while self.running.value:
               try:
                   data = self.output_queue.receive(timeout=2.0)
                   if data is None:
                       continue
                   
                   window.append(data)
                   
                   # 当窗口满时进行聚合
                   if len(window) == window_size:
                       aggregated = self._aggregate_window(list(window))
                       print(f"Aggregated data: {aggregated}")
               
               except Exception as e:
                   print(f"Aggregator error: {e}")
           
           print("Aggregator stopped")
       
       def _aggregate_window(self, window_data):
           """聚合窗口数据"""
           if not window_data:
               return None
           
           temperatures = [d['temperature'] for d in window_data]
           humidities = [d['humidity'] for d in window_data]
           pressures = [d['pressure'] for d in window_data]
           heat_indices = [d['heat_index'] for d in window_data]
           
           return {
               'window_start': window_data[0]['timestamp'],
               'window_end': window_data[-1]['timestamp'],
               'count': len(window_data),
               'temperature': {
                   'avg': sum(temperatures) / len(temperatures),
                   'min': min(temperatures),
                   'max': max(temperatures)
               },
               'humidity': {
                   'avg': sum(humidities) / len(humidities),
                   'min': min(humidities),
                   'max': max(humidities)
               },
               'pressure': {
                   'avg': sum(pressures) / len(pressures),
                   'min': min(pressures),
                   'max': max(pressures)
               },
               'heat_index': {
                   'avg': sum(heat_indices) / len(heat_indices),
                   'min': min(heat_indices),
                   'max': max(heat_indices)
               },
               'alerts': len([d for d in window_data if d['status'] == 'alert'])
           }
       
       def error_handler(self):
           """错误处理器"""
           print("Error handler started")
           
           while self.running.value:
               try:
                   error = self.error_queue.receive(timeout=2.0)
                   if error is None:
                       continue
                   
                   print(f"Error: {error['type']} - {error}")
               
               except Exception as e:
                   print(f"Error handler exception: {e}")
           
           print("Error handler stopped")
       
       def monitor(self):
           """监控器"""
           print("Monitor started")
           
           while self.running.value:
               time.sleep(5)  # 每5秒报告一次
               
               current_time = time.time()
               elapsed = current_time - self.stats['start_time']
               
               if elapsed > 0:
                   rate = self.stats['processed'] / elapsed
                   error_rate = self.stats['errors'] / elapsed if self.stats['errors'] > 0 else 0
                   
                   print(f"Monitor: Processed {self.stats['processed']} items, "
                         f"Rate: {rate:.2f}/s, Errors: {self.stats['errors']} ({error_rate:.2f}/s)")
           
           print("Monitor stopped")
       
       def start(self, num_processors=3, duration=30):
           """启动数据流处理"""
           print(f"Starting data stream processing with {num_processors} processors for {duration}s")
           
           processes = []
           
           try:
               # 启动数据生成器
               generator = mp.Process(target=self.data_generator, args=(5,))
               generator.start()
               processes.append(generator)
               
               # 启动数据处理器
               for i in range(num_processors):
                   processor = mp.Process(target=self.data_processor, args=(i+1,))
                   processor.start()
                   processes.append(processor)
               
               # 启动聚合器
               aggregator = mp.Process(target=self.data_aggregator, args=(10,))
               aggregator.start()
               processes.append(aggregator)
               
               # 启动错误处理器
               error_handler = mp.Process(target=self.error_handler)
               error_handler.start()
               processes.append(error_handler)
               
               # 启动监控器
               monitor = mp.Process(target=self.monitor)
               monitor.start()
               processes.append(monitor)
               
               # 运行指定时间
               time.sleep(duration)
               
           finally:
               # 停止所有进程
               print("Stopping data stream processing...")
               self.running.value = False
               
               for process in processes:
                   process.join(timeout=5)
                   if process.is_alive():
                       process.terminate()
                       process.join()
               
               # 清理资源
               self.input_queue.close()
               self.output_queue.close()
               self.error_queue.close()
               
               print("Data stream processing stopped")

   def main():
       processor = DataStreamProcessor()
       processor.start(num_processors=3, duration=30)

   if __name__ == '__main__':
       main()

Web服务应用
-----------

并发Web爬虫
~~~~~~~~~~~

使用进程池实现高效的Web爬虫：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import requests
   import time
   import json
   import os
   from urllib.parse import urljoin, urlparse
   from bs4 import BeautifulSoup
   from concurrent.futures import as_completed

   class WebCrawler:
       """Web爬虫"""
       
       def __init__(self, max_workers=5, delay=1.0):
           self.max_workers = max_workers
           self.delay = delay
           self.session = requests.Session()
           self.session.headers.update({
               'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
           })
       
       def crawl_page(self, url, output_dir):
           """爬取单个页面"""
           try:
               print(f"Crawling: {url}")
               
               # 发送请求
               response = self.session.get(url, timeout=10)
               response.raise_for_status()
               
               # 解析HTML
               soup = BeautifulSoup(response.content, 'html.parser')
               
               # 提取信息
               title = soup.find('title')
               title_text = title.get_text().strip() if title else 'No Title'
               
               # 提取链接
               links = []
               for link in soup.find_all('a', href=True):
                   href = link['href']
                   absolute_url = urljoin(url, href)
                   links.append({
                       'text': link.get_text().strip(),
                       'url': absolute_url
                   })
               
               # 提取图片
               images = []
               for img in soup.find_all('img', src=True):
                   src = img['src']
                   absolute_url = urljoin(url, src)
                   images.append({
                       'alt': img.get('alt', ''),
                       'url': absolute_url
                   })
               
               # 保存结果
               result = {
                   'url': url,
                   'title': title_text,
                   'links': links[:20],  # 限制链接数量
                   'images': images[:10],  # 限制图片数量
                   'crawled_at': time.time(),
                   'status_code': response.status_code,
                   'content_length': len(response.content)
               }
               
               # 保存到文件
               parsed_url = urlparse(url)
               filename = f"{parsed_url.netloc}_{int(time.time())}.json"
               filepath = os.path.join(output_dir, filename)
               
               with open(filepath, 'w', encoding='utf-8') as f:
                   json.dump(result, f, ensure_ascii=False, indent=2)
               
               # 延迟以避免过于频繁的请求
               time.sleep(self.delay)
               
               return {
                   'url': url,
                   'success': True,
                   'title': title_text,
                   'links_count': len(links),
                   'images_count': len(images),
                   'file_path': filepath
               }
               
           except requests.RequestException as e:
               return {
                   'url': url,
                   'success': False,
                   'error': f"Request error: {str(e)}"
               }
           except Exception as e:
               return {
                   'url': url,
                   'success': False,
                   'error': f"General error: {str(e)}"
               }

   def url_validator(url):
       """验证URL"""
       try:
           parsed = urlparse(url)
           return bool(parsed.netloc) and parsed.scheme in ['http', 'https']
       except:
           return False

   def crawl_urls_parallel(urls, output_dir, max_workers=5, delay=1.0):
       """并行爬取URL列表"""
       
       # 创建输出目录
       os.makedirs(output_dir, exist_ok=True)
       
       # 过滤有效URL
       valid_urls = [url for url in urls if url_validator(url)]
       print(f"Valid URLs: {len(valid_urls)} out of {len(urls)}")
       
       if not valid_urls:
           print("No valid URLs to crawl")
           return
       
       # 创建爬虫实例
       crawler = WebCrawler(max_workers=max_workers, delay=delay)
       
       # 创建进程池
       pool = lp.ProcessPool(processes=max_workers)
       
       try:
           # 提交爬取任务
           futures = []
           for url in valid_urls:
               future = pool.submit(crawler.crawl_page, url, output_dir)
               futures.append(future)
           
           # 收集结果
           results = []
           successful = 0
           failed = 0
           
           for future in as_completed(futures):
               try:
                   result = future.result(timeout=30)
                   results.append(result)
                   
                   if result['success']:
                       successful += 1
                       print(f"✓ {result['url']}: {result['title'][:50]}...")
                   else:
                       failed += 1
                       print(f"✗ {result['url']}: {result['error']}")
               
               except Exception as e:
                   failed += 1
                   print(f"✗ Task exception: {e}")
           
           # 生成报告
           report = {
               'total_urls': len(urls),
               'valid_urls': len(valid_urls),
               'successful': successful,
               'failed': failed,
               'success_rate': successful / len(valid_urls) * 100 if valid_urls else 0,
               'results': results
           }
           
           # 保存报告
           report_file = os.path.join(output_dir, 'crawl_report.json')
           with open(report_file, 'w', encoding='utf-8') as f:
               json.dump(report, f, ensure_ascii=False, indent=2)
           
           print(f"\nCrawling Summary:")
           print(f"Total URLs: {report['total_urls']}")
           print(f"Valid URLs: {report['valid_urls']}")
           print(f"Successful: {report['successful']}")
           print(f"Failed: {report['failed']}")
           print(f"Success Rate: {report['success_rate']:.1f}%")
           print(f"Report saved to: {report_file}")
           
       finally:
           pool.close()

   def main():
       # 示例URL列表
       urls = [
           'https://httpbin.org/html',
           'https://httpbin.org/json',
           'https://httpbin.org/xml',
           'https://example.com',
           'https://httpbin.org/status/200',
           'https://httpbin.org/delay/1',
           'https://invalid-url-that-does-not-exist.com',  # 这个会失败
       ]
       
       output_directory = './crawl_results'
       
       crawl_urls_parallel(
           urls=urls,
           output_dir=output_directory,
           max_workers=3,
           delay=0.5
       )

   if __name__ == '__main__':
       main()

API服务器
~~~~~~~~~

使用进程池处理API请求：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import json
   import hashlib
   import random
   from http.server import HTTPServer, BaseHTTPRequestHandler
   from urllib.parse import urlparse, parse_qs
   import threading

   class APIRequestProcessor:
       """API请求处理器"""
       
       def __init__(self, max_workers=4):
           self.pool = lp.ProcessPool(processes=max_workers)
           self.request_queue = lp.QueueCommunication(maxsize=100)
           self.response_cache = {}
           self.stats = {
               'total_requests': 0,
               'successful_requests': 0,
               'failed_requests': 0,
               'cache_hits': 0
           }
       
       def process_calculation_request(self, data):
           """处理计算请求"""
           try:
               operation = data.get('operation')
               numbers = data.get('numbers', [])
               
               if not numbers:
                   raise ValueError("No numbers provided")
               
               # 模拟复杂计算
               time.sleep(random.uniform(0.1, 0.5))
               
               if operation == 'sum':
                   result = sum(numbers)
               elif operation == 'product':
                   result = 1
                   for num in numbers:
                       result *= num
               elif operation == 'average':
                   result = sum(numbers) / len(numbers)
               elif operation == 'fibonacci':
                   n = int(numbers[0]) if numbers else 10
                   result = self._fibonacci(n)
               elif operation == 'prime_check':
                   n = int(numbers[0]) if numbers else 2
                   result = self._is_prime(n)
               else:
                   raise ValueError(f"Unknown operation: {operation}")
               
               return {
                   'success': True,
                   'result': result,
                   'operation': operation,
                   'input_count': len(numbers)
               }
               
           except Exception as e:
               return {
                   'success': False,
                   'error': str(e)
               }
       
       def _fibonacci(self, n):
           """计算斐波那契数"""
           if n <= 1:
               return n
           a, b = 0, 1
           for _ in range(2, n + 1):
               a, b = b, a + b
           return b
       
       def _is_prime(self, n):
           """检查是否为质数"""
           if n < 2:
               return False
           for i in range(2, int(n ** 0.5) + 1):
               if n % i == 0:
                   return False
           return True
       
       def process_data_analysis_request(self, data):
           """处理数据分析请求"""
           try:
               dataset = data.get('dataset', [])
               analysis_type = data.get('type', 'basic')
               
               if not dataset:
                   raise ValueError("No dataset provided")
               
               # 模拟数据分析
               time.sleep(random.uniform(0.2, 0.8))
               
               if analysis_type == 'basic':
                   result = {
                       'count': len(dataset),
                       'sum': sum(dataset),
                       'average': sum(dataset) / len(dataset),
                       'min': min(dataset),
                       'max': max(dataset)
                   }
               elif analysis_type == 'statistical':
                   mean = sum(dataset) / len(dataset)
                   variance = sum((x - mean) ** 2 for x in dataset) / len(dataset)
                   std_dev = variance ** 0.5
                   
                   result = {
                       'mean': mean,
                       'variance': variance,
                       'std_deviation': std_dev,
                       'median': sorted(dataset)[len(dataset) // 2]
                   }
               else:
                   raise ValueError(f"Unknown analysis type: {analysis_type}")
               
               return {
                   'success': True,
                   'result': result,
                   'analysis_type': analysis_type,
                   'dataset_size': len(dataset)
               }
               
           except Exception as e:
               return {
                   'success': False,
                   'error': str(e)
               }
       
       def get_cache_key(self, endpoint, data):
           """生成缓存键"""
           content = f"{endpoint}:{json.dumps(data, sort_keys=True)}"
           return hashlib.md5(content.encode()).hexdigest()
       
       def process_request(self, endpoint, data):
           """处理请求"""
           self.stats['total_requests'] += 1
           
           # 检查缓存
           cache_key = self.get_cache_key(endpoint, data)
           if cache_key in self.response_cache:
               self.stats['cache_hits'] += 1
               cached_response = self.response_cache[cache_key].copy()
               cached_response['from_cache'] = True
               return cached_response
           
           try:
               # 根据端点选择处理器
               if endpoint == '/api/calculate':
                   future = self.pool.submit(self.process_calculation_request, data)
               elif endpoint == '/api/analyze':
                   future = self.pool.submit(self.process_data_analysis_request, data)
               else:
                   return {
                       'success': False,
                       'error': f"Unknown endpoint: {endpoint}"
                   }
               
               # 获取结果
               result = future.result(timeout=10)
               
               # 缓存成功的结果
               if result.get('success'):
                   self.response_cache[cache_key] = result.copy()
                   self.stats['successful_requests'] += 1
               else:
                   self.stats['failed_requests'] += 1
               
               result['from_cache'] = False
               return result
               
           except Exception as e:
               self.stats['failed_requests'] += 1
               return {
                   'success': False,
                   'error': f"Processing error: {str(e)}"
               }
       
       def get_stats(self):
           """获取统计信息"""
           stats = self.stats.copy()
           stats['cache_size'] = len(self.response_cache)
           if stats['total_requests'] > 0:
               stats['success_rate'] = stats['successful_requests'] / stats['total_requests'] * 100
               stats['cache_hit_rate'] = stats['cache_hits'] / stats['total_requests'] * 100
           else:
               stats['success_rate'] = 0
               stats['cache_hit_rate'] = 0
           return stats
       
       def cleanup(self):
           """清理资源"""
           self.pool.close()
           self.request_queue.close()

   class APIHandler(BaseHTTPRequestHandler):
       """HTTP请求处理器"""
       
       def __init__(self, processor, *args, **kwargs):
           self.processor = processor
           super().__init__(*args, **kwargs)
       
       def do_POST(self):
           """处理POST请求"""
           try:
               # 读取请求数据
               content_length = int(self.headers['Content-Length'])
               post_data = self.rfile.read(content_length)
               data = json.loads(post_data.decode('utf-8'))
               
               # 处理请求
               result = self.processor.process_request(self.path, data)
               
               # 发送响应
               self.send_response(200)
               self.send_header('Content-Type', 'application/json')
               self.end_headers()
               
               response = json.dumps(result, indent=2)
               self.wfile.write(response.encode('utf-8'))
               
           except Exception as e:
               self.send_error(500, f"Server error: {str(e)}")
       
       def do_GET(self):
           """处理GET请求"""
           if self.path == '/api/stats':
               # 返回统计信息
               stats = self.processor.get_stats()
               
               self.send_response(200)
               self.send_header('Content-Type', 'application/json')
               self.end_headers()
               
               response = json.dumps(stats, indent=2)
               self.wfile.write(response.encode('utf-8'))
           else:
               self.send_error(404, "Not found")
       
       def log_message(self, format, *args):
           """自定义日志"""
           print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {format % args}")

   def create_api_server(host='localhost', port=8080, max_workers=4):
       """创建API服务器"""
       processor = APIRequestProcessor(max_workers=max_workers)
       
       # 创建处理器工厂
       def handler_factory(*args, **kwargs):
           return APIHandler(processor, *args, **kwargs)
       
       # 创建HTTP服务器
       server = HTTPServer((host, port), handler_factory)
       
       print(f"API Server starting on http://{host}:{port}")
       print(f"Available endpoints:")
       print(f"  POST /api/calculate - Mathematical calculations")
       print(f"  POST /api/analyze - Data analysis")
       print(f"  GET  /api/stats - Server statistics")
       
       try:
           server.serve_forever()
       except KeyboardInterrupt:
           print("\nShutting down server...")
       finally:
           server.server_close()
           processor.cleanup()

   def test_api_client():
       """测试API客户端"""
       import requests
       
       base_url = "http://localhost:8080"
       
       # 测试计算API
       calc_requests = [
           {'operation': 'sum', 'numbers': [1, 2, 3, 4, 5]},
           {'operation': 'product', 'numbers': [2, 3, 4]},
           {'operation': 'fibonacci', 'numbers': [10]},
           {'operation': 'prime_check', 'numbers': [17]}
       ]
       
       print("Testing calculation API:")
       for req in calc_requests:
           try:
               response = requests.post(f"{base_url}/api/calculate", json=req)
               result = response.json()
               print(f"  {req} -> {result}")
           except Exception as e:
               print(f"  Error: {e}")
       
       # 测试分析API
       analysis_requests = [
           {'type': 'basic', 'dataset': [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]},
           {'type': 'statistical', 'dataset': [10, 20, 30, 40, 50]}
       ]
       
       print("\nTesting analysis API:")
       for req in analysis_requests:
           try:
               response = requests.post(f"{base_url}/api/analyze", json=req)
               result = response.json()
               print(f"  {req['type']} analysis -> {result}")
           except Exception as e:
               print(f"  Error: {e}")
       
       # 获取统计信息
       try:
           response = requests.get(f"{base_url}/api/stats")
           stats = response.json()
           print(f"\nServer statistics: {stats}")
       except Exception as e:
           print(f"Stats error: {e}")

   def main():
       # 在单独的线程中启动服务器
       server_thread = threading.Thread(
           target=create_api_server,
           args=('localhost', 8080, 4)
       )
       server_thread.daemon = True
       server_thread.start()
       
       # 等待服务器启动
       time.sleep(2)
       
       # 运行测试客户端
       test_api_client()

   if __name__ == '__main__':
       main()

机器学习应用
------------

并行模型训练
~~~~~~~~~~~~

使用进程池进行并行机器学习模型训练：

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import numpy as np
   import time
   import json
   import pickle
   from sklearn.datasets import make_classification, make_regression
   from sklearn.model_selection import train_test_split, cross_val_score
   from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
   from sklearn.svm import SVC, SVR
   from sklearn.linear_model import LogisticRegression, LinearRegression
   from sklearn.metrics import accuracy_score, mean_squared_error, r2_score
   from concurrent.futures import as_completed

   def generate_classification_dataset(n_samples=1000, n_features=20, n_classes=2):
       """生成分类数据集"""
       X, y = make_classification(
           n_samples=n_samples,
           n_features=n_features,
           n_classes=n_classes,
           n_redundant=0,
           n_informative=n_features//2,
           random_state=42
       )
       return train_test_split(X, y, test_size=0.2, random_state=42)

   def generate_regression_dataset(n_samples=1000, n_features=20):
       """生成回归数据集"""
       X, y = make_regression(
           n_samples=n_samples,
           n_features=n_features,
           noise=0.1,
           random_state=42
       )
       return train_test_split(X, y, test_size=0.2, random_state=42)

   def train_classification_model(model_config, X_train, y_train, X_test, y_test):
       """训练分类模型"""
       try:
           start_time = time.time()
           
           model_name = model_config['name']
           model_params = model_config['params']
           
           print(f"Training {model_name} with params: {model_params}")
           
           # 创建模型
           if model_name == 'RandomForest':
               model = RandomForestClassifier(**model_params, random_state=42)
           elif model_name == 'SVM':
               model = SVC(**model_params, random_state=42)
           elif model_name == 'LogisticRegression':
               model = LogisticRegression(**model_params, random_state=42)
           else:
               raise ValueError(f"Unknown model: {model_name}")
           
           # 训练模型
           model.fit(X_train, y_train)
           
           # 预测
           y_pred = model.predict(X_test)
           
           # 评估
           accuracy = accuracy_score(y_test, y_pred)
           
           # 交叉验证
           cv_scores = cross_val_score(model, X_train, y_train, cv=5)
           
           training_time = time.time() - start_time
           
           result = {
               'model_name': model_name,
               'params': model_params,
               'accuracy': accuracy,
               'cv_mean': cv_scores.mean(),
               'cv_std': cv_scores.std(),
               'training_time': training_time,
               'success': True
           }
           
           print(f"✓ {model_name} completed: accuracy={accuracy:.4f}, time={training_time:.2f}s")
           return result
           
       except Exception as e:
           return {
               'model_name': model_config['name'],
               'params': model_config['params'],
               'error': str(e),
               'success': False
           }

   def train_regression_model(model_config, X_train, y_train, X_test, y_test):
       """训练回归模型"""
       try:
           start_time = time.time()
           
           model_name = model_config['name']
           model_params = model_config['params']
           
           print(f"Training {model_name} with params: {model_params}")
           
           # 创建模型
           if model_name == 'RandomForest':
               model = RandomForestRegressor(**model_params, random_state=42)
           elif model_name == 'SVR':
               model = SVR(**model_params)
           elif model_name == 'LinearRegression':
               model = LinearRegression(**model_params)
           else:
               raise ValueError(f"Unknown model: {model_name}")
           
           # 训练模型
           model.fit(X_train, y_train)
           
           # 预测
           y_pred = model.predict(X_test)
           
           # 评估
           mse = mean_squared_error(y_test, y_pred)
           r2 = r2_score(y_test, y_pred)
           
           # 交叉验证
           cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='r2')
           
           training_time = time.time() - start_time
           
           result = {
               'model_name': model_name,
               'params': model_params,
               'mse': mse,
               'r2': r2,
               'cv_mean': cv_scores.mean(),
               'cv_std': cv_scores.std(),
               'training_time': training_time,
               'success': True
           }
           
           print(f"✓ {model_name} completed: R²={r2:.4f}, time={training_time:.2f}s")
           return result
           
       except Exception as e:
           return {
               'model_name': model_config['name'],
               'params': model_config['params'],
               'error': str(e),
               'success': False
           }

   def parallel_model_training():
       """并行模型训练示例"""
       print("Parallel Machine Learning Model Training")
       print("=" * 50)
       
       # 生成数据集
       print("Generating datasets...")
       X_train_cls, X_test_cls, y_train_cls, y_test_cls = generate_classification_dataset(2000, 30, 3)
       X_train_reg, X_test_reg, y_train_reg, y_test_reg = generate_regression_dataset(2000, 30)
       
       # 定义模型配置
       classification_models = [
           {'name': 'RandomForest', 'params': {'n_estimators': 100, 'max_depth': 10}},
           {'name': 'RandomForest', 'params': {'n_estimators': 200, 'max_depth': 15}},
           {'name': 'SVM', 'params': {'C': 1.0, 'kernel': 'rbf'}},
           {'name': 'SVM', 'params': {'C': 10.0, 'kernel': 'rbf'}},
           {'name': 'LogisticRegression', 'params': {'C': 1.0, 'max_iter': 1000}},
           {'name': 'LogisticRegression', 'params': {'C': 0.1, 'max_iter': 1000}},
       ]
       
       regression_models = [
           {'name': 'RandomForest', 'params': {'n_estimators': 100, 'max_depth': 10}},
           {'name': 'RandomForest', 'params': {'n_estimators': 200, 'max_depth': 15}},
           {'name': 'SVR', 'params': {'C': 1.0, 'kernel': 'rbf'}},
           {'name': 'SVR', 'params': {'C': 10.0, 'kernel': 'rbf'}},
           {'name': 'LinearRegression', 'params': {}},
       ]
       
       # 创建进程池
       pool = lp.ProcessPool(processes=4)
       
       try:
           # 提交分类任务
           print(f"\nSubmitting {len(classification_models)} classification tasks...")
           classification_futures = []
           for model_config in classification_models:
               future = pool.submit(
                   train_classification_model,
                   model_config, X_train_cls, y_train_cls, X_test_cls, y_test_cls
               )
               classification_futures.append(future)
           
           # 提交回归任务
           print(f"Submitting {len(regression_models)} regression tasks...")
           regression_futures = []
           for model_config in regression_models:
               future = pool.submit(
                   train_regression_model,
                   model_config, X_train_reg, y_train_reg, X_test_reg, y_test_reg
               )
               regression_futures.append(future)
           
           # 收集分类结果
           print("\nClassification Results:")
           print("-" * 30)
           classification_results = []
           for future in as_completed(classification_futures):
               try:
                   result = future.result(timeout=60)
                   classification_results.append(result)
                   
                   if result['success']:
                       print(f"{result['model_name']}: accuracy={result['accuracy']:.4f}, "
                             f"cv={result['cv_mean']:.4f}±{result['cv_std']:.4f}")
                   else:
                       print(f"{result['model_name']}: FAILED - {result['error']}")
               except Exception as e:
                   print(f"Task exception: {e}")
           
           # 收集回归结果
           print("\nRegression Results:")
           print("-" * 30)
           regression_results = []
           for future in as_completed(regression_futures):
               try:
                   result = future.result(timeout=60)
                   regression_results.append(result)
                   
                   if result['success']:
                       print(f"{result['model_name']}: R²={result['r2']:.4f}, "
                             f"MSE={result['mse']:.4f}, cv={result['cv_mean']:.4f}±{result['cv_std']:.4f}")
                   else:
                       print(f"{result['model_name']}: FAILED - {result['error']}")
               except Exception as e:
                   print(f"Task exception: {e}")
           
           # 分析结果
           print("\nBest Models:")
           print("-" * 30)
           
           # 最佳分类模型
           successful_cls = [r for r in classification_results if r['success']]
           if successful_cls:
               best_cls = max(successful_cls, key=lambda x: x['accuracy'])
               print(f"Best Classification: {best_cls['model_name']} "
                     f"(accuracy={best_cls['accuracy']:.4f})")
           
           # 最佳回归模型
           successful_reg = [r for r in regression_results if r['success']]
           if successful_reg:
               best_reg = max(successful_reg, key=lambda x: x['r2'])
               print(f"Best Regression: {best_reg['model_name']} "
                     f"(R²={best_reg['r2']:.4f})")
           
           # 保存结果
           results = {
               'classification': classification_results,
               'regression': regression_results,
               'summary': {
                   'total_models': len(classification_results) + len(regression_results),
                   'successful_models': len(successful_cls) + len(successful_reg),
                   'best_classification': best_cls if successful_cls else None,
                   'best_regression': best_reg if successful_reg else None
               }
           }
           
           with open('model_training_results.json', 'w') as f:
               json.dump(results, f, indent=2)
           
           print(f"\nResults saved to model_training_results.json")
           
       finally:
           pool.close()

   def main():
       parallel_model_training()

   if __name__ == '__main__':
       main()

总结
----

这些示例展示了 liberprocess 库在实际项目中的应用：

1. **数据处理管道**: 并行处理大量文件，实时数据流处理
2. **Web服务应用**: 并发爬虫，API服务器
3. **机器学习应用**: 并行模型训练和评估

每个示例都展示了如何：

- 合理设计进程架构
- 处理错误和异常
- 监控性能和资源使用
- 实现数据验证和序列化
- 优化并发性能

通过这些实际应用示例，您可以了解如何在自己的项目中有效使用 liberprocess 库。

更多示例和最佳实践，请参考：

- :doc:`tutorial` - 详细教程
- :doc:`api/core` - API文档
- :doc:`faq` - 常见问题
- GitHub仓库中的示例代码