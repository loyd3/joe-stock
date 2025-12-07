<template>
  <div class="breadcrumb-nav">
    <el-breadcrumb separator="/" class="breadcrumb-container">
      <el-breadcrumb-item
        v-for="(item, index) in breadcrumbItems"
        :key="index"
        :to="item.path"
        :class="{ 'is-last': index === breadcrumbItems.length - 1 }"
      >
        <i v-if="item.icon" :class="item.icon" class="breadcrumb-icon"></i>
        <span>{{ item.title }}</span>
      </el-breadcrumb-item>
    </el-breadcrumb>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { modules } from '@/config/modules';

interface BreadcrumbItem {
  title: string;
  path: string;
  icon?: string;
}

const route = useRoute();
const router = useRouter();

// 生成面包屑导航项
const breadcrumbItems = computed<BreadcrumbItem[]>(() => {
  const items: BreadcrumbItem[] = [];
  
  // 始终添加首页
  items.push({
    title: '控制台',
    path: '/dashboard',
    icon: 'fa fa-home'
  });
  
  // 如果当前就在首页，直接返回
  if (route.path === '/' || route.path === '/dashboard') {
    return items;
  }
  
  // 查找当前路由所属的模块
  const currentModule = (Array.isArray(modules) ? modules : []).find((module: any) => {
    return route.path.startsWith(module.path);
  });
  
  // 如果找到模块，添加模块级导航
  if (currentModule && route.path !== currentModule.path) {
    items.push({
      title: currentModule.name,
      path: currentModule.path,
      icon: currentModule.icon
    });
  }
  
  // 获取当前路由的标题
  const currentTitle = route.meta?.title as string;
  
  // 处理路径层级
  const pathSegments = route.path.split('/').filter(Boolean);
  const modulePathSegments = currentModule?.path.split('/').filter(Boolean) || [];
  
  // 如果路径层级大于模块路径层级，说明有子页面
  if (pathSegments.length > modulePathSegments.length) {
    // 尝试构建中间路径
    for (let i = modulePathSegments.length; i < pathSegments.length; i++) {
      const segmentPath = '/' + pathSegments.slice(0, i + 1).join('/');
      
      // 尝试解析这个路径
      try {
        const segmentRoute = router.resolve(segmentPath);
        
        // 如果这个路径有标题且不是当前路径，添加为中间层级
        if (segmentRoute.meta?.title && segmentPath !== route.path) {
          // 检查是否已经添加过（避免重复）
          const exists = items.some(item => item.path === segmentPath);
          if (!exists) {
            items.push({
              title: segmentRoute.meta.title as string,
              path: segmentPath,
              icon: segmentRoute.meta.icon as string
            });
          }
        }
      } catch (e) {
        // 路径解析失败，跳过
      }
    }
  }
  
  // 添加当前页面（如果标题存在且与最后一项不同）
  if (currentTitle) {
    const lastItem = items[items.length - 1];
    if (!lastItem || lastItem.title !== currentTitle) {
      items.push({
        title: currentTitle,
        path: route.path,
        icon: route.meta?.icon as string
      });
    }
  }
  
  return items;
});
</script>

<style scoped>
.breadcrumb-nav {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  padding: 12px 20px;
  margin-bottom: 0;
}

.breadcrumb-container {
  display: flex;
  align-items: center;
  font-size: 0.9rem;
}

.breadcrumb-container :deep(.el-breadcrumb__item) {
  display: flex;
  align-items: center;
  gap: 6px;
}

.breadcrumb-container :deep(.el-breadcrumb__inner) {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #606266;
  font-weight: 500;
  transition: color 0.3s ease;
}

.breadcrumb-container :deep(.el-breadcrumb__inner:hover) {
  color: #667eea;
}

.breadcrumb-container :deep(.el-breadcrumb__item.is-last .el-breadcrumb__inner) {
  color: #303133;
  font-weight: 600;
  cursor: default;
}

.breadcrumb-container :deep(.el-breadcrumb__item.is-last .el-breadcrumb__inner:hover) {
  color: #303133;
}

.breadcrumb-container :deep(.el-breadcrumb__separator) {
  color: #c0c4cc;
  margin: 0 8px;
  font-weight: normal;
}

.breadcrumb-icon {
  font-size: 0.85rem;
  color: inherit;
}

/* 响应式优化 */
@media (max-width: 768px) {
  .breadcrumb-nav {
    padding: 10px 15px;
  }
  
  .breadcrumb-container {
    font-size: 0.85rem;
  }
  
  .breadcrumb-container :deep(.el-breadcrumb__item span:not(.breadcrumb-icon)) {
    max-width: 100px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
</style>

