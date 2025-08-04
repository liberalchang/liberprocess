# -*- coding: utf-8 -*-
"""
liberprocess库的安装配置文件
"""

from setuptools import setup, find_packages
import os

# 读取README文件
def read_readme():
    """读取README文件内容"""
    readme_path = os.path.join(os.path.dirname(__file__), 'README.md')
    if os.path.exists(readme_path):
        with open(readme_path, 'r', encoding='utf-8') as f:
            return f.read()
    return '强大的Python进程管理库'

# 读取requirements文件
def read_requirements():
    """读取requirements文件内容"""
    requirements_path = os.path.join(os.path.dirname(__file__), 'requirements.txt')
    if os.path.exists(requirements_path):
        with open(requirements_path, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]
    return ['psutil>=5.8.0']

# 版本信息
__version__ = '1.0.0'

setup(
    name='liberprocess',
    version=__version__,
    author='liber',
    author_email='liberalcxl@gmail.com',
    description='强大的Python进程管理库',
    long_description=read_readme(),
    long_description_content_type='text/markdown',
    url='https://github.com/liberalchang/liberprocess',
    project_urls={
        'Bug Reports': 'https://github.com/liberalchang/liberprocess/issues',
        'Source': 'https://github.com/liberalchang/liberprocess',
        'Documentation': 'https://liberalchang.github.io/liberprocess/',
    },
    packages=find_packages(),
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Topic :: Software Development :: Libraries :: Python Modules',
        'Topic :: System :: Monitoring',
        'Topic :: System :: Systems Administration',
    ],
    python_requires='>=3.7',
    install_requires=read_requirements(),
    extras_require={
        'dev': [
            'pytest>=6.0',
            'pytest-cov>=2.0',
            'black>=21.0',
            'flake8>=3.8',
            'mypy>=0.800',
            'sphinx>=4.0',
            'sphinx-rtd-theme>=0.5',
        ],
        'test': [
            'pytest>=6.0',
            'pytest-cov>=2.0',
            'pytest-mock>=3.0',
        ],
        'docs': [
            'sphinx>=4.0',
            'sphinx-rtd-theme>=0.5',
            'myst-parser>=0.15',
        ],
        'msgpack': ['msgpack>=1.0.0'],
        'yaml': ['PyYAML>=5.4.0'],
    },
    entry_points={
        'console_scripts': [
            'liberprocess-info=liberprocess:get_system_info',
        ],
    },
    include_package_data=True,
    package_data={
        'liberprocess': [
            '*.md',
            'examples/*.py',
            'tests/*.py',
        ],
    },
    zip_safe=False,
    keywords=[
        'process',
        'multiprocessing',
        'monitoring',
        'management',
        'psutil',
        'communication',
        'ipc',
        'pool',
        'performance',
        'system',
    ],
    license='MIT',
    platforms=['any'],
)