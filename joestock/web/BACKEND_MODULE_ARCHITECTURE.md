# 后端模块化架构设计文档

## 概述

本文档描述了 joestock 后端项目的模块化架构设计，实现了功能模块的清晰划分和可扩展性。

## 架构设计

### 1. 模块划分

后端被划分为以下四个核心模块：

#### 1.1 股票数据模块 (`stock-data`)
- **模块ID**: `stock-data`
- **路径前缀**: `/joestock`
- **功能**: 股票数据查询、管理和技术指标分析
- **主要路由**:
  - `/joestock/api_data` - 获取股票数据
  - `/joestock/api/data/simple` - 简化数据接口
  - `/joestock/data` - 数据表页面
  - `/joestock/data/indicators` - 技术指标
  - `/joestock/api/favorites` - 收藏功能
  - `/joestock/data/management` - 数据管理
  - `/joestock/api/database/info` - 数据库信息
  - `/joestock/api/task/*` - 任务管理
  - 等等...

#### 1.2 AI分析模块 (`ai-analysis`)
- **模块ID**: `ai-analysis`
- **路径前缀**: `/joestock/ai`
- **功能**: 基于大语言模型的智能股票分析和配置管理
- **主要路由**:
  - `/joestock/api/ai/analysis` - AI 分析
  - `/joestock/api/ai/save` - 保存分析结果
  - `/joestock/api/ai/status` - AI 状态
  - `/joestock/ai/config` - AI 配置页面
  - `/joestock/api/ai/config/*` - AI 配置 API

#### 1.3 系统管理模块 (`system-management`)
- **模块ID**: `system-management`
- **路径前缀**: `/joestock/system`
- **功能**: 系统设置、日志管理和系统监控
- **主要路由**:
  - `/joestock/api/system/settings` - 系统设置
  - `/joestock/api/system/logs` - 系统日志

#### 1.4 用户模块 (`user`)
- **模块ID**: `user`
- **路径前缀**: `/joestock/user`
- **功能**: 用户信息和管理
- **主要路由**:
  - `/joestock/api/user/profile` - 用户资料
  - `/joestock/api/user/favorites` - 用户收藏

## 核心文件结构

```
joestock/web/
├── modules/                    # 模块目录
│   ├── __init__.py
│   ├── base.py                # 模块基类和接口
│   ├── registry.py            # 模块注册表
│   ├── loader.py              # 模块加载器
│   ├── README.md              # 模块使用文档
│   ├── stock_data/            # 股票数据模块
│   │   ├── __init__.py
│   │   └── module.py
│   ├── ai_analysis/           # AI分析模块
│   │   ├── __init__.py
│   │   └── module.py
│   ├── system_management/     # 系统管理模块
│   │   ├── __init__.py
│   │   └── module.py
│   └── user/                  # 用户模块
│       ├── __init__.py
│       └── module.py
├── web_service.py             # Web 服务主文件（使用模块化路由）
├── base.py                    # 基础 Handler
└── [其他 handler 文件]        # 保持向后兼容
```

## 核心机制

### 1. 模块基类 (BaseModule)

所有模块继承自 `BaseModule` 基类：

```python
class BaseModule(ABC):
    def __init__(self, module_id, module_name, module_path):
        self.module_id = module_id
        self.module_name = module_name
        self.module_path = module_path
    
    @abstractmethod
    def get_routes(self) -> List[ModuleRoute]:
        """返回模块的所有路由"""
        pass
```

### 2. 模块注册表 (ModuleRegistry)

使用单例模式管理所有已注册的模块：

```python
from joestock.web.modules.registry import registry

# 注册模块
registry.register(MyModule())

# 获取所有路由
routes = registry.get_all_routes()
```

### 3. 模块加载器 (ModuleLoader)

自动加载并注册所有模块：

```python
from joestock.web.modules.loader import load_all_modules, get_all_routes

# 加载所有模块
load_all_modules()

# 获取所有路由
routes = get_all_routes()
```

### 4. 路由自动注册

在 `web_service.py` 中，路由通过模块系统自动注册：

```python
# 加载所有模块
load_all_modules()

# 从模块系统获取所有路由
module_routes = get_all_routes()
for route in module_routes:
    handlers.append((route.pattern, route.handler_class, route.kwargs))
```

## 添加新模块的流程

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
    # ... 现有模块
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

## 优势

1. **清晰的模块划分**: 每个功能模块独立管理
2. **易于扩展**: 添加新模块只需创建模块文件并注册
3. **统一管理**: 所有模块配置集中管理
4. **自动路由**: 路由自动注册，无需手动修改 `web_service.py`
5. **向后兼容**: 保持现有 handler 文件不变，平滑迁移

## 向后兼容

所有现有的 handler 文件都保持兼容：
- `dataTableHandler.py` - 仍然可用
- `dataIndicatorsHandler.py` - 仍然可用
- `dataManagementHandler.py` - 仍然可用
- `aiAnalysisHandler.py` - 仍然可用
- `aiConfigHandler.py` - 仍然可用

模块系统只是重新组织了路由注册方式，不影响现有代码的功能。

## 最佳实践

1. **模块独立性**: 每个模块应该尽可能独立，减少与其他模块的耦合
2. **路由命名**: 使用模块路径前缀，保持路由的一致性
3. **错误处理**: 在 Handler 中正确处理异常，返回统一的错误格式
4. **代码组织**: 可以将 Handler 放在模块目录下的 `handlers/` 子目录中（可选）

## 相关文档

- [模块使用指南](./modules/README.md) - 详细的模块开发指南
- [前端模块架构](../frontend/MODULE_ARCHITECTURE.md) - 前端模块化架构

