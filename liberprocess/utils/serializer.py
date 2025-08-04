# -*- coding: utf-8 -*-
"""
liberprocess.utils.serializer - 数据序列化器

提供数据序列化和反序列化功能。
支持多种序列化格式：JSON、Pickle、MessagePack等。
"""

import json
import pickle
import base64
import gzip
import zlib
from typing import Any, Dict, Optional, Union, Type, Callable, List
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from enum import Enum

try:
    import msgpack
    HAS_MSGPACK = True
except ImportError:
    HAS_MSGPACK = False
    
try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False


class SerializationFormat(Enum):
    """序列化格式枚举"""
    JSON = "json"
    PICKLE = "pickle"
    MSGPACK = "msgpack"
    YAML = "yaml"
    BASE64 = "base64"


class CompressionType(Enum):
    """压缩类型枚举"""
    NONE = "none"
    GZIP = "gzip"
    ZLIB = "zlib"


class SerializationError(Exception):
    """序列化异常"""
    pass


class DataSerializer:
    """
    数据序列化器
    
    提供多种格式的数据序列化和反序列化功能。
    支持压缩、自定义编码器、类型转换等高级功能。
    """
    
    def __init__(self, 
                 default_format: SerializationFormat = SerializationFormat.JSON,
                 compression: CompressionType = CompressionType.NONE,
                 encoding: str = 'utf-8',
                 ensure_ascii: bool = False,
                 indent: Optional[int] = None):
        """
        初始化数据序列化器
        
        Args:
            default_format: 默认序列化格式
            compression: 压缩类型
            encoding: 字符编码
            ensure_ascii: 是否确保ASCII编码（JSON格式）
            indent: 缩进空格数（JSON/YAML格式）
        """
        self.default_format = default_format
        self.compression = compression
        self.encoding = encoding
        self.ensure_ascii = ensure_ascii
        self.indent = indent
        
        # 自定义编码器和解码器
        self._custom_encoders: Dict[Type, Callable] = {}
        self._custom_decoders: Dict[str, Callable] = {}
        
        # 设置默认编码器
        self._setup_default_encoders()
        
        # 验证依赖
        self._validate_dependencies()
        
    def _setup_default_encoders(self) -> None:
        """
        设置默认类型编码器
        """
        self._custom_encoders.update({
            datetime: self._encode_datetime,
            date: self._encode_date,
            Decimal: self._encode_decimal,
            Path: self._encode_path,
            set: self._encode_set,
            frozenset: self._encode_frozenset,
            complex: self._encode_complex,
            bytes: self._encode_bytes
        })
        
        self._custom_decoders.update({
            'datetime': self._decode_datetime,
            'date': self._decode_date,
            'decimal': self._decode_decimal,
            'path': self._decode_path,
            'set': self._decode_set,
            'frozenset': self._decode_frozenset,
            'complex': self._decode_complex,
            'bytes': self._decode_bytes
        })
    
    # 编码器方法
    def _encode_datetime(self, obj):
        """编码datetime对象"""
        return {'__type__': 'datetime', 'value': obj.isoformat()}
    
    def _encode_date(self, obj):
        """编码date对象"""
        return {'__type__': 'date', 'value': obj.isoformat()}
    
    def _encode_decimal(self, obj):
        """编码Decimal对象"""
        return {'__type__': 'decimal', 'value': str(obj)}
    
    def _encode_path(self, obj):
        """编码Path对象"""
        return {'__type__': 'path', 'value': str(obj)}
    
    def _encode_set(self, obj):
        """编码set对象"""
        return {'__type__': 'set', 'value': list(obj)}
    
    def _encode_frozenset(self, obj):
        """编码frozenset对象"""
        return {'__type__': 'frozenset', 'value': list(obj)}
    
    def _encode_complex(self, obj):
        """编码complex对象"""
        return {'__type__': 'complex', 'value': [obj.real, obj.imag]}
    
    def _encode_bytes(self, obj):
        """编码bytes对象"""
        return {'__type__': 'bytes', 'value': base64.b64encode(obj).decode('ascii')}
    
    # 解码器方法
    def _decode_datetime(self, value):
        """解码datetime对象"""
        return datetime.fromisoformat(value)
    
    def _decode_date(self, value):
        """解码date对象"""
        return date.fromisoformat(value)
    
    def _decode_decimal(self, value):
        """解码Decimal对象"""
        return Decimal(value)
    
    def _decode_path(self, value):
        """解码Path对象"""
        return Path(value)
    
    def _decode_set(self, value):
        """解码set对象"""
        return set(value)
    
    def _decode_frozenset(self, value):
        """解码frozenset对象"""
        return frozenset(value)
    
    def _decode_complex(self, value):
        """解码complex对象"""
        return complex(value[0], value[1])
    
    def _decode_bytes(self, value):
        """解码bytes对象"""
        return base64.b64decode(value.encode('ascii'))
        
    def _validate_dependencies(self) -> None:
        """
        验证可选依赖
        """
        if self.default_format == SerializationFormat.MSGPACK and not HAS_MSGPACK:
            raise SerializationError("MessagePack格式需要安装msgpack库: pip install msgpack")
            
        if self.default_format == SerializationFormat.YAML and not HAS_YAML:
            raise SerializationError("YAML格式需要安装PyYAML库: pip install PyYAML")
            
    def add_encoder(self, type_class: Type, encoder_func: Callable) -> None:
        """
        添加自定义类型编码器
        
        Args:
            type_class: 要编码的类型
            encoder_func: 编码函数，接受对象返回可序列化的数据
        """
        self._custom_encoders[type_class] = encoder_func
        
    def add_decoder(self, type_name: str, decoder_func: Callable) -> None:
        """
        添加自定义类型解码器
        
        Args:
            type_name: 类型名称
            decoder_func: 解码函数，接受值返回原始对象
        """
        self._custom_decoders[type_name] = decoder_func
        
    def _encode_object(self, obj: Any) -> Any:
        """
        编码对象（处理自定义类型）
        
        Args:
            obj: 要编码的对象
            
        Returns:
            Any: 编码后的对象
        """
        # 检查是否有自定义编码器
        for type_class, encoder in self._custom_encoders.items():
            if isinstance(obj, type_class):
                return encoder(obj)
                
        # 处理字典
        if isinstance(obj, dict):
            return {key: self._encode_object(value) for key, value in obj.items()}
            
        # 处理列表和元组
        if isinstance(obj, (list, tuple)):
            encoded_list = [self._encode_object(item) for item in obj]
            if isinstance(obj, tuple):
                return {'__type__': 'tuple', 'value': encoded_list}
            return encoded_list
            
        # 基本类型直接返回
        return obj
        
    def _decode_object(self, obj: Any) -> Any:
        """
        解码对象（处理自定义类型）
        
        Args:
            obj: 要解码的对象
            
        Returns:
            Any: 解码后的对象
        """
        # 处理自定义类型标记
        if isinstance(obj, dict) and '__type__' in obj:
            type_name = obj['__type__']
            value = obj['value']
            
            if type_name in self._custom_decoders:
                return self._custom_decoders[type_name](value)
            elif type_name == 'tuple':
                return tuple(self._decode_object(item) for item in value)
                
        # 处理字典
        if isinstance(obj, dict):
            return {key: self._decode_object(value) for key, value in obj.items()}
            
        # 处理列表
        if isinstance(obj, list):
            return [self._decode_object(item) for item in obj]
            
        # 基本类型直接返回
        return obj
        
    def _compress_data(self, data: bytes) -> bytes:
        """
        压缩数据
        
        Args:
            data: 要压缩的数据
            
        Returns:
            bytes: 压缩后的数据
        """
        if self.compression == CompressionType.GZIP:
            return gzip.compress(data)
        elif self.compression == CompressionType.ZLIB:
            return zlib.compress(data)
        else:
            return data
            
    def _decompress_data(self, data: bytes) -> bytes:
        """
        解压缩数据
        
        Args:
            data: 要解压缩的数据
            
        Returns:
            bytes: 解压缩后的数据
        """
        if self.compression == CompressionType.GZIP:
            return gzip.decompress(data)
        elif self.compression == CompressionType.ZLIB:
            return zlib.decompress(data)
        else:
            return data
            
    def serialize(self, obj: Any, 
                 format_type: Optional[SerializationFormat] = None,
                 **kwargs) -> bytes:
        """
        序列化对象
        
        Args:
            obj: 要序列化的对象
            format_type: 序列化格式（可选）
            **kwargs: 格式特定的参数
            
        Returns:
            bytes: 序列化后的数据
            
        Raises:
            SerializationError: 序列化失败时抛出
        """
        format_type = format_type or self.default_format
        
        try:
            # 预处理对象
            processed_obj = self._encode_object(obj)
            
            # 根据格式序列化
            if format_type == SerializationFormat.JSON:
                data = json.dumps(
                    processed_obj,
                    ensure_ascii=kwargs.get('ensure_ascii', self.ensure_ascii),
                    indent=kwargs.get('indent', self.indent),
                    separators=kwargs.get('separators'),
                    sort_keys=kwargs.get('sort_keys', False)
                ).encode(self.encoding)
                
            elif format_type == SerializationFormat.PICKLE:
                data = pickle.dumps(
                    processed_obj,
                    protocol=kwargs.get('protocol', pickle.HIGHEST_PROTOCOL)
                )
                
            elif format_type == SerializationFormat.MSGPACK:
                if not HAS_MSGPACK:
                    raise SerializationError("MessagePack库未安装")
                data = msgpack.packb(
                    processed_obj,
                    use_bin_type=kwargs.get('use_bin_type', True)
                )
                
            elif format_type == SerializationFormat.YAML:
                if not HAS_YAML:
                    raise SerializationError("PyYAML库未安装")
                data = yaml.dump(
                    processed_obj,
                    default_flow_style=kwargs.get('default_flow_style', False),
                    indent=kwargs.get('indent', self.indent),
                    allow_unicode=kwargs.get('allow_unicode', True)
                ).encode(self.encoding)
                
            elif format_type == SerializationFormat.BASE64:
                # 先用pickle序列化，再base64编码
                pickle_data = pickle.dumps(processed_obj)
                data = base64.b64encode(pickle_data)
                
            else:
                raise SerializationError(f"不支持的序列化格式: {format_type}")
                
            # 压缩数据
            return self._compress_data(data)
            
        except Exception as e:
            if isinstance(e, SerializationError):
                raise
            raise SerializationError(f"序列化失败: {e}")
            
    def deserialize(self, data: bytes, 
                   format_type: Optional[SerializationFormat] = None,
                   **kwargs) -> Any:
        """
        反序列化数据
        
        Args:
            data: 要反序列化的数据
            format_type: 序列化格式（可选）
            **kwargs: 格式特定的参数
            
        Returns:
            Any: 反序列化后的对象
            
        Raises:
            SerializationError: 反序列化失败时抛出
        """
        format_type = format_type or self.default_format
        
        try:
            # 解压缩数据
            decompressed_data = self._decompress_data(data)
            
            # 根据格式反序列化
            if format_type == SerializationFormat.JSON:
                text_data = decompressed_data.decode(self.encoding)
                obj = json.loads(text_data)
                
            elif format_type == SerializationFormat.PICKLE:
                obj = pickle.loads(decompressed_data)
                
            elif format_type == SerializationFormat.MSGPACK:
                if not HAS_MSGPACK:
                    raise SerializationError("MessagePack库未安装")
                obj = msgpack.unpackb(
                    decompressed_data,
                    raw=kwargs.get('raw', False),
                    strict_map_key=kwargs.get('strict_map_key', True)
                )
                
            elif format_type == SerializationFormat.YAML:
                if not HAS_YAML:
                    raise SerializationError("PyYAML库未安装")
                text_data = decompressed_data.decode(self.encoding)
                obj = yaml.safe_load(text_data)
                
            elif format_type == SerializationFormat.BASE64:
                # 先base64解码，再pickle反序列化
                pickle_data = base64.b64decode(decompressed_data)
                obj = pickle.loads(pickle_data)
                
            else:
                raise SerializationError(f"不支持的序列化格式: {format_type}")
                
            # 后处理对象
            return self._decode_object(obj)
            
        except Exception as e:
            if isinstance(e, SerializationError):
                raise
            raise SerializationError(f"反序列化失败: {e}")
            
    def serialize_to_string(self, obj: Any, 
                           format_type: Optional[SerializationFormat] = None,
                           **kwargs) -> str:
        """
        序列化对象为字符串
        
        Args:
            obj: 要序列化的对象
            format_type: 序列化格式（可选）
            **kwargs: 格式特定的参数
            
        Returns:
            str: 序列化后的字符串
        """
        data = self.serialize(obj, format_type, **kwargs)
        
        # 对于二进制格式，使用base64编码
        format_type = format_type or self.default_format
        if format_type in [SerializationFormat.PICKLE, SerializationFormat.MSGPACK]:
            return base64.b64encode(data).decode('ascii')
        else:
            return data.decode(self.encoding)
            
    def deserialize_from_string(self, text: str, 
                               format_type: Optional[SerializationFormat] = None,
                               **kwargs) -> Any:
        """
        从字符串反序列化对象
        
        Args:
            text: 要反序列化的字符串
            format_type: 序列化格式（可选）
            **kwargs: 格式特定的参数
            
        Returns:
            Any: 反序列化后的对象
        """
        format_type = format_type or self.default_format
        
        # 对于二进制格式，先base64解码
        if format_type in [SerializationFormat.PICKLE, SerializationFormat.MSGPACK]:
            data = base64.b64decode(text.encode('ascii'))
        else:
            data = text.encode(self.encoding)
            
        return self.deserialize(data, format_type, **kwargs)
        
    def serialize_to_file(self, obj: Any, file_path: Union[str, Path], 
                         format_type: Optional[SerializationFormat] = None,
                         **kwargs) -> None:
        """
        序列化对象到文件
        
        Args:
            obj: 要序列化的对象
            file_path: 文件路径
            format_type: 序列化格式（可选）
            **kwargs: 格式特定的参数
        """
        data = self.serialize(obj, format_type, **kwargs)
        
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'wb') as f:
            f.write(data)
            
    def deserialize_from_file(self, file_path: Union[str, Path], 
                             format_type: Optional[SerializationFormat] = None,
                             **kwargs) -> Any:
        """
        从文件反序列化对象
        
        Args:
            file_path: 文件路径
            format_type: 序列化格式（可选）
            **kwargs: 格式特定的参数
            
        Returns:
            Any: 反序列化后的对象
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise SerializationError(f"文件不存在: {file_path}")
            
        with open(file_path, 'rb') as f:
            data = f.read()
            
        return self.deserialize(data, format_type, **kwargs)
        
    def get_size(self, obj: Any, 
                format_type: Optional[SerializationFormat] = None) -> int:
        """
        获取序列化后的数据大小
        
        Args:
            obj: 要序列化的对象
            format_type: 序列化格式（可选）
            
        Returns:
            int: 数据大小（字节）
        """
        data = self.serialize(obj, format_type)
        return len(data)
        
    def compare_formats(self, obj: Any, 
                       formats: Optional[List[SerializationFormat]] = None) -> Dict[str, Dict[str, Any]]:
        """
        比较不同序列化格式的性能
        
        Args:
            obj: 要序列化的对象
            formats: 要比较的格式列表
            
        Returns:
            Dict: 比较结果
        """
        import time
        
        if formats is None:
            formats = [SerializationFormat.JSON, SerializationFormat.PICKLE]
            if HAS_MSGPACK:
                formats.append(SerializationFormat.MSGPACK)
            if HAS_YAML:
                formats.append(SerializationFormat.YAML)
                
        results = {}
        
        for format_type in formats:
            try:
                # 序列化性能测试
                start_time = time.time()
                data = self.serialize(obj, format_type)
                serialize_time = time.time() - start_time
                
                # 反序列化性能测试
                start_time = time.time()
                restored_obj = self.deserialize(data, format_type)
                deserialize_time = time.time() - start_time
                
                results[format_type.value] = {
                    'size': len(data),
                    'serialize_time': serialize_time,
                    'deserialize_time': deserialize_time,
                    'total_time': serialize_time + deserialize_time,
                    'success': True
                }
                
            except Exception as e:
                results[format_type.value] = {
                    'error': str(e),
                    'success': False
                }
                
        return results
        
    def is_serializable(self, obj: Any, 
                       format_type: Optional[SerializationFormat] = None) -> bool:
        """
        检查对象是否可序列化
        
        Args:
            obj: 要检查的对象
            format_type: 序列化格式（可选）
            
        Returns:
            bool: 是否可序列化
        """
        try:
            self.serialize(obj, format_type)
            return True
        except Exception:
            return False
            
    def get_config(self) -> Dict[str, Any]:
        """
        获取序列化器配置信息
        
        Returns:
            Dict: 配置信息
        """
        return {
            'default_format': self.default_format.value,
            'compression': self.compression.value,
            'encoding': self.encoding,
            'ensure_ascii': self.ensure_ascii,
            'indent': self.indent,
            'custom_encoders': list(self._custom_encoders.keys()),
            'custom_decoders': list(self._custom_decoders.keys()),
            'available_formats': {
                'json': True,
                'pickle': True,
                'msgpack': HAS_MSGPACK,
                'yaml': HAS_YAML,
                'base64': True
            }
        }
        
    @classmethod
    def create_json_serializer(cls, **kwargs) -> 'DataSerializer':
        """
        创建JSON序列化器
        
        Args:
            **kwargs: 其他参数
            
        Returns:
            DataSerializer: JSON序列化器实例
        """
        return cls(default_format=SerializationFormat.JSON, **kwargs)
        
    @classmethod
    def create_pickle_serializer(cls, **kwargs) -> 'DataSerializer':
        """
        创建Pickle序列化器
        
        Args:
            **kwargs: 其他参数
            
        Returns:
            DataSerializer: Pickle序列化器实例
        """
        return cls(default_format=SerializationFormat.PICKLE, **kwargs)
        
    @classmethod
    def create_msgpack_serializer(cls, **kwargs) -> 'DataSerializer':
        """
        创建MessagePack序列化器
        
        Args:
            **kwargs: 其他参数
            
        Returns:
            DataSerializer: MessagePack序列化器实例
        """
        if not HAS_MSGPACK:
            raise SerializationError("MessagePack库未安装")
        return cls(default_format=SerializationFormat.MSGPACK, **kwargs)
        
    @classmethod
    def create_compressed_serializer(cls, 
                                   compression: CompressionType = CompressionType.GZIP,
                                   **kwargs) -> 'DataSerializer':
        """
        创建压缩序列化器
        
        Args:
            compression: 压缩类型
            **kwargs: 其他参数
            
        Returns:
            DataSerializer: 压缩序列化器实例
        """
        return cls(compression=compression, **kwargs)
        
    def __repr__(self) -> str:
        """字符串表示"""
        return (f"DataSerializer(format={self.default_format.value}, "
                f"compression={self.compression.value}, encoding={self.encoding})")
        
    def __str__(self) -> str:
        """字符串表示"""
        return self.__repr__()