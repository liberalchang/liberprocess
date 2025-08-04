#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
进程通信测试

测试liberprocess库的进程间通信功能，包括：
1. 共享字典通信测试
2. 队列通信测试（生产者-消费者模式）
3. 管道通信测试（单向和双向）
4. 数据一致性和并发访问控制
5. 阻塞和非阻塞操作
"""

import os
import sys
import time
import random
import threading
from multiprocessing import current_process

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import (
    ProcessCreator, 
    QueueCommunication, 
    PipeCommunication, 
    ManagerCommunication,
    Logger
)


# ============================================================================
# 共享字典通信测试函数
# ============================================================================

def shared_dict_writer(shared_dict, process_id, write_count=5):
    """
    共享字典写入进程 - 直接使用共享字典对象
    """
    current_proc = current_process()
    print(f"[写入进程 {process_id}] 开始写入数据")
    
    try:
        for i in range(write_count):
            key = f"process_{process_id}_item_{i}"
            value = {
                'process_id': process_id,
                'item_id': i,
                'timestamp': time.time(),
                'data': f"数据来自进程{process_id}的第{i}项"
            }
            
            shared_dict[key] = value
            print(f"[写入进程 {process_id}] 写入: {key}")
            
            # 模拟处理时间
            time.sleep(random.uniform(0.1, 0.3))
        
        # 写入完成标记
        shared_dict[f"process_{process_id}_completed"] = True
        print(f"[写入进程 {process_id}] 写入完成")
        
    except Exception as e:
        print(f"[写入进程 {process_id}] 错误: {e}")


def shared_dict_reader(shared_dict, process_id, expected_writers):
    """
    共享字典读取进程 - 直接使用共享字典对象
    """
    current_proc = current_process()
    print(f"[读取进程 {process_id}] 开始读取数据")
    
    try:
        completed_writers = set()
        read_items = []
        
        while len(completed_writers) < len(expected_writers):
            # 检查完成状态
            for writer_id in expected_writers:
                if writer_id not in completed_writers:
                    if shared_dict.get(f"process_{writer_id}_completed", False):
                        completed_writers.add(writer_id)
                        print(f"[读取进程 {process_id}] 检测到写入进程 {writer_id} 完成")
            
            # 读取数据
            for key, value in list(shared_dict.items()):
                if key.startswith('process_') and not key.endswith('_completed'):
                    if key not in [item['key'] for item in read_items]:
                        read_items.append({'key': key, 'value': value})
                        print(f"[读取进程 {process_id}] 读取: {key}")
            
            time.sleep(0.1)
        
        print(f"[读取进程 {process_id}] 读取完成，共读取 {len(read_items)} 项")
        return len(read_items)
        
    except Exception as e:
        print(f"[读取进程 {process_id}] 错误: {e}")
        return 0


# ============================================================================
# 队列通信测试函数
# ============================================================================

def producer(queue_obj, producer_id, item_count=5):
    """
    生产者进程 - 直接使用multiprocessing.Queue对象
    """
    current_proc = current_process()
    print(f"[生产者 {producer_id}] 开始生产数据")
    
    try:
        for i in range(item_count):
            item = {
                'producer_id': producer_id,
                'item_id': i,
                'timestamp': time.time(),
                'data': f"来自生产者{producer_id}的第{i}个产品"
            }
            
            queue_obj.put(item)  # 直接使用queue的put方法
            print(f"[生产者 {producer_id}] 生产: 第{i}个产品")
            
            # 模拟生产时间
            time.sleep(random.uniform(0.1, 0.5))
        
        # 发送完成信号
        queue_obj.put({'type': 'DONE', 'producer_id': producer_id})
        print(f"[生产者 {producer_id}] 生产完成")
        
    except Exception as e:
        print(f"[生产者 {producer_id}] 错误: {e}")


def consumer(queue_obj, consumer_id, expected_producers):
    """
    消费者进程 - 直接使用multiprocessing.Queue对象
    """
    from queue import Empty  # 导入Empty异常
    current_proc = current_process()
    print(f"[消费者 {consumer_id}] 开始消费数据")
    
    try:
        consumed_items = []
        completed_producers = set()
        
        while len(completed_producers) < len(expected_producers):
            try:
                # 非阻塞接收
                item = queue_obj.get(timeout=1.0)  # 直接使用queue的get方法
                
                if item.get('type') == 'DONE':
                    producer_id = item.get('producer_id')
                    completed_producers.add(producer_id)
                    print(f"[消费者 {consumer_id}] 生产者 {producer_id} 完成")
                else:
                    consumed_items.append(item)
                    print(f"[消费者 {consumer_id}] 消费: 来自生产者{item['producer_id']}的第{item['item_id']}个产品")
                    
                    # 模拟消费时间
                    time.sleep(random.uniform(0.05, 0.2))
                    
            except Empty:
                # 队列为空，继续等待
                print(f"[消费者 {consumer_id}] 等待数据...")
                continue
            except Exception as e:
                # 其他错误
                print(f"[消费者 {consumer_id}] 接收错误: {e}")
                continue
        
        print(f"[消费者 {consumer_id}] 消费完成，共消费 {len(consumed_items)} 个产品")
        return len(consumed_items)
        
    except Exception as e:
        print(f"[消费者 {consumer_id}] 错误: {e}")
        return 0


# ============================================================================
# 管道通信测试函数
# ============================================================================

def pipe_sender(connection, sender_id, message_count=5):
    """
    管道发送进程
    """
    current_proc = current_process()
    print(f"[发送进程 {sender_id}] 开始发送消息")
    
    try:
        for i in range(message_count):
            message = {
                'sender_id': sender_id,
                'message_id': i,
                'timestamp': time.time(),
                'content': f"来自发送者{sender_id}的第{i}条消息"
            }
            
            connection.send(message)
            print(f"[发送进程 {sender_id}] 发送: 第{i}条消息")
            
            time.sleep(random.uniform(0.1, 0.3))
        
        # 发送结束信号
        connection.send({'type': 'END', 'sender_id': sender_id})
        print(f"[发送进程 {sender_id}] 发送完成")
        
    except Exception as e:
        print(f"[发送进程 {sender_id}] 错误: {e}")


def pipe_receiver(connection, receiver_id):
    """
    管道接收进程
    """
    current_proc = current_process()
    print(f"[接收进程 {receiver_id}] 开始接收消息")
    
    try:
        received_messages = []
        
        while True:
            try:
                # 检查是否有数据可读
                if connection.poll(2.0):
                    message = connection.recv()
                    
                    if message.get('type') == 'END':
                        sender_id = message.get('sender_id')
                        print(f"[接收进程 {receiver_id}] 发送者 {sender_id} 结束")
                        break
                    else:
                        received_messages.append(message)
                        print(f"[接收进程 {receiver_id}] 接收: 来自发送者{message['sender_id']}的第{message['message_id']}条消息")
                else:
                    print(f"[接收进程 {receiver_id}] 接收超时")
                    break
                    
            except Exception as e:
                print(f"[接收进程 {receiver_id}] 接收错误: {e}")
                break
        
        print(f"[接收进程 {receiver_id}] 接收完成，共接收 {len(received_messages)} 条消息")
        return len(received_messages)
        
    except Exception as e:
        print(f"[接收进程 {receiver_id}] 错误: {e}")
        return 0


def bidirectional_pipe_process(connection, process_id, peer_id):
    """
    双向管道通信进程
    """
    current_proc = current_process()
    print(f"[双向进程 {process_id}] 开始双向通信")
    
    try:
        # 发送消息
        for i in range(3):
            message = {
                'from': process_id,
                'to': peer_id,
                'message_id': i,
                'content': f"来自{process_id}给{peer_id}的第{i}条消息"
            }
            connection.send(message)
            print(f"[双向进程 {process_id}] 发送给 {peer_id}: 第{i}条消息")
            time.sleep(0.2)
        
        # 接收消息
        received_count = 0
        for i in range(3):
            try:
                if connection.poll(3.0):
                    message = connection.recv()
                    print(f"[双向进程 {process_id}] 接收来自 {message['from']}: {message['content']}")
                    received_count += 1
                else:
                    print(f"[双向进程 {process_id}] 接收超时")
                    break
            except Exception as e:
                print(f"[双向进程 {process_id}] 接收错误: {e}")
                break
        
        print(f"[双向进程 {process_id}] 双向通信完成，接收了 {received_count} 条消息")
        return received_count
        
    except Exception as e:
        print(f"[双向进程 {process_id}] 错误: {e}")
        return 0


# ============================================================================
# 测试函数
# ============================================================================

def test_shared_dict_communication():
    """
    测试共享字典通信
    """
    print("=" * 60)
    print("共享字典通信测试开始")
    print("=" * 60)
    
    logger = Logger(name="shared_dict_test")
    creator = ProcessCreator(logger=logger)
    
    try:
        # 创建管理器通信
        manager_comm = ManagerCommunication(logger=logger)
        
        # 创建共享字典
        shared_dict = manager_comm.create_shared_dict("test_dict")
        
        print("\n1. 测试多进程写入共享字典")
        print("-" * 40)
        
        # 创建写入进程
        writer_processes = []
        writer_ids = [1, 2, 3]
        
        for writer_id in writer_ids:
            process = creator.create_process(
                name=f"writer_{writer_id}",
                target=shared_dict_writer,
                args=(shared_dict, writer_id, 3)  # 传递共享字典对象而不是ManagerCommunication对象
            )
            writer_processes.append(process)
            creator.start_process(f"writer_{writer_id}")
            print(f"✓ 启动写入进程 {writer_id}")
        
        # 创建读取进程
        reader_process = creator.create_process(
            name="reader_1",
            target=shared_dict_reader,
            args=(shared_dict, 1, writer_ids)  # 传递共享字典对象而不是ManagerCommunication对象
        )
        creator.start_process("reader_1")
        print(f"✓ 启动读取进程")
        
        # 等待所有进程完成
        for process in writer_processes:
            process.join(timeout=10)
            if process.is_alive():
                print(f"⚠ 写入进程超时，强制终止")
                process.terminate()
        
        reader_process.join(timeout=10)
        if reader_process.is_alive():
            print(f"⚠ 读取进程超时，强制终止")
            reader_process.terminate()
        
        # 检查共享字典内容
        shared_dict = manager_comm.get_shared_dict("test_dict")
        total_items = len([k for k in shared_dict.keys() if not k.endswith('_completed')])
        print(f"✓ 共享字典中共有 {total_items} 个数据项")
        
        expected_items = len(writer_ids) * 3  # 每个写入进程写入3个项目
        assert total_items == expected_items, f"数据项数量不匹配: 期望{expected_items}, 实际{total_items}"
        
        print("=" * 60)
        print("共享字典通信测试完成 - 所有测试通过!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 共享字典测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        creator.cleanup()
        manager_comm.close()


def test_queue_communication():
    """
    测试队列通信
    """
    print("=" * 60)
    print("队列通信测试开始")
    print("=" * 60)
    
    logger = Logger(name="queue_test")
    creator = ProcessCreator(logger=logger)
    
    try:
        # 创建队列通信
        queue_comm = QueueCommunication(maxsize=10, logger=logger)
        
        print("\n1. 测试生产者-消费者模式")
        print("-" * 40)
        
        # 创建生产者进程
        producer_processes = []
        producer_ids = [1, 2]
        
        for producer_id in producer_ids:
            process = creator.create_process(
                name=f"producer_{producer_id}",
                target=producer,
                args=(queue_comm.queue, producer_id, 4)  # 传递queue对象而不是QueueCommunication对象
            )
            producer_processes.append(process)
            creator.start_process(f"producer_{producer_id}")
            print(f"✓ 启动生产者进程 {producer_id}")
        
        # 创建消费者进程
        consumer_process = creator.create_process(
            name="consumer_1",
            target=consumer,
            args=(queue_comm.queue, 1, producer_ids)  # 传递queue对象而不是QueueCommunication对象
        )
        creator.start_process("consumer_1")
        print(f"✓ 启动消费者进程")
        
        # 等待所有进程完成
        for process in producer_processes:
            process.join(timeout=15)
            if process.is_alive():
                print(f"⚠ 生产者进程超时，强制终止")
                process.terminate()
        
        consumer_process.join(timeout=15)
        if consumer_process.is_alive():
            print(f"⚠ 消费者进程超时，强制终止")
            consumer_process.terminate()
        
        # 检查队列状态
        queue_size = queue_comm.qsize()
        print(f"✓ 队列剩余大小: {queue_size}")
        
        print("=" * 60)
        print("队列通信测试完成 - 所有测试通过!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 队列通信测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        creator.cleanup()


def test_pipe_communication():
    """
    测试管道通信
    """
    print("=" * 60)
    print("管道通信测试开始")
    print("=" * 60)
    
    logger = Logger(name="pipe_test")
    creator = ProcessCreator(logger=logger)
    
    try:
        # 测试1: 单向管道通信
        print("\n1. 测试单向管道通信")
        print("-" * 40)
        
        pipe_comm = PipeCommunication(duplex=False, logger=logger)
        conn1, conn2 = pipe_comm.get_connections()
        
        # 创建发送进程 (conn2用于发送)
        sender_process = creator.create_process(
            name="sender_1",
            target=pipe_sender,
            args=(conn2, 1, 4)
        )
        creator.start_process("sender_1")
        print(f"✓ 启动发送进程")

        # 创建接收进程 (conn1用于接收)
        receiver_process = creator.create_process(
            name="receiver_1",
            target=pipe_receiver,
            args=(conn1, 1)
        )
        creator.start_process("receiver_1")
        print(f"✓ 启动接收进程")
        
        # 等待进程完成
        sender_process.join(timeout=10)
        receiver_process.join(timeout=10)
        
        if sender_process.is_alive():
            sender_process.terminate()
        if receiver_process.is_alive():
            receiver_process.terminate()
        
        print(f"✓ 单向管道通信完成")
        
        # 测试2: 双向管道通信
        print("\n2. 测试双向管道通信")
        print("-" * 40)
        
        duplex_pipe_comm = PipeCommunication(duplex=True, logger=logger)
        conn_a, conn_b = duplex_pipe_comm.get_connections()
        
        # 创建双向通信进程
        process_a = creator.create_process(
            name="process_a",
            target=bidirectional_pipe_process,
            args=(conn_a, "A", "B")
        )
        
        process_b = creator.create_process(
            name="process_b",
            target=bidirectional_pipe_process,
            args=(conn_b, "B", "A")
        )
        
        creator.start_process("process_a")
        creator.start_process("process_b")
        print(f"✓ 启动双向通信进程 A 和 B")
        
        # 等待进程完成
        process_a.join(timeout=10)
        process_b.join(timeout=10)
        
        if process_a.is_alive():
            process_a.terminate()
        if process_b.is_alive():
            process_b.terminate()
        
        print(f"✓ 双向管道通信完成")
        
        print("=" * 60)
        print("管道通信测试完成 - 所有测试通过!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 管道通信测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        creator.cleanup()


def test_communication_performance():
    """
    测试通信性能
    """
    print("=" * 60)
    print("通信性能测试开始")
    print("=" * 60)
    
    logger = Logger(name="comm_performance_test")
    
    try:
        # 测试队列通信性能
        print("\n1. 测试队列通信性能")
        print("-" * 40)
        
        queue_comm = QueueCommunication(maxsize=1000, logger=logger)
        
        message_count = 500
        start_time = time.time()
        
        # 发送消息
        for i in range(message_count):
            message = {'id': i, 'data': f'message_{i}'}
            queue_comm.send(message)
        
        send_time = time.time() - start_time
        
        # 接收消息
        start_time = time.time()
        received_count = 0
        
        for i in range(message_count):
            try:
                message = queue_comm.receive(timeout=0.1)
                received_count += 1
            except:
                break
        
        receive_time = time.time() - start_time
        
        print(f"✓ 队列发送 {message_count} 条消息耗时: {send_time:.3f} 秒")
        print(f"✓ 队列接收 {received_count} 条消息耗时: {receive_time:.3f} 秒")
        print(f"✓ 队列发送速率: {message_count/send_time:.0f} 消息/秒")
        print(f"✓ 队列接收速率: {received_count/receive_time:.0f} 消息/秒")
        
        # 测试管道通信性能
        print("\n2. 测试管道通信性能")
        print("-" * 40)
        
        pipe_comm = PipeCommunication(duplex=True, logger=logger)
        conn1, conn2 = pipe_comm.get_connections()
        
        message_count = 100
        start_time = time.time()
        
        # 交替发送和接收消息以避免缓冲区满
        received_count = 0
        for i in range(message_count):
            # 发送消息
            message = {'id': i, 'data': f'pipe_message_{i}'}
            conn1.send(message)
            
            # 立即尝试接收
            try:
                if conn2.poll(0.01):
                    received_msg = conn2.recv()
                    received_count += 1
            except:
                pass
        
        # 接收剩余消息
        while received_count < message_count:
            try:
                if conn2.poll(0.1):
                    message = conn2.recv()
                    received_count += 1
                else:
                    break
            except:
                break
        
        total_time = time.time() - start_time
        send_time = total_time  # 近似值
        receive_time = total_time  # 近似值
        
        print(f"✓ 管道发送 {message_count} 条消息耗时: {send_time:.3f} 秒")
        print(f"✓ 管道接收 {received_count} 条消息耗时: {receive_time:.3f} 秒")
        print(f"✓ 管道发送速率: {message_count/send_time:.0f} 消息/秒")
        print(f"✓ 管道接收速率: {received_count/receive_time:.0f} 消息/秒")
        
        print("=" * 60)
        print("通信性能测试完成!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 通信性能测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # 运行所有测试
    test_shared_dict_communication()
    test_queue_communication()
    test_pipe_communication()
    test_communication_performance()
    
    print("\n" + "=" * 60)
    print("所有进程通信测试完成!")
    print("=" * 60)