安装指南
========

本指南将帮助您在不同的操作系统上安装 liberprocess 库。

系统要求
--------

- Python 3.7 或更高版本
- 支持的操作系统：Windows、Linux、macOS
- 推荐内存：至少 2GB RAM
- 磁盘空间：至少 100MB 可用空间

依赖库
------

liberprocess 依赖以下 Python 库：

- ``multiprocessing`` (Python 标准库)
- ``psutil`` >= 5.8.0
- ``pickle`` (Python 标准库)
- ``logging`` (Python 标准库)
- ``threading`` (Python 标准库)

使用 pip 安装
-------------

推荐使用 pip 安装 liberprocess：

.. code-block:: bash

   pip install liberprocess

如果您需要安装特定版本：

.. code-block:: bash

   pip install liberprocess==1.0.0

升级到最新版本：

.. code-block:: bash

   pip install --upgrade liberprocess

从源码安装
----------

如果您想从源码安装或参与开发，可以按照以下步骤：

1. 克隆仓库：

.. code-block:: bash

   git clone https://github.com/liberalchang/liberprocess.git
   cd liberprocess

2. 创建虚拟环境（推荐）：

.. code-block:: bash

   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/macOS
   source venv/bin/activate

3. 安装依赖：

.. code-block:: bash

   pip install -r requirements.txt

4. 安装 liberprocess：

.. code-block:: bash

   pip install -e .

验证安装
--------

安装完成后，您可以通过以下方式验证安装是否成功：

.. code-block:: python

   import liberprocess as lp
   print(f"liberprocess 版本: {lp.__version__}")
   
   # 测试基本功能
   manager = lp.ProcessManager()
   print("liberprocess 安装成功！")

如果没有错误信息，说明安装成功。

常见问题
--------

权限错误
~~~~~~~~

如果在安装过程中遇到权限错误，可以尝试：

.. code-block:: bash

   # 使用用户安装
   pip install --user liberprocess
   
   # 或者使用 sudo (Linux/macOS)
   sudo pip install liberprocess

psutil 安装失败
~~~~~~~~~~~~~~~

如果 psutil 安装失败，可能需要安装编译工具：

**Windows:**

安装 Microsoft Visual C++ Build Tools

**Linux:**

.. code-block:: bash

   # Ubuntu/Debian
   sudo apt-get install python3-dev
   
   # CentOS/RHEL
   sudo yum install python3-devel

**macOS:**

.. code-block:: bash

   xcode-select --install

网络问题
~~~~~~~~

如果遇到网络连接问题，可以使用国内镜像：

.. code-block:: bash

   pip install -i https://pypi.tuna.tsinghua.edu.cn/simple liberprocess

卸载
----

如果需要卸载 liberprocess：

.. code-block:: bash

   pip uninstall liberprocess

开发环境设置
------------

如果您计划参与 liberprocess 的开发，建议设置完整的开发环境：

1. 安装开发依赖：

.. code-block:: bash

   pip install -r requirements-dev.txt

2. 安装预提交钩子：

.. code-block:: bash

   pre-commit install

3. 运行测试：

.. code-block:: bash

   python -m pytest testcase/

4. 构建文档：

.. code-block:: bash

   cd docs
   make html

下一步
------

安装完成后，您可以：

- 阅读 :doc:`quickstart` 快速上手
- 查看 :doc:`tutorial` 详细教程
- 浏览 :doc:`examples` 示例代码
- 了解 :doc:`multiprocessing_psutil` 集成指南