# Windows 控制台乱码问题解决方案

## 问题描述

在 Windows 控制台运行测试时，中文显示为乱码，例如：
```
°¢ÀïÇ§ÎÊÒý±¬ÏÂÔØÈÈ³± ×Ê½ðÓ¿ÈëAIÓ¦ÓÃ°å¿é
```

这是因为 Windows 控制台默认使用 GBK 编码，而 Python 输出的是 UTF-8 编码的中文。

## 解决方案

### 方法 1：使用批处理文件运行（推荐）

直接运行批处理文件，它会自动设置控制台编码：

```bash
run_test_china_news.bat
```

这个批处理文件会：
1. 设置控制台代码页为 UTF-8 (65001)
2. 设置环境变量 `PYTHONIOENCODING=utf-8`
3. 运行测试脚本

### 方法 2：手动设置控制台编码

在运行 Python 脚本之前，先设置控制台编码：

```cmd
chcp 65001
set PYTHONIOENCODING=utf-8
python test_china_news_utils.py
```

### 方法 3：使用 PowerShell

PowerShell 默认支持 UTF-8，可以直接运行：

```powershell
$env:PYTHONIOENCODING='utf-8'
python test_china_news_utils.py
```

### 方法 4：在代码中自动设置（已实现）

测试文件 `test_china_news_utils.py` 已经包含了自动编码设置代码：

1. 自动检测 Windows 系统
2. 设置 `sys.stdout` 和 `sys.stderr` 为 UTF-8 编码
3. 尝试设置控制台代码页为 UTF-8
4. 设置环境变量 `PYTHONIOENCODING`

如果仍然出现乱码，请使用**方法 1**（批处理文件）。

## 验证编码设置

运行测试后，如果看到正确的中文输出，说明编码设置成功：

```
测试 2: 财联社新闻获取 (股票代码: 000678)
  [OK] 调用成功
  新闻数量: 5 条
  
  完整新闻内容:
    1. 标题: 阿里千问引爆下载热潮 资金涌入AI应用板块
       来源: 财联社
       时间: 2024-01-15
```

## 常见问题

### Q: 为什么还是显示乱码？

A: 可能的原因：
1. 控制台字体不支持 UTF-8（需要设置为支持中文的字体，如 "新宋体" 或 "Consolas"）
2. 控制台代码页设置失败（需要管理员权限）
3. Python 版本过旧（建议使用 Python 3.7+）

### Q: 如何永久设置控制台编码？

A: 可以通过注册表或组策略设置，但最简单的方法是使用批处理文件。

### Q: 在其他脚本中如何避免乱码？

A: 可以在脚本开头添加相同的编码设置代码：

```python
import sys
import os
import io

if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    os.environ['PYTHONIOENCODING'] = 'utf-8'
```

## 技术细节

- Windows 控制台默认代码页：936 (GBK)
- UTF-8 代码页：65001
- Python 默认输出编码：跟随系统编码（Windows 上通常是 GBK）
- 解决方案：强制使用 UTF-8 编码

