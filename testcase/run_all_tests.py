#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试运行器

统一运行所有liberprocess测试用例，包括：
1. 进程创建测试
2. 进程通信测试
3. 进程管理测试
4. 进程监控测试
5. 高级功能测试
6. 数据处理测试
7. 综合集成测试
8. 性能基准测试
9. 错误处理测试
10. 兼容性测试

生成综合测试报告和统计信息。
"""

import os
import sys
import time
import json
import unittest
import subprocess
import threading
import multiprocessing
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional, Tuple

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from liberprocess import Logger


# ============================================================================
# 测试运行器数据结构
# ============================================================================

@dataclass
class TestModuleResult:
    """测试模块结果"""
    module_name: str
    file_path: str
    start_time: float
    end_time: float
    duration: float
    tests_run: int
    failures: int
    errors: int
    skipped: int
    success_rate: float
    output: str
    error_output: str
    return_code: int


@dataclass
class TestSuiteResult:
    """测试套件结果"""
    suite_name: str
    start_time: float
    end_time: float
    total_duration: float
    total_tests: int
    total_failures: int
    total_errors: int
    total_skipped: int
    overall_success_rate: float
    module_results: List[TestModuleResult]
    system_info: Dict[str, Any]
    environment_info: Dict[str, Any]


class TestRunner:
    """测试运行器类"""
    
    def __init__(self, logger=None):
        self.logger = logger or Logger(name="test_runner")
        self.test_modules = []
        self.results = []
        self.suite_result = None
        
        # 获取测试目录
        self.test_dir = Path(__file__).parent
        
        # 定义测试模块
        self.test_modules = [
            {
                'name': '进程创建测试',
                'file': 'test_process_creation.py',
                'description': '测试进程创建、启动和基本操作功能',
                'category': 'core'
            },
            {
                'name': '进程通信测试',
                'file': 'test_process_communication.py',
                'description': '测试进程间通信机制',
                'category': 'communication'
            },
            {
                'name': '进程管理测试',
                'file': 'test_process_management.py',
                'description': '测试进程生命周期管理功能',
                'category': 'management'
            },
            {
                'name': '进程监控测试',
                'file': 'test_process_monitoring.py',
                'description': '测试进程监控和性能收集功能',
                'category': 'monitoring'
            },
            {
                'name': '高级功能测试',
                'file': 'test_advanced_features.py',
                'description': '测试守护进程、锁机制、共享内存等高级功能',
                'category': 'advanced'
            },
            {
                'name': '数据处理测试',
                'file': 'test_data_processing.py',
                'description': '测试数据序列化、验证和处理功能',
                'category': 'data'
            },
            {
                'name': '综合集成测试',
                'file': 'test_comprehensive_integration.py',
                'description': '测试多组件协作和端到端工作流',
                'category': 'integration'
            },
            {
                'name': '性能基准测试',
                'file': 'test_performance_benchmark.py',
                'description': '测试性能表现和基准指标',
                'category': 'performance'
            },
            {
                'name': '错误处理测试',
                'file': 'test_error_handling.py',
                'description': '测试异常情况下的错误处理和恢复机制',
                'category': 'error_handling'
            },
            {
                'name': '兼容性测试',
                'file': 'test_compatibility.py',
                'description': '测试不同环境下的兼容性',
                'category': 'compatibility'
            }
        ]
    
    def get_system_info(self):
        """获取系统信息"""
        import platform
        
        system_info = {
            'python_version': platform.python_version(),
            'python_implementation': platform.python_implementation(),
            'operating_system': platform.system(),
            'os_release': platform.release(),
            'architecture': platform.machine(),
            'cpu_count': multiprocessing.cpu_count(),
            'multiprocessing_start_method': multiprocessing.get_start_method(),
            'available_start_methods': multiprocessing.get_all_start_methods()
        }
        
        try:
            import psutil
            memory = psutil.virtual_memory()
            system_info.update({
                'memory_total_gb': memory.total / (1024**3),
                'memory_available_gb': memory.available / (1024**3),
                'memory_percent': memory.percent
            })
        except ImportError:
            self.logger.warning("psutil不可用，无法获取内存信息")
        
        return system_info
    
    def get_environment_info(self):
        """获取环境信息"""
        env_info = {
            'python_path': sys.path,
            'working_directory': os.getcwd(),
            'test_directory': str(self.test_dir),
            'environment_variables': {
                key: value for key, value in os.environ.items()
                if key.startswith(('PYTHON', 'PATH', 'HOME', 'USER'))
            }
        }
        
        return env_info
    
    def run_test_module(self, module_info):
        """运行单个测试模块"""
        module_name = module_info['name']
        file_name = module_info['file']
        file_path = self.test_dir / file_name
        
        self.logger.info(f"开始运行测试模块: {module_name}")
        print(f"\n{'='*60}")
        print(f"运行测试模块: {module_name}")
        print(f"文件: {file_name}")
        print(f"描述: {module_info['description']}")
        print(f"{'='*60}")
        
        if not file_path.exists():
            self.logger.error(f"测试文件不存在: {file_path}")
            print(f"❌ 测试文件不存在: {file_path}")
            return TestModuleResult(
                module_name=module_name,
                file_path=str(file_path),
                start_time=time.time(),
                end_time=time.time(),
                duration=0,
                tests_run=0,
                failures=0,
                errors=1,
                skipped=0,
                success_rate=0.0,
                output="",
                error_output=f"测试文件不存在: {file_path}",
                return_code=-1
            )
        
        start_time = time.time()
        
        try:
            # 运行测试模块
            result = subprocess.run(
                [sys.executable, str(file_path)],
                cwd=str(self.test_dir),
                capture_output=True,
                text=True,
                timeout=300  # 5分钟超时
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            # 解析测试结果
            output = result.stdout
            error_output = result.stderr
            return_code = result.returncode
            
            # 尝试从输出中提取测试统计信息
            tests_run, failures, errors, skipped = self._parse_test_output(output)
            
            success_rate = 0.0
            if tests_run > 0:
                success_rate = ((tests_run - failures - errors) / tests_run) * 100
            
            # 显示结果
            if return_code == 0:
                print(f"✓ 测试模块完成 (耗时: {duration:.2f}s)")
                print(f"  运行: {tests_run}, 失败: {failures}, 错误: {errors}, 跳过: {skipped}")
                print(f"  成功率: {success_rate:.1f}%")
            else:
                print(f"❌ 测试模块失败 (耗时: {duration:.2f}s, 返回码: {return_code})")
                if error_output:
                    print(f"  错误输出: {error_output[:200]}..." if len(error_output) > 200 else f"  错误输出: {error_output}")
            
            self.logger.info(f"测试模块 {module_name} 完成: 成功率 {success_rate:.1f}%")
            
            return TestModuleResult(
                module_name=module_name,
                file_path=str(file_path),
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                tests_run=tests_run,
                failures=failures,
                errors=errors,
                skipped=skipped,
                success_rate=success_rate,
                output=output,
                error_output=error_output,
                return_code=return_code
            )
        
        except subprocess.TimeoutExpired:
            end_time = time.time()
            duration = end_time - start_time
            
            error_msg = f"测试模块 {module_name} 超时 (>{duration:.0f}s)"
            self.logger.error(error_msg)
            print(f"❌ {error_msg}")
            
            return TestModuleResult(
                module_name=module_name,
                file_path=str(file_path),
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                tests_run=0,
                failures=0,
                errors=1,
                skipped=0,
                success_rate=0.0,
                output="",
                error_output=error_msg,
                return_code=-2
            )
        
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            
            error_msg = f"运行测试模块 {module_name} 时发生异常: {e}"
            self.logger.error(error_msg)
            print(f"❌ {error_msg}")
            
            return TestModuleResult(
                module_name=module_name,
                file_path=str(file_path),
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                tests_run=0,
                failures=0,
                errors=1,
                skipped=0,
                success_rate=0.0,
                output="",
                error_output=error_msg,
                return_code=-3
            )
    
    def _parse_test_output(self, output):
        """解析测试输出，提取统计信息"""
        tests_run = 0
        failures = 0
        errors = 0
        skipped = 0
        
        # 尝试从unittest输出中解析
        lines = output.split('\n')
        for line in lines:
            line = line.strip()
            
            # unittest格式: "Ran X tests in Ys"
            if line.startswith('Ran ') and ' tests in ' in line:
                try:
                    tests_run = int(line.split()[1])
                except:
                    pass
            
            # unittest格式: "FAILED (failures=X, errors=Y)"
            elif line.startswith('FAILED ('):
                parts = line[8:-1].split(', ')  # 去掉"FAILED ("和")"
                for part in parts:
                    if '=' in part:
                        key, value = part.split('=', 1)
                        try:
                            count = int(value)
                            if key == 'failures':
                                failures = count
                            elif key == 'errors':
                                errors = count
                            elif key == 'skipped':
                                skipped = count
                        except:
                            pass
            
            # 自定义格式解析
            elif '总测试数:' in line:
                try:
                    tests_run = int(line.split(':')[1].strip())
                except:
                    pass
            elif '失败测试:' in line or '错误数量:' in line:
                try:
                    failures += int(line.split(':')[1].strip())
                except:
                    pass
        
        return tests_run, failures, errors, skipped
    
    def run_all_tests(self, categories=None, modules=None):
        """运行所有测试或指定的测试"""
        print("\n" + "=" * 80)
        print("liberprocess 测试套件")
        print("=" * 80)
        
        # 获取系统和环境信息
        system_info = self.get_system_info()
        environment_info = self.get_environment_info()
        
        print(f"\n系统信息:")
        print(f"  Python: {system_info['python_version']} ({system_info['python_implementation']})")
        print(f"  操作系统: {system_info['operating_system']} {system_info['os_release']}")
        print(f"  架构: {system_info['architecture']}")
        print(f"  CPU核心: {system_info['cpu_count']}")
        if 'memory_total_gb' in system_info:
            print(f"  内存: {system_info['memory_total_gb']:.1f} GB")
        print(f"  多进程方法: {system_info['multiprocessing_start_method']}")
        
        # 过滤要运行的测试模块
        modules_to_run = self.test_modules
        
        if categories:
            modules_to_run = [m for m in modules_to_run if m['category'] in categories]
        
        if modules:
            modules_to_run = [m for m in modules_to_run if m['file'] in modules]
        
        print(f"\n将运行 {len(modules_to_run)} 个测试模块:")
        for module in modules_to_run:
            print(f"  - {module['name']} ({module['category']})")
        
        # 开始运行测试
        suite_start_time = time.time()
        module_results = []
        
        for i, module_info in enumerate(modules_to_run, 1):
            print(f"\n[{i}/{len(modules_to_run)}] ", end="")
            result = self.run_test_module(module_info)
            module_results.append(result)
            
            # 简短的进度报告
            if result.return_code == 0:
                print(f"✓ {result.module_name} - 成功率: {result.success_rate:.1f}%")
            else:
                print(f"❌ {result.module_name} - 失败")
        
        suite_end_time = time.time()
        total_duration = suite_end_time - suite_start_time
        
        # 计算总体统计
        total_tests = sum(r.tests_run for r in module_results)
        total_failures = sum(r.failures for r in module_results)
        total_errors = sum(r.errors for r in module_results)
        total_skipped = sum(r.skipped for r in module_results)
        
        overall_success_rate = 0.0
        if total_tests > 0:
            overall_success_rate = ((total_tests - total_failures - total_errors) / total_tests) * 100
        
        # 创建测试套件结果
        self.suite_result = TestSuiteResult(
            suite_name="liberprocess 完整测试套件",
            start_time=suite_start_time,
            end_time=suite_end_time,
            total_duration=total_duration,
            total_tests=total_tests,
            total_failures=total_failures,
            total_errors=total_errors,
            total_skipped=total_skipped,
            overall_success_rate=overall_success_rate,
            module_results=module_results,
            system_info=system_info,
            environment_info=environment_info
        )
        
        # 显示总体结果
        self._display_summary()
        
        # 生成报告
        self._generate_reports()
        
        return self.suite_result
    
    def _display_summary(self):
        """显示测试摘要"""
        if not self.suite_result:
            return
        
        result = self.suite_result
        
        print("\n" + "=" * 80)
        print("测试套件摘要")
        print("=" * 80)
        
        print(f"总耗时: {result.total_duration:.2f}s")
        print(f"总测试数: {result.total_tests}")
        print(f"成功: {result.total_tests - result.total_failures - result.total_errors}")
        print(f"失败: {result.total_failures}")
        print(f"错误: {result.total_errors}")
        print(f"跳过: {result.total_skipped}")
        print(f"总体成功率: {result.overall_success_rate:.1f}%")
        
        # 按类别统计
        category_stats = {}
        for module_result in result.module_results:
            # 找到对应的模块信息
            module_info = next((m for m in self.test_modules if m['name'] == module_result.module_name), None)
            if module_info:
                category = module_info['category']
                if category not in category_stats:
                    category_stats[category] = {
                        'modules': 0,
                        'tests': 0,
                        'failures': 0,
                        'errors': 0,
                        'success_rate': 0.0
                    }
                
                stats = category_stats[category]
                stats['modules'] += 1
                stats['tests'] += module_result.tests_run
                stats['failures'] += module_result.failures
                stats['errors'] += module_result.errors
        
        # 计算各类别成功率
        for category, stats in category_stats.items():
            if stats['tests'] > 0:
                stats['success_rate'] = ((stats['tests'] - stats['failures'] - stats['errors']) / stats['tests']) * 100
        
        print("\n按类别统计:")
        print("-" * 60)
        for category, stats in category_stats.items():
            print(f"{category:15} | 模块: {stats['modules']:2} | 测试: {stats['tests']:3} | 成功率: {stats['success_rate']:5.1f}%")
        
        # 显示各模块详细结果
        print("\n各模块详细结果:")
        print("-" * 80)
        for module_result in result.module_results:
            status = "✓" if module_result.return_code == 0 else "❌"
            print(f"{status} {module_result.module_name:25} | "
                  f"测试: {module_result.tests_run:3} | "
                  f"失败: {module_result.failures:2} | "
                  f"错误: {module_result.errors:2} | "
                  f"成功率: {module_result.success_rate:5.1f}% | "
                  f"耗时: {module_result.duration:6.2f}s")
        
        # 总体评估
        print("\n" + "=" * 80)
        if result.overall_success_rate >= 95:
            print("🎉 优秀! 测试套件表现出色")
        elif result.overall_success_rate >= 85:
            print("✅ 良好! 测试套件表现良好")
        elif result.overall_success_rate >= 70:
            print("⚠️  一般! 测试套件需要改进")
        else:
            print("❌ 较差! 测试套件存在严重问题")
        
        print("=" * 80)
    
    def _generate_reports(self):
        """生成测试报告"""
        if not self.suite_result:
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 生成JSON报告
        json_report_file = f"test_report_{timestamp}.json"
        json_report = {
            'suite_result': asdict(self.suite_result),
            'generated_at': datetime.now().isoformat(),
            'generator': 'liberprocess test runner'
        }
        
        with open(json_report_file, 'w', encoding='utf-8') as f:
            json.dump(json_report, f, indent=2, ensure_ascii=False, default=str)
        
        # 生成HTML报告
        html_report_file = f"test_report_{timestamp}.html"
        self._generate_html_report(html_report_file)
        
        print(f"\n📊 测试报告已生成:")
        print(f"  JSON报告: {json_report_file}")
        print(f"  HTML报告: {html_report_file}")
    
    def _generate_html_report(self, filename):
        """生成HTML测试报告"""
        if not self.suite_result:
            return
        
        result = self.suite_result
        
        html_content = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>liberprocess 测试报告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ text-align: center; margin-bottom: 30px; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }}
        .summary-card {{ background: #f8f9fa; padding: 15px; border-radius: 6px; text-align: center; }}
        .summary-card h3 {{ margin: 0 0 10px 0; color: #333; }}
        .summary-card .value {{ font-size: 24px; font-weight: bold; color: #007bff; }}
        .success {{ color: #28a745; }}
        .warning {{ color: #ffc107; }}
        .danger {{ color: #dc3545; }}
        .modules-table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        .modules-table th, .modules-table td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        .modules-table th {{ background-color: #f8f9fa; font-weight: bold; }}
        .status-success {{ color: #28a745; font-weight: bold; }}
        .status-error {{ color: #dc3545; font-weight: bold; }}
        .progress-bar {{ width: 100%; height: 20px; background-color: #e9ecef; border-radius: 10px; overflow: hidden; }}
        .progress-fill {{ height: 100%; background-color: #28a745; transition: width 0.3s ease; }}
        .system-info {{ background: #f8f9fa; padding: 15px; border-radius: 6px; margin-top: 20px; }}
        .system-info h3 {{ margin-top: 0; }}
        .info-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 10px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>liberprocess 测试报告</h1>
            <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="summary">
            <div class="summary-card">
                <h3>总测试数</h3>
                <div class="value">{result.total_tests}</div>
            </div>
            <div class="summary-card">
                <h3>成功率</h3>
                <div class="value {'success' if result.overall_success_rate >= 85 else 'warning' if result.overall_success_rate >= 70 else 'danger'}">
                    {result.overall_success_rate:.1f}%
                </div>
            </div>
            <div class="summary-card">
                <h3>总耗时</h3>
                <div class="value">{result.total_duration:.2f}s</div>
            </div>
            <div class="summary-card">
                <h3>模块数</h3>
                <div class="value">{len(result.module_results)}</div>
            </div>
        </div>
        
        <div class="progress-bar">
            <div class="progress-fill" style="width: {result.overall_success_rate}%"></div>
        </div>
        
        <h2>测试模块详情</h2>
        <table class="modules-table">
            <thead>
                <tr>
                    <th>状态</th>
                    <th>模块名称</th>
                    <th>测试数</th>
                    <th>失败</th>
                    <th>错误</th>
                    <th>成功率</th>
                    <th>耗时</th>
                </tr>
            </thead>
            <tbody>
"""
        
        for module_result in result.module_results:
            status_class = "status-success" if module_result.return_code == 0 else "status-error"
            status_symbol = "✓" if module_result.return_code == 0 else "❌"
            
            html_content += f"""
                <tr>
                    <td class="{status_class}">{status_symbol}</td>
                    <td>{module_result.module_name}</td>
                    <td>{module_result.tests_run}</td>
                    <td>{module_result.failures}</td>
                    <td>{module_result.errors}</td>
                    <td>{module_result.success_rate:.1f}%</td>
                    <td>{module_result.duration:.2f}s</td>
                </tr>
"""
        
        html_content += f"""
            </tbody>
        </table>
        
        <div class="system-info">
            <h3>系统信息</h3>
            <div class="info-grid">
                <div><strong>Python版本:</strong> {result.system_info['python_version']}</div>
                <div><strong>Python实现:</strong> {result.system_info['python_implementation']}</div>
                <div><strong>操作系统:</strong> {result.system_info['operating_system']}</div>
                <div><strong>系统版本:</strong> {result.system_info['os_release']}</div>
                <div><strong>架构:</strong> {result.system_info['architecture']}</div>
                <div><strong>CPU核心:</strong> {result.system_info['cpu_count']}</div>
                <div><strong>多进程方法:</strong> {result.system_info['multiprocessing_start_method']}</div>
"""
        
        if 'memory_total_gb' in result.system_info:
            html_content += f"                <div><strong>内存:</strong> {result.system_info['memory_total_gb']:.1f} GB</div>\n"
        
        html_content += """
            </div>
        </div>
    </div>
</body>
</html>
"""
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_content)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='运行 liberprocess 测试套件')
    parser.add_argument('--categories', nargs='+', 
                       choices=['core', 'communication', 'management', 'monitoring', 
                               'advanced', 'data', 'integration', 'performance', 
                               'error_handling', 'compatibility'],
                       help='指定要运行的测试类别')
    parser.add_argument('--modules', nargs='+',
                       help='指定要运行的测试模块文件名')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='详细输出')
    
    args = parser.parse_args()
    
    # 创建测试运行器
    logger = Logger(name="test_runner", level="DEBUG" if args.verbose else "INFO")
    runner = TestRunner(logger)
    
    # 运行测试
    try:
        suite_result = runner.run_all_tests(
            categories=args.categories,
            modules=args.modules
        )
        
        # 根据结果设置退出码
        if suite_result.overall_success_rate >= 85:
            sys.exit(0)  # 成功
        elif suite_result.overall_success_rate >= 70:
            sys.exit(1)  # 警告
        else:
            sys.exit(2)  # 失败
    
    except KeyboardInterrupt:
        print("\n\n⚠️  测试被用户中断")
        sys.exit(130)
    
    except Exception as e:
        print(f"\n\n❌ 运行测试时发生异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(3)


if __name__ == "__main__":
    main()