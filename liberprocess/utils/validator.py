# -*- coding: utf-8 -*-
"""
liberprocess.utils.validator - 数据校验器

提供数据验证和类型检查功能。
支持参数验证、数据格式检查、约束条件验证等。
"""

import re
import os
import inspect
from typing import Any, Dict, List, Optional, Union, Callable, Type, Tuple
from pathlib import Path
from datetime import datetime
from collections.abc import Iterable


class ValidationError(Exception):
    """数据验证异常"""
    pass


class DataValidator:
    """
    数据校验器
    
    提供各种数据验证功能，包括类型检查、范围验证、格式验证等。
    支持自定义验证规则和复合验证。
    """
    
    def __init__(self, strict_mode: bool = False):
        """
        初始化数据校验器
        
        Args:
            strict_mode: 是否启用严格模式（严格模式下会抛出异常）
        """
        self.strict_mode = strict_mode
        self._validation_rules: Dict[str, Callable] = {}
        self._errors: List[str] = []  # 存储验证错误信息
        self._setup_default_rules()
        
    def _setup_default_rules(self) -> None:
        """
        设置默认验证规则
        """
        self._validation_rules.update({
            'required': self._validate_required,
            'type': self._validate_type,
            'range': self._validate_range,
            'length': self._validate_length,
            'pattern': self._validate_pattern,
            'email': self._validate_email,
            'url': self._validate_url,
            'path': self._validate_path,
            'file_exists': self._validate_file_exists,
            'dir_exists': self._validate_dir_exists,
            'positive': self._validate_positive,
            'negative': self._validate_negative,
            'non_negative': self._validate_non_negative,
            'non_positive': self._validate_non_positive,
            'in_choices': self._validate_in_choices,
            'not_in_choices': self._validate_not_in_choices,
            'callable': self._validate_callable,
            'iterable': self._validate_iterable,
            'dict_keys': self._validate_dict_keys,
            'custom': self._validate_custom
        })
        
    def validate(self, value: Any, rules: Union[str, List[str], Dict[str, Any]], 
                field_name: str = 'value') -> bool:
        """
        验证数据
        
        Args:
            value: 要验证的值
            rules: 验证规则（字符串、列表或字典）
            field_name: 字段名称（用于错误消息）
            
        Returns:
            bool: 验证是否通过
            
        Raises:
            ValidationError: 验证失败时抛出（严格模式下）
        """
        self._errors.clear()  # 清除之前的错误
        try:
            if isinstance(rules, str):
                return self._validate_single_rule(value, rules, {}, field_name)
            elif isinstance(rules, list):
                return all(self._validate_single_rule(value, rule, {}, field_name) for rule in rules)
            elif isinstance(rules, dict):
                return all(self._validate_single_rule(value, rule, params, field_name) 
                          for rule, params in rules.items())
            else:
                error_msg = f"不支持的验证规则类型: {type(rules)}"
                self._errors.append(error_msg)
                raise ValidationError(error_msg)
        except ValidationError as e:
            if str(e) not in self._errors:
                self._errors.append(str(e))
            if self.strict_mode:
                raise
            return False
            
    def _validate_single_rule(self, value: Any, rule: str, params: Dict[str, Any], 
                             field_name: str) -> bool:
        """
        验证单个规则
        
        Args:
            value: 要验证的值
            rule: 验证规则名称
            params: 规则参数
            field_name: 字段名称
            
        Returns:
            bool: 验证是否通过
        """
        if rule not in self._validation_rules:
            raise ValidationError(f"未知的验证规则: {rule}")
            
        validator = self._validation_rules[rule]
        return validator(value, params, field_name)
        
    def _validate_required(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证必填项
        """
        if value is None or (isinstance(value, str) and value.strip() == ''):
            raise ValidationError(f"字段 '{field_name}' 是必填项")
        return True
        
    def _validate_type(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证类型
        """
        expected_type = params.get('type') if isinstance(params, dict) else params
        
        # 如果expected_type是字符串，转换为实际类型
        if isinstance(expected_type, str):
            type_mapping = {
                'str': str,
                'string': str,  # 兼容性支持
                'int': int,
                'integer': int,  # 兼容性支持
                'float': float,
                'bool': bool,
                'boolean': bool,  # 兼容性支持
                'list': list,
                'dict': dict,
                'tuple': tuple,
                'set': set,
                'callable': type(lambda: None)  # 支持callable类型
            }
            expected_type = type_mapping.get(expected_type)
            if expected_type is None:
                raise ValidationError(f"不支持的类型: {params.get('type') if isinstance(params, dict) else params}")
        
        # 特殊处理callable类型
        if expected_type == type(lambda: None):  # callable类型
            if not callable(value):
                raise ValidationError(f"字段 '{field_name}' 必须是可调用对象")
        else:
            if not isinstance(value, expected_type):
                raise ValidationError(f"字段 '{field_name}' 类型错误，期望 {expected_type.__name__}，实际 {type(value).__name__}")
        return True
        
    def _validate_range(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证数值范围
        """
        if not isinstance(value, (int, float)):
            raise ValidationError(f"字段 '{field_name}' 必须是数值类型")
            
        min_val = params.get('min')
        max_val = params.get('max')
        
        if min_val is not None and value < min_val:
            raise ValidationError(f"字段 '{field_name}' 值 {value} 小于最小值 {min_val}")
            
        if max_val is not None and value > max_val:
            raise ValidationError(f"字段 '{field_name}' 值 {value} 大于最大值 {max_val}")
            
        return True
        
    def _validate_length(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证长度
        """
        if not hasattr(value, '__len__'):
            raise ValidationError(f"字段 '{field_name}' 不支持长度检查")
            
        length = len(value)
        min_len = params.get('min')
        max_len = params.get('max')
        exact_len = params.get('exact')
        
        if exact_len is not None and length != exact_len:
            raise ValidationError(f"字段 '{field_name}' 长度必须为 {exact_len}，实际为 {length}")
            
        if min_len is not None and length < min_len:
            raise ValidationError(f"字段 '{field_name}' 长度 {length} 小于最小长度 {min_len}")
            
        if max_len is not None and length > max_len:
            raise ValidationError(f"字段 '{field_name}' 长度 {length} 大于最大长度 {max_len}")
            
        return True
        
    def _validate_pattern(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证正则表达式模式
        """
        if not isinstance(value, str):
            raise ValidationError(f"字段 '{field_name}' 必须是字符串类型")
            
        pattern = params.get('pattern') if isinstance(params, dict) else params
        if not re.match(pattern, value):
            raise ValidationError(f"字段 '{field_name}' 格式不匹配模式 {pattern}")
            
        return True
        
    def _validate_email(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证邮箱格式
        """
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return self._validate_pattern(value, email_pattern, field_name)
        
    def _validate_url(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证URL格式
        """
        url_pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        return self._validate_pattern(value, url_pattern, field_name)
        
    def _validate_path(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证路径格式
        """
        if not isinstance(value, (str, Path)):
            raise ValidationError(f"字段 '{field_name}' 必须是字符串或Path类型")
            
        try:
            Path(value)
            return True
        except (TypeError, ValueError) as e:
            raise ValidationError(f"字段 '{field_name}' 不是有效的路径: {e}")
            
    def _validate_file_exists(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证文件是否存在
        """
        self._validate_path(value, params, field_name)
        
        path = Path(value)
        if not path.exists():
            raise ValidationError(f"字段 '{field_name}' 指定的文件不存在: {value}")
            
        if not path.is_file():
            raise ValidationError(f"字段 '{field_name}' 指定的路径不是文件: {value}")
            
        return True
        
    def _validate_dir_exists(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证目录是否存在
        """
        self._validate_path(value, params, field_name)
        
        path = Path(value)
        if not path.exists():
            raise ValidationError(f"字段 '{field_name}' 指定的目录不存在: {value}")
            
        if not path.is_dir():
            raise ValidationError(f"字段 '{field_name}' 指定的路径不是目录: {value}")
            
        return True
        
    def _validate_positive(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证正数
        """
        if not isinstance(value, (int, float)):
            raise ValidationError(f"字段 '{field_name}' 必须是数值类型")
            
        if value <= 0:
            raise ValidationError(f"字段 '{field_name}' 必须是正数，实际值: {value}")
            
        return True
        
    def _validate_negative(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证负数
        """
        if not isinstance(value, (int, float)):
            raise ValidationError(f"字段 '{field_name}' 必须是数值类型")
            
        if value >= 0:
            raise ValidationError(f"字段 '{field_name}' 必须是负数，实际值: {value}")
            
        return True
        
    def _validate_non_negative(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证非负数
        """
        if not isinstance(value, (int, float)):
            raise ValidationError(f"字段 '{field_name}' 必须是数值类型")
            
        if value < 0:
            raise ValidationError(f"字段 '{field_name}' 不能是负数，实际值: {value}")
            
        return True
        
    def _validate_non_positive(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证非正数
        """
        if not isinstance(value, (int, float)):
            raise ValidationError(f"字段 '{field_name}' 必须是数值类型")
            
        if value > 0:
            raise ValidationError(f"字段 '{field_name}' 不能是正数，实际值: {value}")
            
        return True
        
    def _validate_in_choices(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证值在选择列表中
        """
        choices = params.get('choices') if isinstance(params, dict) else params
        if not isinstance(choices, (list, tuple, set)):
            raise ValidationError(f"choices参数必须是列表、元组或集合")
            
        if value not in choices:
            raise ValidationError(f"字段 '{field_name}' 值 {value} 不在允许的选择中: {choices}")
            
        return True
        
    def _validate_not_in_choices(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证值不在禁止列表中
        """
        choices = params.get('choices') if isinstance(params, dict) else params
        if not isinstance(choices, (list, tuple, set)):
            raise ValidationError(f"choices参数必须是列表、元组或集合")
            
        if value in choices:
            raise ValidationError(f"字段 '{field_name}' 值 {value} 在禁止的选择中: {choices}")
            
        return True
        
    def _validate_callable(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证可调用对象
        """
        if not callable(value):
            raise ValidationError(f"字段 '{field_name}' 必须是可调用对象")
        return True
        
    def _validate_iterable(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证可迭代对象
        """
        if not isinstance(value, Iterable):
            raise ValidationError(f"字段 '{field_name}' 必须是可迭代对象")
        return True
        
    def _validate_dict_keys(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        验证字典包含指定键
        """
        if not isinstance(value, dict):
            raise ValidationError(f"字段 '{field_name}' 必须是字典类型")
            
        required_keys = params.get('required_keys', [])
        optional_keys = params.get('optional_keys', [])
        
        # 检查必需键
        missing_keys = [key for key in required_keys if key not in value]
        if missing_keys:
            raise ValidationError(f"字段 '{field_name}' 缺少必需的键: {missing_keys}")
            
        # 检查额外键（如果指定了严格模式）
        if params.get('strict', False):
            allowed_keys = set(required_keys + optional_keys)
            extra_keys = [key for key in value.keys() if key not in allowed_keys]
            if extra_keys:
                raise ValidationError(f"字段 '{field_name}' 包含不允许的键: {extra_keys}")
                
        return True
        
    def _validate_custom(self, value: Any, params: Dict[str, Any], field_name: str) -> bool:
        """
        自定义验证函数
        """
        validator_func = params.get('func') if isinstance(params, dict) else params
        if not callable(validator_func):
            raise ValidationError(f"自定义验证器必须是可调用对象")
            
        try:
            result = validator_func(value)
            if not result:
                error_msg = params.get('message', f"字段 '{field_name}' 自定义验证失败")
                raise ValidationError(error_msg)
            return True
        except Exception as e:
            if isinstance(e, ValidationError):
                raise
            raise ValidationError(f"字段 '{field_name}' 自定义验证出错: {e}")
            
    def add_rule(self, name: str, validator_func: Callable) -> None:
        """
        添加自定义验证规则
        
        Args:
            name: 规则名称
            validator_func: 验证函数，签名为 (value, params, field_name) -> bool
        """
        if not callable(validator_func):
            raise ValidationError("验证函数必须是可调用对象")
            
        # 检查函数签名
        sig = inspect.signature(validator_func)
        if len(sig.parameters) != 3:
            raise ValidationError("验证函数必须接受3个参数: (value, params, field_name)")
            
        self._validation_rules[name] = validator_func
        
    def remove_rule(self, name: str) -> bool:
        """
        移除验证规则
        
        Args:
            name: 规则名称
            
        Returns:
            bool: 移除是否成功
        """
        if name in self._validation_rules:
            del self._validation_rules[name]
            return True
        return False
        
    def get_rules(self) -> List[str]:
        """
        获取所有可用的验证规则名称
        
        Returns:
            List[str]: 规则名称列表
        """
        return list(self._validation_rules.keys())
        
    def get_errors(self) -> List[str]:
        """
        获取最近一次验证的错误信息
        
        Returns:
            List[str]: 错误信息列表
        """
        return self._errors.copy()
        
    def clear_errors(self) -> None:
        """
        清除所有错误信息
        """
        self._errors.clear()
        
    def validate_dict(self, data: Dict[str, Any], schema: Dict[str, Any]) -> bool:
        """
        验证字典数据
        
        Args:
            data: 要验证的数据字典
            schema: 验证模式字典
            
        Returns:
            bool: 验证是否通过
            
        Example:
            schema = {
                'name': {'required': {}, 'type': str, 'length': {'min': 1, 'max': 50}},
                'age': {'required': {}, 'type': int, 'range': {'min': 0, 'max': 150}},
                'email': {'type': str, 'email': {}}
            }
        """
        if not isinstance(data, dict):
            raise ValidationError("数据必须是字典类型")
            
        if not isinstance(schema, dict):
            raise ValidationError("验证模式必须是字典类型")
            
        # 清除之前的错误
        self._errors.clear()
        errors = []
        
        for field_name, rules in schema.items():
            try:
                value = data.get(field_name)
                result = self.validate(value, rules, field_name)
                if not result:
                    # 验证失败但没有抛出异常，检查是否有错误信息
                    field_errors = [err for err in self._errors if field_name in err]
                    if field_errors:
                        errors.extend(field_errors)
                    else:
                        error_msg = f"字段 '{field_name}' 验证失败"
                        errors.append(error_msg)
                        self._errors.append(error_msg)
            except ValidationError as e:
                error_msg = str(e)
                errors.append(error_msg)
                self._errors.append(error_msg)
                if self.strict_mode:
                    raise
                    
        if errors and self.strict_mode:
            raise ValidationError(f"验证失败: {'; '.join(errors)}")
            
        return len(errors) == 0
        
    def validate_list(self, data: List[Any], item_rules: Union[str, List[str], Dict[str, Any]]) -> bool:
        """
        验证列表数据
        
        Args:
            data: 要验证的列表数据
            item_rules: 列表项的验证规则
            
        Returns:
            bool: 验证是否通过
        """
        if not isinstance(data, list):
            raise ValidationError("数据必须是列表类型")
            
        errors = []
        
        for i, item in enumerate(data):
            try:
                self.validate(item, item_rules, f"item[{i}]")
            except ValidationError as e:
                errors.append(str(e))
                if self.strict_mode:
                    raise
                    
        if errors and self.strict_mode:
            raise ValidationError(f"列表验证失败: {'; '.join(errors)}")
            
        return len(errors) == 0
        
    @staticmethod
    def is_valid_type(value: Any, expected_type: Type) -> bool:
        """
        检查值是否为指定类型
        
        Args:
            value: 要检查的值
            expected_type: 期望的类型
            
        Returns:
            bool: 是否为指定类型
        """
        return isinstance(value, expected_type)
        
    @staticmethod
    def is_valid_range(value: Union[int, float], min_val: Optional[Union[int, float]] = None, 
                      max_val: Optional[Union[int, float]] = None) -> bool:
        """
        检查数值是否在指定范围内
        
        Args:
            value: 要检查的值
            min_val: 最小值
            max_val: 最大值
            
        Returns:
            bool: 是否在范围内
        """
        if not isinstance(value, (int, float)):
            return False
            
        if min_val is not None and value < min_val:
            return False
            
        if max_val is not None and value > max_val:
            return False
            
        return True
        
    @staticmethod
    def is_valid_length(value: Any, min_len: Optional[int] = None, 
                       max_len: Optional[int] = None) -> bool:
        """
        检查值的长度是否在指定范围内
        
        Args:
            value: 要检查的值
            min_len: 最小长度
            max_len: 最大长度
            
        Returns:
            bool: 长度是否在范围内
        """
        if not hasattr(value, '__len__'):
            return False
            
        length = len(value)
        
        if min_len is not None and length < min_len:
            return False
            
        if max_len is not None and length > max_len:
            return False
            
        return True
        
    def __repr__(self) -> str:
        """字符串表示"""
        return f"DataValidator(strict_mode={self.strict_mode}, rules={len(self._validation_rules)})"
        
    def __str__(self) -> str:
        """字符串表示"""
        return self.__repr__()