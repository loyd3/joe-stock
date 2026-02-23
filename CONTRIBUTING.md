# 贡献指南

感谢您对 joestock 项目的关注！我们欢迎各种形式的贡献。

## 如何贡献

### 报告问题

如果您发现了 bug 或有功能建议，请通过 [GitHub Issues](https://github.com/loyd3/joe-stock/issues) 提交。

提交问题时请包含：
- 问题的清晰描述
- 复现步骤
- 预期行为和实际行为
- 环境信息（操作系统、Python 版本等）
- 相关错误日志

### 提交代码

1. Fork 本仓库
2. 创建您的特性分支：`git checkout -b feature/amazing-feature`
3. 提交更改：`git commit -m 'feat: 添加某个特性'`
4. 推送到分支：`git push origin feature/amazing-feature`
5. 创建 Pull Request

### 提交信息规范

我们使用 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

- `feat:` 新功能
- `fix:` Bug 修复
- `docs:` 文档更新
- `style:` 代码格式（不影响功能）
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具相关

### 代码风格

- Python 代码遵循 PEP 8 规范
- 使用 4 空格缩进
- 最大行长度 100 字符
- Vue/JavaScript 使用 2 空格缩进

## 开发环境设置

```bash
# 1. 克隆仓库
git clone https://github.com/loyd3/joe-stock.git
cd joe-stock

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 运行测试
pytest
```

## 行为准则

参与本项目即表示您同意遵守我们的行为准则：
- 尊重所有参与者
- 接受建设性批评
- 关注最有益于社区的事情
- 对他人的同理心

## 许可证

通过贡献代码，您同意您的贡献将在 [Apache License 2.0](../LICENSE) 下发布。
