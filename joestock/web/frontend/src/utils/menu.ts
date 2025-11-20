/**
 * 菜单工具函数
 * 用于处理模块化菜单的生成和转换
 */

import type { MenuItem, MenuSection } from '@/types/menu';
import { modules, getAllModuleMenuItems } from '@/config/modules';

/**
 * 将后端菜单项转换为前端菜单格式
 * 同时合并模块化菜单配置
 */
export function mergeMenuSections(backendSections: MenuSection[]): MenuSection[] {
  const mergedSections: MenuSection[] = [];
  const sectionMap = new Map<string, MenuSection>();

  // 先处理后端返回的菜单项
  backendSections.forEach(section => {
    // 处理数据管理菜单项，将URL映射到正确的路径
    const processedSection = { ...section };
    processedSection.items = processedSection.items.map(item => {
      // 如果是从后端返回的数据管理菜单项，更新其spaPath
      if (item.name === '数据管理' && section.type === '系统管理') {
        return {
          ...item,
          spaPath: '/system/management',
          url: '/system/management'
        };
      }
      return item;
    });
    sectionMap.set(section.type, processedSection);
  });

  // 合并模块化菜单配置
  const moduleMenuItems = getAllModuleMenuItems();
  moduleMenuItems.forEach(moduleMenu => {
    const existingSection = sectionMap.get(moduleMenu.moduleName);
    if (existingSection) {
      // 如果已存在该类型的菜单，合并菜单项
      const existingPaths = new Set(existingSection.items.map(item => item.spaPath || item.url));
      moduleMenu.items.forEach(item => {
        if (!existingPaths.has(item.path)) {
          existingSection.items.push({
            type: moduleMenu.moduleName,
            name: item.name,
            url: item.path,
            icon: item.icon,
            spaPath: item.path
          });
        }
      });
      // 按 order 排序
      existingSection.items.sort((a, b) => {
        const aOrder = moduleMenu.items.find(mi => mi.path === (a.spaPath || a.url))?.order || 999;
        const bOrder = moduleMenu.items.find(mi => mi.path === (b.spaPath || b.url))?.order || 999;
        return aOrder - bOrder;
      });
    } else {
      // 如果不存在，创建新的菜单分组
      sectionMap.set(moduleMenu.moduleName, {
        type: moduleMenu.moduleName,
        icon: moduleMenu.moduleIcon,
        items: moduleMenu.items.map(item => ({
          type: moduleMenu.moduleName,
          name: item.name,
          url: item.path,
          icon: item.icon,
          spaPath: item.path
        }))
      });
    }
  });

  // 转换为数组
  sectionMap.forEach(section => {
    mergedSections.push(section);
  });

  // 过滤掉作为独立分组的菜单（股票基本数据、股票指标数据、股票K线形态、股票策略数据）
  // 但保留它们在"股票数据"模块下的菜单项
  const filteredSections = mergedSections.filter(section => {
    return section.type !== '股票基本数据' && 
           section.type !== '股票指标数据' && 
           section.type !== '股票K线形态' && 
           section.type !== '股票策略数据';
  });

  // 确保股票数据模块在第一个位置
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

