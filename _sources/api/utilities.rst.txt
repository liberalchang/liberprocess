工具模块 API
=============

本节介绍 liberprocess 的工具模块，包括日志记录、数据序列化和数据验证。

日志记录器 (Logger)
-------------------

.. automodule:: liberprocess.utils.logger
   :members:
   :undoc-members:
   :show-inheritance:

日志记录器提供了统一的日志管理功能，支持多种日志级别和输出格式。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp

   def main():
       # 创建日志记录器
       logger = lp.Logger(name="my_app", level="INFO")
       
       # 记录不同级别的日志
       logger.debug("This is a debug message")
       logger.info("Application started")
       logger.warning("This is a warning")
       logger.error("An error occurred")
       logger.critical("Critical system failure")
       
       # 使用格式化字符串
       user_id = 12345
       logger.info(f"User {user_id} logged in")
       
       # 记录异常
       try:
           result = 10 / 0
       except ZeroDivisionError as e:
           logger.exception("Division by zero error")

   if __name__ == '__main__':
       main()

主要方法
~~~~~~~~

.. automethod:: liberprocess.utils.logger.Logger.debug
.. automethod:: liberprocess.utils.logger.Logger.info
.. automethod:: liberprocess.utils.logger.Logger.warning
.. automethod:: liberprocess.utils.logger.Logger.error
.. automethod:: liberprocess.utils.logger.Logger.critical
.. automethod:: liberprocess.utils.logger.Logger.exception
.. automethod:: liberprocess.utils.logger.Logger.set_level
.. automethod:: liberprocess.utils.logger.Logger.add_file_handler
.. automethod:: liberprocess.utils.logger.Logger.add_timed_file_handler
.. automethod:: liberprocess.utils.logger.Logger.remove_handlers

高级配置
~~~~~~~~

**文件日志配置**

.. code-block:: python

   import liberprocess as lp
   import logging
   from logging.handlers import RotatingFileHandler

   def setup_file_logging():
       # 创建日志记录器
       logger = lp.Logger(name="file_logger", level="DEBUG")
       
       # 添加文件处理器
       logger.add_file_handler(
           log_file="app.log",
           max_file_size=10*1024*1024,  # 10MB
           backup_count=5,
           format_string='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
       )
       
       # 测试日志
       logger.info("File logging configured")
       logger.debug("Debug information")
       
       return logger

**多进程日志**

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import logging
   from logging.handlers import QueueHandler, QueueListener
   import queue
   import threading

   class MultiProcessLogger:
       def __init__(self, name="multiprocess_logger"):
           self.log_queue = mp.Queue()
           self.logger = lp.Logger(name=name)
           self.listener = None
           self.listener_thread = None
       
       def start_listener(self):
           """启动日志监听器"""
           # 创建控制台处理器
           console_handler = logging.StreamHandler()
           formatter = logging.Formatter(
               '%(asctime)s - %(processName)s - %(levelname)s - %(message)s'
           )
           console_handler.setFormatter(formatter)
           
           # 创建监听器
           self.listener = QueueListener(
               self.log_queue,
               console_handler,
               respect_handler_level=True
           )
           
           # 在单独线程中启动监听器
           self.listener_thread = threading.Thread(
               target=self.listener.start
           )
           self.listener_thread.start()
       
       def stop_listener(self):
           """停止日志监听器"""
           if self.listener:
               self.listener.stop()
           if self.listener_thread:
               self.listener_thread.join()
       
       def get_logger_for_process(self, process_name):
           """为进程获取日志记录器"""
           logger = logging.getLogger(process_name)
           logger.setLevel(logging.DEBUG)
           
           # 添加队列处理器
           queue_handler = QueueHandler(self.log_queue)
           logger.addHandler(queue_handler)
           
           return logger

   def worker_process(log_queue, worker_id):
       """工作进程"""
       # 设置进程日志
       logger = logging.getLogger(f"worker_{worker_id}")
       logger.setLevel(logging.DEBUG)
       queue_handler = QueueHandler(log_queue)
       logger.addHandler(queue_handler)
       
       # 记录日志
       logger.info(f"Worker {worker_id} started")
       
       # 模拟工作
       import time
       for i in range(5):
           logger.debug(f"Worker {worker_id} processing item {i}")
           time.sleep(0.5)
       
       logger.info(f"Worker {worker_id} completed")

   def multiprocess_logging_example():
       # 创建多进程日志记录器
       mp_logger = MultiProcessLogger()
       mp_logger.start_listener()
       
       try:
           # 创建多个工作进程
           processes = []
           for i in range(3):
               p = mp.Process(
                   target=worker_process,
                   args=(mp_logger.log_queue, i)
               )
               processes.append(p)
               p.start()
           
           # 等待所有进程完成
           for p in processes:
               p.join()
       
       finally:
           mp_logger.stop_listener()

**结构化日志**

.. code-block:: python

   import liberprocess as lp
   import json
   import logging

   class StructuredLogger:
       def __init__(self, name="structured_logger"):
           self.logger = lp.Logger(name=name)
           
           # 创建结构化格式器
           class JsonFormatter(logging.Formatter):
               def format(self, record):
                   log_entry = {
                       'timestamp': self.formatTime(record),
                       'level': record.levelname,
                       'logger': record.name,
                       'message': record.getMessage(),
                       'module': record.module,
                       'function': record.funcName,
                       'line': record.lineno
                   }
                   
                   # 添加额外字段
                   if hasattr(record, 'extra_data'):
                       log_entry.update(record.extra_data)
                   
                   return json.dumps(log_entry)
           
           # 设置JSON格式器
           handler = logging.StreamHandler()
           handler.setFormatter(JsonFormatter())
           self.logger.get_logger().addHandler(handler)
       
       def log_with_context(self, level, message, **context):
           """记录带上下文的日志"""
           extra = {'extra_data': context}
           getattr(self.logger.logger, level.lower())(message, extra=extra)

   def structured_logging_example():
       struct_logger = StructuredLogger()
       
       # 记录结构化日志
       struct_logger.log_with_context(
           'INFO',
           'User action performed',
           user_id=12345,
           action='login',
           ip_address='192.168.1.100',
           duration_ms=250
       )
       
       struct_logger.log_with_context(
           'ERROR',
           'Database connection failed',
           database='users',
           error_code='CONN_TIMEOUT',
           retry_count=3
       )

数据序列化器 (DataSerializer)
-----------------------------

.. automodule:: liberprocess.utils.serializer
   :members:
   :undoc-members:
   :show-inheritance:

数据序列化器提供了多种数据序列化和反序列化格式，支持JSON、Pickle等。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp
   from datetime import datetime

   def main():
       # 创建序列化器
       serializer = lp.DataSerializer()
       
       # 准备测试数据
       test_data = {
           'name': 'John Doe',
           'age': 30,
           'scores': [85, 92, 78, 96],
           'metadata': {
               'created_at': datetime.now().isoformat(),
               'version': '1.0'
           }
       }
       
       # JSON序列化
       json_data = serializer.serialize(test_data, format='json')
       print(f"JSON serialized: {json_data}")
       
       # JSON反序列化
       restored_data = serializer.deserialize(json_data, format='json')
       print(f"JSON deserialized: {restored_data}")
       
       # Pickle序列化（支持更多Python对象类型）
       pickle_data = serializer.serialize(test_data, format='pickle')
       print(f"Pickle serialized length: {len(pickle_data)} bytes")
       
       # Pickle反序列化
       restored_pickle = serializer.deserialize(pickle_data, format='pickle')
       print(f"Pickle deserialized: {restored_pickle}")

   if __name__ == '__main__':
       main()

主要方法
~~~~~~~~

.. automethod:: liberprocess.utils.serializer.DataSerializer.serialize
.. automethod:: liberprocess.utils.serializer.DataSerializer.deserialize
.. automethod:: liberprocess.utils.serializer.DataSerializer.serialize_to_file
.. automethod:: liberprocess.utils.serializer.DataSerializer.deserialize_from_file

高级用法
~~~~~~~~

**自定义序列化器**

.. code-block:: python

   import liberprocess as lp
   import json
   import pickle
   import base64
   import zlib

   class AdvancedSerializer(lp.DataSerializer):
       def __init__(self):
           super().__init__()
           # 添加自定义格式支持
           self.custom_formats = {
               'compressed_json': self._serialize_compressed_json,
               'base64_pickle': self._serialize_base64_pickle
           }
       
       def _serialize_compressed_json(self, data):
           """压缩JSON序列化"""
           json_str = json.dumps(data, ensure_ascii=False)
           compressed = zlib.compress(json_str.encode('utf-8'))
           return base64.b64encode(compressed).decode('ascii')
       
       def _deserialize_compressed_json(self, data):
           """压缩JSON反序列化"""
           compressed = base64.b64decode(data.encode('ascii'))
           json_str = zlib.decompress(compressed).decode('utf-8')
           return json.loads(json_str)
       
       def _serialize_base64_pickle(self, data):
           """Base64编码的Pickle序列化"""
           pickled = pickle.dumps(data)
           return base64.b64encode(pickled).decode('ascii')
       
       def _deserialize_base64_pickle(self, data):
           """Base64编码的Pickle反序列化"""
           pickled = base64.b64decode(data.encode('ascii'))
           return pickle.loads(pickled)
       
       def serialize(self, data, format='json'):
           """扩展的序列化方法"""
           if format in self.custom_formats:
               return self.custom_formats[format](data)
           else:
               return super().serialize(data, format)
       
       def deserialize(self, data, format='json'):
           """扩展的反序列化方法"""
           if format == 'compressed_json':
               return self._deserialize_compressed_json(data)
           elif format == 'base64_pickle':
               return self._deserialize_base64_pickle(data)
           else:
               return super().deserialize(data, format)

   def advanced_serialization_example():
       serializer = AdvancedSerializer()
       
       # 测试数据
       large_data = {
           'users': [{'id': i, 'name': f'User{i}'} for i in range(1000)],
           'metadata': 'This is a large dataset for compression testing'
       }
       
       # 比较不同序列化方法的效率
       import time
       
       # 标准JSON
       start = time.time()
       json_result = serializer.serialize(large_data, 'json')
       json_time = time.time() - start
       
       # 压缩JSON
       start = time.time()
       compressed_result = serializer.serialize(large_data, 'compressed_json')
       compressed_time = time.time() - start
       
       print(f"JSON size: {len(json_result)} bytes, time: {json_time:.4f}s")
       print(f"Compressed size: {len(compressed_result)} bytes, time: {compressed_time:.4f}s")
       print(f"Compression ratio: {len(compressed_result)/len(json_result):.2f}")
       
       # 验证反序列化
       restored = serializer.deserialize(compressed_result, 'compressed_json')
       print(f"Data integrity: {restored == large_data}")

**进程间数据传输**

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time

   def data_producer(queue, serializer_class):
       """数据生产者进程"""
       serializer = serializer_class()
       
       for i in range(10):
           # 创建复杂数据
           data = {
               'id': i,
               'timestamp': time.time(),
               'payload': {
                   'values': list(range(i*10, (i+1)*10)),
                   'metadata': f'Batch {i}'
               }
           }
           
           # 序列化并发送
           serialized = serializer.serialize(data, format='pickle')
           queue.put(serialized)
           print(f"Producer sent batch {i}")
           time.sleep(0.5)
       
       # 发送结束信号
       queue.put(None)

   def data_consumer(queue, serializer_class):
       """数据消费者进程"""
       serializer = serializer_class()
       
       while True:
           serialized_data = queue.get()
           if serialized_data is None:
               break
           
           # 反序列化并处理
           data = serializer.deserialize(serialized_data, format='pickle')
           print(f"Consumer received batch {data['id']} with {len(data['payload']['values'])} values")
       
       print("Consumer finished")

   def serialization_ipc_example():
       # 创建队列
       queue = mp.Queue()
       
       # 创建进程
       producer = mp.Process(
           target=data_producer,
           args=(queue, lp.DataSerializer)
       )
       consumer = mp.Process(
           target=data_consumer,
           args=(queue, lp.DataSerializer)
       )
       
       # 启动进程
       producer.start()
       consumer.start()
       
       # 等待完成
       producer.join()
       consumer.join()
       
       print("Serialization IPC example completed")

数据验证器 (DataValidator)
-------------------------

.. automodule:: liberprocess.utils.validator
   :members:
   :undoc-members:
   :show-inheritance:

数据验证器提供了灵活的数据验证功能，支持类型检查、范围验证等。

基本用法
~~~~~~~~

.. code-block:: python

   import liberprocess as lp

   def main():
       # 创建验证器
       validator = lp.DataValidator()
       
       # 定义验证规则
       user_schema = {
           'name': {'type': str, 'required': True},
           'age': {'type': int, 'min': 0, 'max': 150},
           'email': {'type': str, 'pattern': r'^[\w\.-]+@[\w\.-]+\.\w+$'},
           'scores': {'type': list, 'item_type': int}
       }
       
       # 测试数据
       valid_data = {
           'name': 'Alice',
           'age': 25,
           'email': 'alice@example.com',
           'scores': [85, 92, 78]
       }
       
       invalid_data = {
           'name': '',  # 空名称
           'age': -5,   # 负年龄
           'email': 'invalid-email',  # 无效邮箱
           'scores': [85, 'invalid', 78]  # 包含非整数
       }
       
       # 验证有效数据
       is_valid = validator.validate(valid_data, user_schema)
       print(f"Valid data validation: {is_valid}")
       
       # 验证无效数据
       is_valid = validator.validate(invalid_data, user_schema)
       print(f"Invalid data validation: {is_valid}")

   if __name__ == '__main__':
       main()

主要方法
~~~~~~~~

.. automethod:: liberprocess.utils.validator.DataValidator.validate
.. automethod:: liberprocess.utils.validator.DataValidator.validate_dict
.. automethod:: liberprocess.utils.validator.DataValidator.validate_list
.. automethod:: liberprocess.utils.validator.DataValidator.add_rule
.. automethod:: liberprocess.utils.validator.DataValidator.remove_rule
.. automethod:: liberprocess.utils.validator.DataValidator.is_valid_type
.. automethod:: liberprocess.utils.validator.DataValidator.is_valid_range

高级用法
~~~~~~~~

**自定义验证规则**

.. code-block:: python

   import liberprocess as lp
   import re
   from datetime import datetime

   class AdvancedValidator(lp.DataValidator):
       def __init__(self):
           super().__init__()
           # 添加自定义验证规则
           self.add_rule('phone', self._validate_phone)
           self.add_rule('date_string', self._validate_date_string)
           self.add_rule('password_strength', self._validate_password_strength)
       
       def _validate_phone(self, value, rule_config):
           """验证电话号码"""
           if not isinstance(value, str):
               return False
           
           # 简单的电话号码格式验证
           pattern = r'^\+?[1-9]\d{1,14}$'
           return bool(re.match(pattern, value.replace('-', '').replace(' ', '')))
       
       def _validate_date_string(self, value, rule_config):
           """验证日期字符串"""
           if not isinstance(value, str):
               return False
           
           date_format = rule_config.get('format', '%Y-%m-%d')
           try:
               datetime.strptime(value, date_format)
               return True
           except ValueError:
               return False
       
       def _validate_password_strength(self, value, rule_config):
           """验证密码强度"""
           if not isinstance(value, str):
               return False
           
           min_length = rule_config.get('min_length', 8)
           require_uppercase = rule_config.get('require_uppercase', True)
           require_lowercase = rule_config.get('require_lowercase', True)
           require_digit = rule_config.get('require_digit', True)
           require_special = rule_config.get('require_special', True)
           
           if len(value) < min_length:
               return False
           
           if require_uppercase and not re.search(r'[A-Z]', value):
               return False
           
           if require_lowercase and not re.search(r'[a-z]', value):
               return False
           
           if require_digit and not re.search(r'\d', value):
               return False
           
           if require_special and not re.search(r'[!@#$%^&*(),.?":{}|<>]', value):
               return False
           
           return True

   def advanced_validation_example():
       validator = AdvancedValidator()
       
       # 定义复杂的验证模式
       user_registration_schema = {
           'username': {'type': str, 'min_length': 3, 'max_length': 20},
           'password': {
               'type': str,
               'password_strength': {
                   'min_length': 8,
                   'require_uppercase': True,
                   'require_lowercase': True,
                   'require_digit': True,
                   'require_special': True
               }
           },
           'email': {'type': str, 'pattern': r'^[\w\.-]+@[\w\.-]+\.\w+$'},
           'phone': {'phone': {}},
           'birth_date': {
               'date_string': {'format': '%Y-%m-%d'}
           },
           'preferences': {
               'type': dict,
               'schema': {
                   'newsletter': {'type': bool},
                   'theme': {'type': str, 'choices': ['light', 'dark']}
               }
           }
       }
       
       # 测试数据
       test_data = {
           'username': 'john_doe',
           'password': 'SecurePass123!',
           'email': 'john@example.com',
           'phone': '+1-555-123-4567',
           'birth_date': '1990-05-15',
           'preferences': {
               'newsletter': True,
               'theme': 'dark'
           }
       }
       
       # 验证数据
       is_valid = validator.validate(test_data, user_registration_schema)
       print(f"User registration data is valid: {is_valid}")
       
       # 测试无效数据
       invalid_data = test_data.copy()
       invalid_data['password'] = 'weak'  # 弱密码
       invalid_data['phone'] = 'invalid'  # 无效电话
       
       is_valid = validator.validate(invalid_data, user_registration_schema)
       print(f"Invalid user registration data: {is_valid}")

**批量数据验证**

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   from concurrent.futures import ProcessPoolExecutor, as_completed

   def validate_batch(data_batch, schema, validator_class):
       """批量验证数据"""
       validator = validator_class()
       results = []
       
       for i, data in enumerate(data_batch):
           is_valid = validator.validate(data, schema)
           results.append({
               'index': i,
               'valid': is_valid,
               'data': data
           })
       
       return results

   def parallel_validation_example():
       # 创建大量测试数据
       schema = {
           'id': {'type': int, 'min': 1},
           'name': {'type': str, 'min_length': 1},
           'score': {'type': float, 'min': 0.0, 'max': 100.0}
       }
       
       # 生成测试数据（包含一些无效数据）
       test_data = []
       for i in range(1000):
           if i % 100 == 0:  # 每100个数据中有一个无效
               data = {'id': -1, 'name': '', 'score': 150.0}  # 无效数据
           else:
               data = {'id': i, 'name': f'Item{i}', 'score': float(i % 101)}
           test_data.append(data)
       
       # 分批处理
       batch_size = 100
       batches = [test_data[i:i+batch_size] for i in range(0, len(test_data), batch_size)]
       
       # 并行验证
       valid_count = 0
       invalid_count = 0
       
       with ProcessPoolExecutor(max_workers=4) as executor:
           # 提交批次任务
           futures = [
               executor.submit(validate_batch, batch, schema, lp.DataValidator)
               for batch in batches
           ]
           
           # 收集结果
           for future in as_completed(futures):
               batch_results = future.result()
               for result in batch_results:
                   if result['valid']:
                       valid_count += 1
                   else:
                       invalid_count += 1
                       print(f"Invalid data at index {result['index']}: {result['data']}")
       
       print(f"Validation completed: {valid_count} valid, {invalid_count} invalid")

**实时数据流验证**

.. code-block:: python

   import liberprocess as lp
   import multiprocessing as mp
   import time
   import json

   def data_stream_validator(input_queue, output_queue, error_queue, schema):
       """数据流验证器进程"""
       validator = lp.DataValidator()
       
       while True:
           try:
               # 获取数据
               data_item = input_queue.get(timeout=1.0)
               if data_item is None:  # 结束信号
                   break
               
               # 验证数据
               is_valid = validator.validate(data_item, schema)
               
               if is_valid:
                   output_queue.put(data_item)
               else:
                   error_queue.put({
                       'data': data_item,
                       'error': 'Validation failed',
                       'timestamp': time.time()
                   })
           
           except Exception as e:
               error_queue.put({
                   'error': f'Validation error: {e}',
                   'timestamp': time.time()
               })

   def stream_validation_example():
       # 创建队列
       input_queue = mp.Queue()
       output_queue = mp.Queue()
       error_queue = mp.Queue()
       
       # 定义验证模式
       schema = {
           'sensor_id': {'type': str, 'pattern': r'^SENSOR_\d+$'},
           'value': {'type': float, 'min': -100.0, 'max': 100.0},
           'timestamp': {'type': float, 'min': 0}
       }
       
       # 启动验证器进程
       validator_process = mp.Process(
           target=data_stream_validator,
           args=(input_queue, output_queue, error_queue, schema)
       )
       validator_process.start()
       
       # 模拟数据流
       import random
       for i in range(50):
           if random.random() < 0.1:  # 10%的数据是无效的
               data = {
                   'sensor_id': 'INVALID',
                   'value': 200.0,  # 超出范围
                   'timestamp': time.time()
               }
           else:
               data = {
                   'sensor_id': f'SENSOR_{i%10}',
                   'value': random.uniform(-50, 50),
                   'timestamp': time.time()
               }
           
           input_queue.put(data)
           time.sleep(0.1)
       
       # 发送结束信号
       input_queue.put(None)
       
       # 收集结果
       valid_data = []
       errors = []
       
       # 等待验证器完成
       validator_process.join()
       
       # 收集有效数据
       while not output_queue.empty():
           valid_data.append(output_queue.get())
       
       # 收集错误
       while not error_queue.empty():
           errors.append(error_queue.get())
       
       print(f"Stream validation completed:")
       print(f"Valid data items: {len(valid_data)}")
       print(f"Errors: {len(errors)}")
       
       if errors:
           print("\nFirst few errors:")
           for error in errors[:3]:
               print(f"  {error}")

工具模块最佳实践
----------------

1. **日志记录**
   - 使用适当的日志级别
   - 实现日志轮转
   - 在多进程环境中使用队列日志
   - 包含足够的上下文信息

2. **数据序列化**
   - 选择合适的序列化格式
   - 考虑数据大小和性能
   - 处理序列化异常
   - 验证反序列化的数据

3. **数据验证**
   - 定义清晰的验证规则
   - 提供有意义的错误信息
   - 考虑性能影响
   - 实现自定义验证逻辑

4. **错误处理**
   - 捕获和记录异常
   - 提供回退机制
   - 实现重试逻辑
   - 监控工具性能

跨平台兼容性
------------

工具模块在不同平台上的注意事项：

**文件路径**
  - 使用 os.path 或 pathlib 处理路径
  - 注意路径分隔符差异
  - 处理文件权限问题

**字符编码**
  - 明确指定文件编码
  - 处理Unicode字符
  - 考虑不同平台的默认编码

**进程间通信**
  - 测试不同平台的序列化兼容性
  - 处理平台特定的限制
  - 考虑性能差异