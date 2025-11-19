# 后端模块化架构

## 概述

后端采用模块化架构，将功能按模块划分，便于管理和扩展。

## 模块结构

```
modules/
├── __init__.py           # 模块包初始化
├── base.py              # 模块基类和接口
├── registry.py          # 模块注册表
├── loader.py            # 模块加载器
├── stock_data/         # 股票数据模块
│   ├── __init__.py
│   └── module.py
├── ai_analysis/         # AI分析模块
│   ├── __init__.py
│   └── module.py
├── system_management/   # 系统管理模块
│   ├── __init__.py
│   └── module.py
└── user/                # 用户模块
    ├── __init__.py
    └── module.py
```

## 核心组件

### 1. BaseModule (base.py)

所有模块的基类，定义了模块的基本接口：

```python
class BaseModule(ABC):
    def __init__(self, module_id, module_name, module_path):
        ...
    
    @abstractmethod
    def get_routes(self) -> List[ModuleRoute]:
        """返回模块的所有路由"""
        pass
```

### 2. ModuleRegistry (registry.py)

模块注册表，管理所有已注册的模块（单例模式）：

```python
from joestock.web.modules.registry import registry

# 注册模块
registry.register(MyModule())

# 获取所有路由
routes = registry.get_all_routes()
```

### 3. ModuleLoader (loader.py)

模块加载器，自动加载并注册所有模块：

```python
from joestock.web.modules.loader import load_all_modules, get_all_routes

# 加载所有模块
load_all_modules()

# 获取所有路由
routes = get_all_routes()
```

## 如何添加新模块

### 步骤 1: 创建模块目录

```bash
mkdir -p modules/your_module
```

### 步骤 2: 创建模块文件

创建 `modules/your_module/__init__.py`:

```python
from .module import YourModule

__all__ = ['YourModule']
```

创建 `modules/your_module/module.py`:

```python
#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

from typing import List
from ..base import BaseModule, ModuleRoute
import joestock.web.base as webBase
from tornado import gen
import tornado.escape


class YourHandler(webBase.BaseHandler):
    @gen.coroutine
    def get(self):
        self.write(tornado.escape.json_encode({
            'status': 'success',
            'data': {}
        }))


class YourModule(BaseModule):
    def __init__(self):
        super().__init__(
            module_id='your-module',
            module_name='你的模块',
            module_path='/joestock/your-module'
        )
    
    def get_routes(self) -> List[ModuleRoute]:
        return [
            ModuleRoute(r"/joestock/api/your-module/data", YourHandler),
        ]
```

### 步骤 3: 注册模块

在 `modules/loader.py` 中添加：

```python
from .your_module import YourModule

def load_all_modules():
    registry.register(StockDataModule())
    registry.register(AIAnalysisModule())
    registry.register(SystemManagementModule())
    registry.register(UserModule())
    registry.register(YourModule())  # 添加新模块
```

## 模块路由定义

使用 `ModuleRoute` 类定义路由：

```python
ModuleRoute(
    pattern=r"/joestock/api/your-module/data",  # 路由模式（正则表达式）
    handler_class=YourHandler,                   # Handler 类
    kwargs={}                                    # 可选：传递给 handler 的参数
)
```

## 现有模块

### 1. 股票数据模块 (stock-data)

- **模块ID**: `stock-data`
- **路径前缀**: `/joestock`
- **功能**: 股票数据查询、管理和技术指标分析
- **路由**:
  - `/joestock/api_data` - 获取股票数据
  - `/joestock/api/data/simple` - 简化数据接口
  - `/joestock/data` - 数据表页面
  - `/joestock/data/indicators` - 技术指标
  - `/joestock/api/favorites` - 收藏功能
  - `/joestock/data/management` - 数据管理
  - 等等...

### 2. AI分析模块 (ai-analysis)

- **模块ID**: `ai-analysis`
- **路径前缀**: `/joestock/ai`
- **功能**: AI 智能分析和配置管理
- **路由**:
  - `/joestock/api/ai/analysis` - AI 分析
  - `/joestock/api/ai/status` - AI 状态
  - `/joestock/api/ai/config/*` - AI 配置管理
  - 等等...

### 3. 系统管理模块 (system-management)

- **模块ID**: `system-management`
- **路径前缀**: `/joestock/system`
- **功能**: 系统设置和日志管理
- **路由**:
  - `/joestock/api/system/settings` - 系统设置
  - `/joestock/api/system/logs` - 系统日志

### 4. 用户模块 (user)

- **模块ID**: `user`
- **路径前缀**: `/joestock/user`
- **功能**: 用户信息和管理
- **路由**:
  - `/joestock/api/user/profile` - 用户资料
  - `/joestock/api/user/favorites` - 用户收藏

## 最佳实践

1. **模块独立性**: 每个模块应该尽可能独立，减少与其他模块的耦合
2. **路由命名**: 使用模块路径前缀，保持路由的一致性
3. **错误处理**: 在 Handler 中正确处理异常，返回统一的错误格式
4. **代码组织**: 将 Handler 放在模块目录下的 `handlers/` 子目录中（可选）

## 向后兼容

所有现有的路由都保持兼容，模块化重构不会影响现有功能。路由通过模块系统自动注册，无需修改 `web_service.py` 中的路由配置。

