#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据处理测试

测试liberprocess库的数据处理功能，包括：
1. 数据序列化和反序列化
2. 数据验证和校验
3. 复杂数据结构处理
4. 数据压缩和优化
5. 数据安全和加密
6. 数据传输性能测试
"""

import os
import sys
import time
import json
import pickle
import gzip
import hashlib
import random
import string
from datetime import datetime, date
from decimal import Decimal
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import (
    DataSerializer,
    DataValidator,
    QueueCommunication,
    Logger
)


# ============================================================================
# 测试数据类和结构
# ============================================================================

@dataclass
class Person:
    """人员信息数据类"""
    name: str
    age: int
    email: str
    salary: Optional[float] = None
    skills: List[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.skills is None:
            self.skills = []
        if self.metadata is None:
            self.metadata = {}


@dataclass
class Company:
    """公司信息数据类"""
    name: str
    founded: date
    employees: List[Person]
    revenue: Decimal
    locations: List[str]
    is_public: bool = False


class ComplexDataGenerator:
    """复杂数据生成器"""
    
    @staticmethod
    def generate_random_string(length=10):
        """生成随机字符串"""
        return ''.join(random.choices(string.ascii_letters + string.digits, k=length))
    
    @staticmethod
    def generate_person(person_id=None):
        """生成随机人员数据"""
        if person_id is None:
            person_id = random.randint(1, 10000)
        
        skills = random.sample([
            'Python', 'Java', 'JavaScript', 'C++', 'Go', 'Rust',
            'Machine Learning', 'Data Science', 'DevOps', 'Cloud Computing'
        ], k=random.randint(1, 5))
        
        return Person(
            name=f"Person_{person_id}",
            age=random.randint(22, 65),
            email=f"person_{person_id}@example.com",
            salary=round(random.uniform(30000, 200000), 2),
            skills=skills,
            metadata={
                'id': person_id,
                'created_at': datetime.now().isoformat(),
                'department': random.choice(['Engineering', 'Sales', 'Marketing', 'HR']),
                'level': random.choice(['Junior', 'Mid', 'Senior', 'Lead']),
                'remote': random.choice([True, False])
            }
        )
    
    @staticmethod
    def generate_company(company_id=None):
        """生成随机公司数据"""
        if company_id is None:
            company_id = random.randint(1, 1000)
        
        employee_count = random.randint(10, 500)
        employees = [ComplexDataGenerator.generate_person(i) for i in range(employee_count)]
        
        locations = random.sample([
            'New York', 'San Francisco', 'London', 'Tokyo', 'Berlin',
            'Sydney', 'Toronto', 'Singapore', 'Mumbai', 'São Paulo'
        ], k=random.randint(1, 4))
        
        return Company(
            name=f"Company_{company_id}",
            founded=date(random.randint(1990, 2020), random.randint(1, 12), random.randint(1, 28)),
            employees=employees,
            revenue=Decimal(str(random.uniform(1000000, 1000000000))),
            locations=locations,
            is_public=random.choice([True, False])
        )
    
    @staticmethod
    def generate_nested_data(depth=3, width=5):
        """生成嵌套数据结构"""
        if depth <= 0:
            return ComplexDataGenerator.generate_random_string()
        
        data_type = random.choice(['dict', 'list', 'mixed'])
        
        if data_type == 'dict':
            return {
                f"key_{i}": ComplexDataGenerator.generate_nested_data(depth-1, width)
                for i in range(random.randint(1, width))
            }
        elif data_type == 'list':
            return [
                ComplexDataGenerator.generate_nested_data(depth-1, width)
                for _ in range(random.randint(1, width))
            ]
        else:  # mixed
            return {
                'string_data': ComplexDataGenerator.generate_random_string(),
                'number_data': random.uniform(0, 1000),
                'boolean_data': random.choice([True, False]),
                'list_data': [random.randint(0, 100) for _ in range(random.randint(1, 10))],
                'nested_data': ComplexDataGenerator.generate_nested_data(depth-1, width//2)
            }


# ============================================================================
# 数据验证规则
# ============================================================================

class DataValidationRules:
    """数据验证规则定义"""
    
    PERSON_SCHEMA = {
        'name': {'type': 'string', 'required': True, 'min_length': 1, 'max_length': 100},
        'age': {'type': 'integer', 'required': True, 'min_value': 0, 'max_value': 150},
        'email': {'type': 'string', 'required': True, 'pattern': r'^[\w\.-]+@[\w\.-]+\.\w+$'},
        'salary': {'type': 'number', 'required': False, 'min_value': 0},
        'skills': {'type': 'list', 'required': False, 'item_type': 'string'},
        'metadata': {'type': 'dict', 'required': False}
    }
    
    COMPANY_SCHEMA = {
        'name': {'type': 'string', 'required': True, 'min_length': 1},
        'founded': {'type': 'date', 'required': True},
        'employees': {'type': 'list', 'required': True, 'min_length': 1},
        'revenue': {'type': 'number', 'required': True, 'min_value': 0},
        'locations': {'type': 'list', 'required': True, 'item_type': 'string'},
        'is_public': {'type': 'boolean', 'required': False}
    }
    
    MESSAGE_SCHEMA = {
        'id': {'type': 'string', 'required': True},
        'type': {'type': 'string', 'required': True, 'allowed_values': ['data', 'command', 'response', 'error']},
        'timestamp': {'type': 'string', 'required': True},
        'payload': {'type': 'any', 'required': False},
        'metadata': {'type': 'dict', 'required': False}
    }


# ============================================================================
# 测试函数
# ============================================================================

def test_basic_serialization():
    """
    测试基本序列化功能
    """
    print("=" * 60)
    print("基本序列化功能测试开始")
    print("=" * 60)
    
    logger = Logger(name="serialization_test")
    serializer = DataSerializer(logger=logger)
    
    try:
        print("\n1. 测试基本数据类型序列化")
        print("-" * 40)
        
        # 测试各种基本数据类型
        test_data = {
            'string': 'Hello, World!',
            'integer': 42,
            'float': 3.14159,
            'boolean': True,
            'none': None,
            'list': [1, 2, 3, 'a', 'b', 'c'],
            'dict': {'key1': 'value1', 'key2': 42},
            'tuple': (1, 2, 3),
            'set': {1, 2, 3, 4, 5}
        }
        
        for data_type, data_value in test_data.items():
            print(f"\n测试 {data_type}: {data_value}")
            
            # 序列化
            start_time = time.time()
            serialized = serializer.serialize(data_value)
            serialize_time = time.time() - start_time
            
            # 反序列化
            start_time = time.time()
            deserialized = serializer.deserialize(serialized)
            deserialize_time = time.time() - start_time
            
            # 验证结果
            if data_type == 'set':
                # 集合需要特殊处理
                success = set(deserialized) == data_value
            elif data_type == 'tuple':
                # 元组可能被反序列化为列表
                success = list(deserialized) == list(data_value)
            else:
                success = deserialized == data_value
            
            status = "✓" if success else "❌"
            print(f"  {status} 序列化: {serialize_time*1000:.2f}ms, 反序列化: {deserialize_time*1000:.2f}ms")
            print(f"  原始大小: {len(str(data_value))} 字符, 序列化大小: {len(serialized)} 字节")
            
            if not success:
                print(f"  ❌ 验证失败: {deserialized} != {data_value}")
        
        print("\n2. 测试复杂数据结构序列化")
        print("-" * 40)
        
        # 生成复杂数据
        complex_data = {
            'timestamp': datetime.now(),
            'date': date.today(),
            'decimal': Decimal('123.456'),
            'nested': {
                'level1': {
                    'level2': {
                        'level3': ['deep', 'nested', 'data']
                    }
                }
            },
            'mixed_list': [1, 'string', {'key': 'value'}, [1, 2, 3]]
        }
        
        print(f"复杂数据结构: {type(complex_data)}")
        
        # 序列化复杂数据
        start_time = time.time()
        serialized_complex = serializer.serialize(complex_data)
        serialize_time = time.time() - start_time
        
        # 反序列化复杂数据
        start_time = time.time()
        deserialized_complex = serializer.deserialize(serialized_complex)
        deserialize_time = time.time() - start_time
        
        print(f"✓ 复杂数据序列化: {serialize_time*1000:.2f}ms")
        print(f"✓ 复杂数据反序列化: {deserialize_time*1000:.2f}ms")
        print(f"原始大小: {len(str(complex_data))} 字符")
        print(f"序列化大小: {len(serialized_complex)} 字节")
        
        print("\n=" * 60)
        print("基本序列化功能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 序列化测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_data_validation():
    """
    测试数据验证功能
    """
    print("\n=" * 60)
    print("数据验证功能测试开始")
    print("=" * 60)
    
    logger = Logger(name="validation_test")
    validator = DataValidator(logger=logger)
    
    try:
        print("\n1. 测试人员数据验证")
        print("-" * 40)
        
        # 有效的人员数据
        valid_person = {
            'name': 'John Doe',
            'age': 30,
            'email': 'john.doe@example.com',
            'salary': 75000.0,
            'skills': ['Python', 'JavaScript'],
            'metadata': {'department': 'Engineering'}
        }
        
        print("验证有效人员数据:")
        is_valid, errors = validator.validate_dict(valid_person, DataValidationRules.PERSON_SCHEMA)
        print(f"  结果: {'✓ 有效' if is_valid else '❌ 无效'}")
        if errors:
            print(f"  错误: {errors}")
        
        # 无效的人员数据测试
        invalid_persons = [
            {
                'name': '',  # 空名称
                'age': 30,
                'email': 'john.doe@example.com'
            },
            {
                'name': 'Jane Doe',
                'age': -5,  # 负年龄
                'email': 'invalid-email'  # 无效邮箱
            },
            {
                'name': 'Bob Smith',
                'age': 200,  # 超出范围年龄
                'email': 'bob@example.com',
                'salary': -1000  # 负薪资
            }
        ]
        
        for i, invalid_person in enumerate(invalid_persons, 1):
            print(f"\n验证无效人员数据 {i}:")
            is_valid, errors = validator.validate_dict(invalid_person, DataValidationRules.PERSON_SCHEMA)
            print(f"  结果: {'✓ 有效' if is_valid else '❌ 无效'}")
            if errors:
                print(f"  错误: {errors}")
        
        print("\n2. 测试消息数据验证")
        print("-" * 40)
        
        # 有效消息
        valid_messages = [
            {
                'id': 'msg_001',
                'type': 'data',
                'timestamp': datetime.now().isoformat(),
                'payload': {'key': 'value'},
                'metadata': {'source': 'test'}
            },
            {
                'id': 'msg_002',
                'type': 'command',
                'timestamp': datetime.now().isoformat()
            }
        ]
        
        for i, message in enumerate(valid_messages, 1):
            print(f"\n验证有效消息 {i}:")
            is_valid, errors = validator.validate_dict(message, DataValidationRules.MESSAGE_SCHEMA)
            print(f"  结果: {'✓ 有效' if is_valid else '❌ 无效'}")
            if errors:
                print(f"  错误: {errors}")
        
        # 无效消息
        invalid_messages = [
            {
                'type': 'invalid_type',  # 不允许的类型
                'timestamp': datetime.now().isoformat()
            },
            {
                'id': 'msg_003'
                # 缺少必需字段
            }
        ]
        
        for i, message in enumerate(invalid_messages, 1):
            print(f"\n验证无效消息 {i}:")
            is_valid, errors = validator.validate_dict(message, DataValidationRules.MESSAGE_SCHEMA)
            print(f"  结果: {'✓ 有效' if is_valid else '❌ 无效'}")
            if errors:
                print(f"  错误: {errors}")
        
        print("\n3. 测试批量数据验证")
        print("-" * 40)
        
        # 生成批量测试数据
        batch_data = []
        for i in range(100):
            person = ComplexDataGenerator.generate_person(i)
            person_dict = {
                'name': person.name,
                'age': person.age,
                'email': person.email,
                'salary': person.salary,
                'skills': person.skills,
                'metadata': person.metadata
            }
            batch_data.append(person_dict)
        
        # 添加一些无效数据
        batch_data.extend([
            {'name': '', 'age': 25, 'email': 'test@example.com'},  # 空名称
            {'name': 'Test', 'age': -1, 'email': 'invalid'},  # 负年龄，无效邮箱
        ])
        
        print(f"批量验证 {len(batch_data)} 条数据...")
        
        start_time = time.time()
        valid_count = 0
        invalid_count = 0
        
        for data in batch_data:
            is_valid, errors = validator.validate_dict(data, DataValidationRules.PERSON_SCHEMA)
            if is_valid:
                valid_count += 1
            else:
                invalid_count += 1
        
        validation_time = time.time() - start_time
        
        print(f"批量验证结果:")
        print(f"  - 有效数据: {valid_count}")
        print(f"  - 无效数据: {invalid_count}")
        print(f"  - 验证耗时: {validation_time*1000:.2f}ms")
        print(f"  - 平均每条: {validation_time/len(batch_data)*1000:.2f}ms")
        
        print("\n=" * 60)
        print("数据验证功能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 数据验证测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_performance_serialization():
    """
    测试序列化性能
    """
    print("\n=" * 60)
    print("序列化性能测试开始")
    print("=" * 60)
    
    logger = Logger(name="performance_test")
    serializer = DataSerializer(logger=logger)
    
    try:
        print("\n1. 测试不同大小数据的序列化性能")
        print("-" * 40)
        
        # 生成不同大小的测试数据
        test_sizes = [100, 1000, 10000, 50000]
        
        for size in test_sizes:
            print(f"\n测试数据大小: {size} 个元素")
            
            # 生成测试数据
            test_data = {
                'numbers': list(range(size)),
                'strings': [f"string_{i}" for i in range(size//10)],
                'mixed': [{'id': i, 'value': f"item_{i}"} for i in range(size//20)]
            }
            
            # 序列化性能测试
            start_time = time.time()
            serialized = serializer.serialize(test_data)
            serialize_time = time.time() - start_time
            
            # 反序列化性能测试
            start_time = time.time()
            deserialized = serializer.deserialize(serialized)
            deserialize_time = time.time() - start_time
            
            # 计算大小和压缩比
            original_size = len(str(test_data))
            serialized_size = len(serialized)
            compression_ratio = original_size / serialized_size if serialized_size > 0 else 0
            
            print(f"  序列化时间: {serialize_time*1000:.2f}ms")
            print(f"  反序列化时间: {deserialize_time*1000:.2f}ms")
            print(f"  原始大小: {original_size:,} 字符")
            print(f"  序列化大小: {serialized_size:,} 字节")
            print(f"  压缩比: {compression_ratio:.2f}")
            print(f"  序列化速度: {original_size/serialize_time/1024/1024:.2f} MB/s")
        
        print("\n2. 测试复杂数据结构性能")
        print("-" * 40)
        
        # 生成复杂嵌套数据
        complex_data = ComplexDataGenerator.generate_nested_data(depth=5, width=3)
        
        print("测试复杂嵌套数据结构...")
        
        # 多次测试取平均值
        iterations = 10
        total_serialize_time = 0
        total_deserialize_time = 0
        
        for i in range(iterations):
            # 序列化
            start_time = time.time()
            serialized = serializer.serialize(complex_data)
            total_serialize_time += time.time() - start_time
            
            # 反序列化
            start_time = time.time()
            deserialized = serializer.deserialize(serialized)
            total_deserialize_time += time.time() - start_time
        
        avg_serialize_time = total_serialize_time / iterations
        avg_deserialize_time = total_deserialize_time / iterations
        
        print(f"  平均序列化时间: {avg_serialize_time*1000:.2f}ms")
        print(f"  平均反序列化时间: {avg_deserialize_time*1000:.2f}ms")
        print(f"  序列化大小: {len(serialized):,} 字节")
        
        print("\n3. 测试数据类序列化")
        print("-" * 40)
        
        # 生成数据类实例
        companies = [ComplexDataGenerator.generate_company(i) for i in range(10)]
        
        print(f"测试 {len(companies)} 个公司数据类...")
        
        # 转换为字典进行序列化
        companies_dict = []
        for company in companies:
            company_dict = {
                'name': company.name,
                'founded': company.founded.isoformat(),
                'employees': [
                    {
                        'name': emp.name,
                        'age': emp.age,
                        'email': emp.email,
                        'salary': emp.salary,
                        'skills': emp.skills,
                        'metadata': emp.metadata
                    } for emp in company.employees
                ],
                'revenue': str(company.revenue),
                'locations': company.locations,
                'is_public': company.is_public
            }
            companies_dict.append(company_dict)
        
        # 序列化数据类
        start_time = time.time()
        serialized_companies = serializer.serialize(companies_dict)
        serialize_time = time.time() - start_time
        
        # 反序列化数据类
        start_time = time.time()
        deserialized_companies = serializer.deserialize(serialized_companies)
        deserialize_time = time.time() - start_time
        
        print(f"  数据类序列化时间: {serialize_time*1000:.2f}ms")
        print(f"  数据类反序列化时间: {deserialize_time*1000:.2f}ms")
        print(f"  序列化大小: {len(serialized_companies):,} 字节")
        print(f"  平均每个公司: {len(serialized_companies)/len(companies):,.0f} 字节")
        
        print("\n=" * 60)
        print("序列化性能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 性能测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_data_integrity():
    """
    测试数据完整性和安全性
    """
    print("\n=" * 60)
    print("数据完整性测试开始")
    print("=" * 60)
    
    logger = Logger(name="integrity_test")
    serializer = DataSerializer(logger=logger)
    
    try:
        print("\n1. 测试数据完整性校验")
        print("-" * 40)
        
        # 生成测试数据
        test_data = {
            'id': 'test_001',
            'data': list(range(1000)),
            'metadata': {
                'created': datetime.now().isoformat(),
                'checksum': None  # 将在后面计算
            }
        }
        
        # 计算数据校验和
        data_str = json.dumps(test_data['data'], sort_keys=True)
        checksum = hashlib.md5(data_str.encode()).hexdigest()
        test_data['metadata']['checksum'] = checksum
        
        print(f"原始数据校验和: {checksum}")
        
        # 序列化和反序列化
        serialized = serializer.serialize(test_data)
        deserialized = serializer.deserialize(serialized)
        
        # 验证数据完整性
        deserialized_data_str = json.dumps(deserialized['data'], sort_keys=True)
        deserialized_checksum = hashlib.md5(deserialized_data_str.encode()).hexdigest()
        
        print(f"反序列化后校验和: {deserialized_checksum}")
        
        integrity_check = checksum == deserialized_checksum
        print(f"数据完整性: {'✓ 通过' if integrity_check else '❌ 失败'}")
        
        print("\n2. 测试数据损坏检测")
        print("-" * 40)
        
        # 故意损坏序列化数据
        corrupted_data = bytearray(serialized)
        if len(corrupted_data) > 10:
            # 修改中间的一些字节
            corrupted_data[len(corrupted_data)//2] = (corrupted_data[len(corrupted_data)//2] + 1) % 256
            corrupted_data[len(corrupted_data)//3] = (corrupted_data[len(corrupted_data)//3] + 1) % 256
        
        print("尝试反序列化损坏的数据...")
        
        try:
            corrupted_deserialized = serializer.deserialize(bytes(corrupted_data))
            print("❌ 损坏数据反序列化成功（不应该发生）")
        except Exception as e:
            print(f"✓ 正确检测到数据损坏: {type(e).__name__}")
        
        print("\n3. 测试大数据处理")
        print("-" * 40)
        
        # 生成大量数据
        large_data = {
            'matrix': [[random.random() for _ in range(100)] for _ in range(100)],
            'text_data': [ComplexDataGenerator.generate_random_string(100) for _ in range(1000)],
            'metadata': {
                'size': '100x100 matrix + 1000 strings',
                'generated': datetime.now().isoformat()
            }
        }
        
        print("处理大数据集...")
        
        # 序列化大数据
        start_time = time.time()
        large_serialized = serializer.serialize(large_data)
        large_serialize_time = time.time() - start_time
        
        # 反序列化大数据
        start_time = time.time()
        large_deserialized = serializer.deserialize(large_serialized)
        large_deserialize_time = time.time() - start_time
        
        # 验证大数据完整性
        matrix_match = large_data['matrix'] == large_deserialized['matrix']
        text_match = large_data['text_data'] == large_deserialized['text_data']
        
        print(f"  大数据序列化时间: {large_serialize_time:.3f}s")
        print(f"  大数据反序列化时间: {large_deserialize_time:.3f}s")
        print(f"  序列化大小: {len(large_serialized)/1024/1024:.2f} MB")
        print(f"  矩阵数据完整性: {'✓' if matrix_match else '❌'}")
        print(f"  文本数据完整性: {'✓' if text_match else '❌'}")
        
        print("\n=" * 60)
        print("数据完整性测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 完整性测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_communication_data_processing():
    """
    测试通信中的数据处理
    """
    print("\n=" * 60)
    print("通信数据处理测试开始")
    print("=" * 60)
    
    logger = Logger(name="comm_data_test")
    
    try:
        print("\n1. 测试队列通信中的数据处理")
        print("-" * 40)
        
        # 创建队列通信
        queue_comm = QueueCommunication(logger=logger)
        queue_comm.start()
        
        # 创建序列化器和验证器
        serializer = DataSerializer(logger=logger)
        validator = DataValidator(logger=logger)
        
        # 生成测试消息
        test_messages = []
        for i in range(10):
            person = ComplexDataGenerator.generate_person(i)
            message = {
                'id': f'msg_{i:03d}',
                'type': 'data',
                'timestamp': datetime.now().isoformat(),
                'payload': {
                    'person': {
                        'name': person.name,
                        'age': person.age,
                        'email': person.email,
                        'salary': person.salary,
                        'skills': person.skills,
                        'metadata': person.metadata
                    }
                },
                'metadata': {
                    'source': 'test_generator',
                    'sequence': i
                }
            }
            test_messages.append(message)
        
        print(f"生成 {len(test_messages)} 条测试消息")
        
        # 发送消息（带验证和序列化）
        sent_count = 0
        validation_errors = 0
        
        for message in test_messages:
            # 验证消息格式
            is_valid, errors = validator.validate_dict(message, DataValidationRules.MESSAGE_SCHEMA)
            
            if is_valid:
                # 序列化并发送
                try:
                    queue_comm.send_message(message)
                    sent_count += 1
                except Exception as e:
                    print(f"发送消息失败: {e}")
            else:
                validation_errors += 1
                print(f"消息验证失败: {errors}")
        
        print(f"发送结果: {sent_count} 成功, {validation_errors} 验证失败")
        
        # 接收和处理消息
        received_count = 0
        processing_errors = 0
        
        print("\n接收和处理消息...")
        
        while received_count < sent_count:
            message = queue_comm.receive_message(timeout=2)
            
            if message:
                try:
                    # 验证接收到的消息
                    is_valid, errors = validator.validate_dict(message, DataValidationRules.MESSAGE_SCHEMA)
                    
                    if is_valid:
                        # 处理消息中的人员数据
                        if 'payload' in message and 'person' in message['payload']:
                            person_data = message['payload']['person']
                            person_valid, person_errors = validator.validate_dict(
                                person_data, DataValidationRules.PERSON_SCHEMA
                            )
                            
                            if person_valid:
                                received_count += 1
                                print(f"✓ 处理消息 {message['id']}: {person_data['name']}")
                            else:
                                processing_errors += 1
                                print(f"❌ 人员数据验证失败: {person_errors}")
                        else:
                            received_count += 1
                            print(f"✓ 处理消息 {message['id']}")
                    else:
                        processing_errors += 1
                        print(f"❌ 消息验证失败: {errors}")
                        
                except Exception as e:
                    processing_errors += 1
                    print(f"❌ 消息处理错误: {e}")
            else:
                print("接收超时，停止接收")
                break
        
        print(f"\n接收结果: {received_count} 成功, {processing_errors} 处理失败")
        
        queue_comm.stop()
        
        print("\n2. 测试数据压缩传输")
        print("-" * 40)
        
        # 生成大数据进行压缩测试
        large_data = {
            'data_matrix': [[random.random() for _ in range(50)] for _ in range(50)],
            'text_content': ' '.join([ComplexDataGenerator.generate_random_string(20) for _ in range(100)])
        }
        
        # 原始序列化
        original_serialized = serializer.serialize(large_data)
        original_size = len(original_serialized)
        
        # 压缩序列化
        compressed_data = gzip.compress(original_serialized)
        compressed_size = len(compressed_data)
        
        # 解压缩和反序列化
        decompressed_data = gzip.decompress(compressed_data)
        final_data = serializer.deserialize(decompressed_data)
        
        # 验证数据完整性
        data_integrity = (large_data['data_matrix'] == final_data['data_matrix'] and 
                         large_data['text_content'] == final_data['text_content'])
        
        compression_ratio = original_size / compressed_size
        
        print(f"数据压缩测试结果:")
        print(f"  - 原始大小: {original_size:,} 字节")
        print(f"  - 压缩大小: {compressed_size:,} 字节")
        print(f"  - 压缩比: {compression_ratio:.2f}")
        print(f"  - 节省空间: {(1-compressed_size/original_size)*100:.1f}%")
        print(f"  - 数据完整性: {'✓ 通过' if data_integrity else '❌ 失败'}")
        
        print("\n=" * 60)
        print("通信数据处理测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 通信数据处理测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # 运行所有数据处理测试
    test_basic_serialization()
    test_data_validation()
    test_performance_serialization()
    test_data_integrity()
    test_communication_data_processing()
    
    print("\n" + "=" * 60)
    print("所有数据处理测试完成!")
    print("=" * 60)