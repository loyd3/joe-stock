# 贡献指南

感谢您对 joestock 股票系统的关注！本文档将帮助您了解如何为项目做出贡献。

## 开发环境设置

1. **克隆项目**
   ```bash
   git clone https://github.com/myhhub/stock.git
   cd stock
   ```

2. **创建虚拟环境**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Linux/Mac
   source venv/bin/activate
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt  # 开发依赖
   ```

4. **配置环境变量**
   ```bash
   cp .env.example .env
   # 编辑 .env 文件，设置数据库等配置
   ```

5. **初始化数据库**
   ```bash
   cd joestock/job
   python init_job.py
   ```

## 代码规范

- 遵循 PEP 8 Python 代码规范
- 使用 4 个空格缩进
- 函数和类需要添加文档字符串
- 变量和函数名使用小写字母和下划线

## 添加新策略

1. 在 `joestock/core/strategy/` 目录下创建新的策略文件
2. 实现策略的 `check` 函数
3. 在 `joestock/core/tablestructure.py` 中注册策略
4. 更新 `README.md` 添加策略说明

## 提交代码

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 报告问题

请在 GitHub Issues 中报告问题，包括：
- 问题描述
- 复现步骤
- 预期行为
- 实际行为
- 环境信息（Python版本、操作系统等）

## 功能请求

欢迎提出新功能建议！请在 Issues 中详细描述：
- 功能用途
- 使用场景
- 可能的实现方式

