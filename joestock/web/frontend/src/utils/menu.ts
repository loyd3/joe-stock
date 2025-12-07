/**
 * 菜单工具函数
 * 用于处理模块化菜单的生成和转换
 */

import type { MenuItem, MenuSection } from '@/types/menu';
import { modules, getAllModuleMenuItems } from '@/config/modules';

/**
 * 将平面菜单数据转换为树形结构
 */
function buildMenuTree(items: MenuItem[]): MenuItem[] {
  const menuMap = new Map<number, MenuItem>();
  const tree: MenuItem[] = [];

  // 先将所有有有效id的菜单项放入映射表
  items.forEach(item => {
    if (item.id != null) {
      menuMap.set(item.id, { ...item, children: [] });
    }
  });

  // 构建树形结构
  menuMap.forEach(item => {
    if (item.parentId && menuMap.has(item.parentId)) {
      // 如果有父菜单且父菜单存在，则添加为子菜单
      const parent = menuMap.get(item.parentId);
      parent?.children?.push(item);
    } else {
      // 否则作为顶级菜单
      tree.push(item);
    }
  });

  // 添加没有有效id的菜单项作为顶级菜单
  items.forEach(item => {
    if (item.id == null) {
      tree.push({ ...item, children: [] });
    }
  });

  return tree;
}

/**
 * 将后端菜单项转换为前端菜单格式
 * 同时合并模块化菜单配置
 */
export function mergeMenuSections(backendSections: MenuSection[]): MenuSection[] {
  const mergedSections: MenuSection[] = [];
  const sectionMap = new Map<string, MenuSection>();

  /**
   * 处理后端返回的菜单项
   * 1. 更新数据管理菜单项的路径映射
   * 2. 过滤掉已隐藏的菜单项（数据管理、系统设置）
   */
  backendSections.forEach(section => {
    const processedSection = { ...section };
    processedSection.items = processedSection.items
      .map(item => {
        // 更新数据管理菜单项的路径映射（即使会被过滤，也先更新以保持一致性）
        if (item.name === '数据管理' && section.type === '系统管理') {
          return {
            ...item,
            spaPath: '/system/management',
            url: '/system/management'
          };
        }
        return item;
      })
      // 过滤掉已隐藏的菜单项
      .filter(item => {
        return item.name !== '数据管理' && item.name !== '系统设置';
      });
    sectionMap.set(section.type, processedSection);
  });

  /**
   * 合并模块化菜单配置
   * 将前端模块配置中的菜单项合并到后端菜单中
   */
  const moduleMenuItems = getAllModuleMenuItems();
  moduleMenuItems.forEach(moduleMenu => {
    const existingSection = sectionMap.get(moduleMenu.moduleName);
    if (existingSection) {
      // 如果已存在该类型的菜单，合并菜单项
      const existingPaths = new Set(existingSection.items.map(item => item.spaPath || item.url));
      moduleMenu.items
        // 过滤掉已隐藏的菜单项
        .filter(item => item.name !== '数据管理' && item.name !== '系统设置')
        .forEach(item => {
          if (!existingPaths.has(item.path)) {
            existingSection.items.push({
              id: undefined,
              parentId: null,
              children: [],
              type: moduleMenu.moduleName,
              name: item.name,
              url: item.path,
              icon: item.icon,
              spaPath: item.path
            });
          }
        });
    } else {
      // 如果不存在，创建新的菜单分组
      sectionMap.set(moduleMenu.moduleName, {
        type: moduleMenu.moduleName,
        icon: moduleMenu.moduleIcon,
        items: moduleMenu.items
        // 过滤掉已隐藏的菜单项
        .filter(item => item.name !== '数据管理' && item.name !== '系统设置')
        .map(item => ({
          id: undefined,
          parentId: null,
          children: [],
          type: moduleMenu.moduleName,
          name: item.name,
          url: item.path,
          icon: item.icon,
          spaPath: item.path
        }))
      });
    }
  });

  // 将 Map 转换为数组
  sectionMap.forEach(section => {
    mergedSections.push(section);
  });

  /**
   * 过滤掉作为独立分组的菜单
   * 这些菜单项应该作为"股票数据"模块的子菜单，而不是独立分组
   */
  const filteredSections = mergedSections.filter(section => {
    return section.type !== '股票基本数据' && 
           section.type !== '股票指标数据' && 
           section.type !== '股票K线形态' && 
           section.type !== '股票策略数据';
  });

  /**
   * 将每个section中的菜单项转换为树形结构
   */
  filteredSections.forEach(section => {
    section.items = buildMenuTree(section.items);
  });

  /**
   * 确保股票数据模块在第一个位置
   * 提升用户体验，将最常用的模块放在最前面
   */
  const stockDataIndex = filteredSections.findIndex(s => s.type === '股票数据');
  if (stockDataIndex > 0) {
    const stockDataSection = filteredSections.splice(stockDataIndex, 1)[0];
    filteredSections.unshift(stockDataSection);
  }

  return filteredSections;
}

/**
 * 根据路径获取模块信息
 */
export function getModuleInfoByPath(path: string) {
  return modules.find(m => path.startsWith(m.path));
}

