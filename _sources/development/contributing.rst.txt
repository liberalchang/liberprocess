贡献指南
========

感谢您对 liberprocess 项目的关注！我们欢迎各种形式的贡献，包括但不限于：

* 报告 Bug
* 提出新功能建议
* 提交代码改进
* 完善文档
* 分享使用经验

开发环境设置
------------

1. **克隆仓库**::

    git clone https://github.com/liberalchang/liberprocess.git
    cd liberprocess

2. **创建虚拟环境**::

    python -m venv venv
    # Windows
    venv\Scripts\activate
    # Linux/macOS
    source venv/bin/activate

3. **安装依赖**::

    pip install -r requirements.txt
    pip install -e .

4. **运行测试**::

    python -m pytest testcase/

代码贡献流程
------------

1. **Fork 项目**
   
   在 GitHub 上 fork 本项目到您的账户下。

2. **创建功能分支**::

    git checkout -b feature/your-feature-name

3. **编写代码**
   
   * 遵循现有的代码风格
   * 添加必要的测试用例
   * 确保所有测试通过
   * 添加或更新相关文档

4. **提交更改**::

    git add .
    git commit -m "Add: 简洁描述您的更改"

5. **推送到您的 Fork**::

    git push origin feature/your-feature-name

6. **创建 Pull Request**
   
   在 GitHub 上创建 Pull Request，详细描述您的更改。

代码规范
--------

* **Python 代码风格**: 遵循 PEP 8 标准
* **注释**: 使用中文注释，清晰说明代码逻辑
* **文档字符串**: 使用中文编写，包含参数说明和返回值
* **测试**: 为新功能编写相应的测试用例

测试指南
--------

运行所有测试::

    python testcase/run_all_tests.py

运行特定测试::

    python -m pytest testcase/test_specific.py

测试覆盖率::

    python -m pytest --cov=liberprocess testcase/

文档贡献
--------

文档使用 Sphinx 构建，源文件位于 ``docs/`` 目录。

构建文档::

    cd docs
    sphinx-build -b html . _build/html

报告问题
--------

如果您发现 Bug 或有功能建议，请在 GitHub Issues 中报告：

1. 搜索现有 Issues，避免重复报告
2. 使用清晰的标题描述问题
3. 提供详细的重现步骤
4. 包含相关的错误信息和环境信息

代码审查
--------

所有 Pull Request 都会经过代码审查：

* 确保代码质量和一致性
* 验证功能正确性
* 检查测试覆盖率
* 确认文档完整性

发布流程
--------

项目维护者会定期发布新版本：

1. 更新版本号
2. 更新 CHANGELOG
3. 创建 Git 标签
4. 发布到 PyPI

联系方式
--------

* GitHub Issues: https://github.com/liberalchang/liberprocess/issues
* 项目主页: https://github.com/liberalchang/liberprocess

感谢您的贡献！