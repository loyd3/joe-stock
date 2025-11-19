# 模块化开发指南

本文档说明如何在 joestock 项目中添加和管理新的功能模块。

## 模块架构概述

项目采用模块化架构，每个模块包含：
- **路由配置**：定义模块的所有路由
- **视图组件**：模块的页面组件
- **API 接口**：模块相关的 API 调用
- **菜单项**：在侧边栏显示的菜单项

## 现有模块

1. **股票数据模块** (`stock-data`)
   - 路径：`/stock-data`
   - 功能：股票数据查询、管理和技术指标分析

2. **AI分析模块** (`ai-analysis`)
   - 路径：`/ai-analysis`
   - 功能：基于大语言模型的智能股票分析

3. **系统管理模块** (`system-management`)
   - 路径：`/system`
   - 功能：系统设置、日志管理和系统监控

4. **用户模块** (`user`)
   - 路径：`/user`
   - 功能：用户信息和管理

## 如何添加新模块

### 步骤 1: 创建模块目录结构

在 `src/modules/` 下创建新模块目录：

```
src/modules/
  your-module/
    views/
      YourModuleIndex.vue
      YourModuleDetailView.vue
    api/
      index.ts  (可选)
```

### 步骤 2: 创建模块视图组件

在 `views/` 目录下创建模块的页面组件：

```vue
<template>
  <div class="your-module-view">
    <el-card shadow="always">
      <template #header>
        <div class="card-header">
          <i class="fa fa-icon"></i>
          <span>模块标题</span>
        </div>
      </template>
      <!-- 模块内容 -->
    </el-card>
  </div>
</template>

<script setup lang="ts">
// 模块逻辑
</script>

<style scoped>
/* 模块样式 */
</style>
```

### 步骤 3: 创建 API 模块（可选）

如果模块需要 API 调用，在 `src/api/modules/` 下创建：

```typescript
// src/api/modules/yourModule.ts
import http from '../http';

export interface YourModuleData {
  // 定义数据类型
}

export const fetchYourModuleData = async (): Promise<YourModuleData> => {
  const response = await http.get('/api/your-module/data');
  return response;
};
```

### 步骤 4: 在模块配置中注册

在 `src/config/modules.ts` 中添加模块配置：

```typescript
/**
 * 你的模块配置
 */
const yourModule: ModuleConfig = {
  id: 'your-module',
  name: '你的模块',
  icon: 'fa fa-icon',
  path: '/your-module',
  description: '模块描述',
  routes: [
    {
      path: '/your-module',
      name: 'your-module',
      component: () => import('@/modules/your-module/views/YourModuleIndex.vue'),
      meta: { title: '你的模块', icon: 'fa fa-icon' }
    },
    {
      path: '/your-module/detail',
      name: 'your-module-detail',
      component: () => import('@/modules/your-module/views/YourModuleDetailView.vue'),
      meta: { title: '模块详情' }
    }
  ],
  menuItems: [
    { path: '/your-module', name: '模块首页', icon: 'fa fa-icon', order: 1 },
    { path: '/your-module/detail', name: '模块详情', icon: 'fa fa-list', order: 2 }
  ],
  apiModule: 'yourModule' // 对应的 API 模块名称
};

// 将模块添加到 modules 数组中
export const modules: ModuleConfig[] = [
  stockDataModule,
  aiAnalysisModule,
  systemManagementModule,
  userModule,
  yourModule  // 添加新模块
];
```

### 步骤 5: 更新路由处理（如需要）

如果新模块的路由需要特殊处理，更新 `src/layouts/AppLayout.vue` 中的路径判断：

```typescript
if (path.startsWith('/your-module')) {
  router.push(path);
  return;
}
```

## 模块配置说明

### ModuleConfig 接口

```typescript
interface ModuleConfig {
  id: string;                    // 模块唯一标识
  name: string;                   // 模块显示名称
  icon: string;                   // 模块图标（FontAwesome 类名）
  path: string;                   // 模块基础路径
  description?: string;           // 模块描述
  routes: ModuleRoute[];         // 模块路由配置
  menuItems?: Array<{            // 菜单项配置
    path: string;
    name: string;
    icon: string;
    order?: number;
  }>;
  apiModule?: string;            // 对应的 API 模块名称
}
```

### ModuleRoute 接口

```typescript
interface ModuleRoute {
  path: string;                  // 路由路径
  name: string;                  // 路由名称（唯一）
  component: () => Promise<any>; // 组件懒加载函数
  meta?: {                       // 路由元信息
    title: string;
    icon?: string;
    requiresAuth?: boolean;
    [key: string]: any;
  };
  children?: ModuleRoute[];      // 子路由（支持嵌套）
}
```

## 动态注册模块

如果需要在运行时动态注册模块，可以使用 `registerModule` 函数：

```typescript
import { registerModule } from '@/config/modules';

registerModule({
  id: 'dynamic-module',
  name: '动态模块',
  // ... 其他配置
});
```

## 最佳实践

1. **模块独立性**：每个模块应该尽可能独立，减少与其他模块的耦合
2. **路径规范**：使用模块 ID 作为路径前缀，如 `/your-module/...`
3. **命名规范**：使用 kebab-case 命名模块 ID 和路径
4. **向后兼容**：添加新路由时，考虑保持旧路由的兼容性
5. **类型安全**：使用 TypeScript 定义模块的数据类型和接口

## 示例：添加一个"报表模块"

```typescript
// 1. 创建模块配置
const reportModule: ModuleConfig = {
  id: 'report',
  name: '报表中心',
  icon: 'fa fa-file-text',
  path: '/report',
  description: '数据报表生成和查看',
  routes: [
    {
      path: '/report',
      name: 'report',
      component: () => import('@/modules/report/views/ReportIndex.vue'),
      meta: { title: '报表中心' }
    },
    {
      path: '/report/generate',
      name: 'report-generate',
      component: () => import('@/modules/report/views/ReportGenerateView.vue'),
      meta: { title: '生成报表' }
    }
  ],
  menuItems: [
    { path: '/report', name: '报表中心', icon: 'fa fa-file-text', order: 1 },
    { path: '/report/generate', name: '生成报表', icon: 'fa fa-plus', order: 2 }
  ],
  apiModule: 'report'
};

// 2. 注册模块
export const modules: ModuleConfig[] = [
  // ... 现有模块
  reportModule
];
```

## 故障排查

1. **路由不生效**：检查路由路径是否正确，确保在 `generateAllRoutes()` 中被包含
2. **菜单不显示**：检查 `menuItems` 配置是否正确，确保 `mergeMenuSections` 能正确处理
3. **组件加载失败**：检查组件路径是否正确，确保使用懒加载语法
4. **类型错误**：确保所有接口和类型定义正确

## 相关文件

- `src/config/modules.ts` - 模块配置定义
- `src/router/modules.ts` - 路由生成器
- `src/utils/menu.ts` - 菜单工具函数
- `src/components/TheSidebar.vue` - 侧边栏组件

