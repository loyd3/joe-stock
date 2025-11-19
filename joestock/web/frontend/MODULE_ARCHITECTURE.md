# 模块化架构设计文档

## 概述

本文档描述了 joestock 前端项目的模块化架构设计，实现了功能模块的清晰划分和可扩展性。

## 架构设计

### 1. 模块划分

项目被划分为以下四个核心模块：

#### 1.1 股票数据模块 (`stock-data`)
- **路径前缀**: `/stock-data`
- **功能**: 股票数据查询、管理和技术指标分析
- **主要页面**:
  - `/stock-data` - 模块首页
  - `/stock-data/management` - 数据管理
  - `/stock-data/indicators` - 技术指标
  - `/stock-data/table/:tableName` - 数据表查看
- **API 模块**: `dashboard`

#### 1.2 AI分析模块 (`ai-analysis`)
- **路径前缀**: `/ai-analysis`
- **功能**: 基于大语言模型的智能股票分析
- **主要页面**:
  - `/ai-analysis` - AI 智能分析
  - `/ai-analysis/config` - AI 配置管理
- **API 模块**: `aiAnalysis`

#### 1.3 系统管理模块 (`system-management`)
- **路径前缀**: `/system`
- **功能**: 系统设置、日志管理和系统监控
- **主要页面**:
  - `/system` - 模块首页
  - `/system/settings` - 系统设置
  - `/system/logs` - 系统日志
- **API 模块**: `management`

#### 1.4 用户模块 (`user`)
- **路径前缀**: `/user`
- **功能**: 用户信息和管理
- **主要页面**:
  - `/user` - 用户中心
  - `/user/profile` - 个人资料
  - `/user/favorites` - 我的收藏
- **API 模块**: `user`

## 核心文件结构

```
src/
├── config/
│   ├── modules.ts              # 模块配置定义
│   └── MODULE_GUIDE.md        # 模块开发指南
├── router/
│   ├── index.ts               # 路由主文件
│   └── modules.ts             # 模块路由生成器
├── modules/                    # 模块目录
│   ├── stock-data/
│   │   └── views/
│   ├── ai-analysis/
│   │   └── views/
│   ├── system-management/
│   │   └── views/
│   └── user/
│       ├── views/
│       └── api/
├── api/
│   └── modules/               # API 模块
│       ├── dashboard.ts
│       ├── aiAnalysis.ts
│       ├── management.ts
│       └── user.ts
├── utils/
│   └── menu.ts               # 菜单工具函数
└── views/                    # 共享视图（向后兼容）
```

## 核心机制

### 1. 模块配置系统

所有模块配置集中在 `src/config/modules.ts` 中：

```typescript
interface ModuleConfig {
  id: string;              // 模块唯一标识
  name: string;            // 模块显示名称
  icon: string;            // 模块图标
  path: string;            // 模块基础路径
  routes: ModuleRoute[];   // 路由配置
  menuItems?: Array<...>;  // 菜单项配置
  apiModule?: string;      // API 模块名称
}
```

### 2. 路由自动生成

路由通过 `generateAllRoutes()` 函数自动生成，支持：
- 基础路由（dashboard, introduction 等）
- 模块路由（从模块配置自动生成）
- 404 路由

### 3. 菜单合并机制

菜单系统通过 `mergeMenuSections()` 函数：
- 合并后端返回的菜单项
- 合并前端模块配置的菜单项
- 自动去重和排序

### 4. 向后兼容

所有旧的路由路径都保持兼容：
- `/data/:tableName` → 仍然可用
- `/management` → 仍然可用
- `/ai-analysis` → 仍然可用
- `/favorites` → 仍然可用

同时提供新的模块化路径：
- `/stock-data/management`
- `/stock-data/indicators`
- `/ai-analysis/config`
- `/user/favorites`

## 添加新模块的流程

1. **创建模块目录结构**
   ```
   src/modules/your-module/
     views/
       YourModuleIndex.vue
     api/ (可选)
       index.ts
   ```

2. **创建视图组件**
   在 `views/` 目录下创建 Vue 组件

3. **创建 API 模块**（如需要）
   在 `src/api/modules/` 下创建 API 文件

4. **注册模块配置**
   在 `src/config/modules.ts` 中添加模块配置

5. **更新路由处理**（如需要）
   在 `AppLayout.vue` 中添加路径判断

详细步骤请参考 `src/config/MODULE_GUIDE.md`

## 优势

1. **清晰的模块划分**: 每个功能模块独立管理
2. **易于扩展**: 添加新模块只需配置，无需修改核心代码
3. **类型安全**: 使用 TypeScript 确保类型安全
4. **向后兼容**: 保持旧路由可用，平滑迁移
5. **统一管理**: 所有模块配置集中管理
6. **自动路由**: 路由自动生成，减少手动配置

## 使用示例

### 获取所有模块

```typescript
import { modules } from '@/config/modules';

modules.forEach(module => {
  console.log(module.name, module.path);
});
```

### 根据路径获取模块

```typescript
import { getModuleByPath } from '@/config/modules';

const module = getModuleByPath('/ai-analysis');
console.log(module?.name); // "AI分析"
```

### 动态注册模块

```typescript
import { registerModule } from '@/config/modules';

registerModule({
  id: 'new-module',
  name: '新模块',
  // ... 配置
});
```

## 注意事项

1. **路由名称唯一性**: 确保所有路由的 `name` 属性唯一
2. **路径冲突**: 避免不同模块使用相同的路径前缀
3. **懒加载**: 所有组件使用懒加载，提高首屏加载速度
4. **菜单合并**: 菜单项会自动合并，注意避免重复

## 未来改进

1. **权限控制**: 为模块添加权限控制机制
2. **模块依赖**: 支持模块间的依赖关系
3. **动态加载**: 支持模块的动态加载和卸载
4. **模块插件化**: 支持外部模块作为插件加载

## 相关文档

- [模块开发指南](./src/config/MODULE_GUIDE.md) - 详细的模块开发指南
- [路由配置](./src/router/modules.ts) - 路由生成器实现
- [菜单工具](./src/utils/menu.ts) - 菜单处理工具

