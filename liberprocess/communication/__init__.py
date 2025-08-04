# -*- coding: utf-8 -*-
"""
liberprocess.communication - 进程间通信模块

提供多种进程间通信机制，包括Queue、Pipe和Manager等。
支持高效的数据序列化和反序列化。
"""

from .queue_comm import QueueCommunication
from .pipe_comm import PipeCommunication
from .manager_comm import ManagerCommunication

__all__ = [
    'QueueCommunication',
    'PipeCommunication',
    'ManagerCommunication'
]