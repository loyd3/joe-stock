/**
 * 菜单工具函数
 * 用于处理模块化菜单的生成和转换
 */

import type { MenuItem, MenuSection } from '@/types/menu';
import { modules, getAllModuleMenuItems } from '@/config/modules';

/**
 * 将平面菜单数据转换为树形结构
 * 支持三级菜单：主页面 -> 次页面 -> Tab分页
 * 确保同级菜单按order排序
 * 如果菜单项已经有children字段（后端已返回树形结构），则只进行排序
 */
function buildMenuTree(items: MenuItem[]): MenuItem[] {
  // 检查是否已经是树形结构（有children字段）
  const hasTreeStructure = items.some(item => item.children && item.children.length > 0);
  
  if (hasTreeStructure) {
    // 如果已经是树形结构，只需要排序
    const sortMenuItems = (menuItems: MenuItem[]): void => {
      menuItems.sort((a, b) => {
        const orderA = a.order ?? 0;
        const orderB = b.order ?? 0;
        if (orderA !== orderB) {
          return orderA - orderB;
        }
        // 如果order相同，按id排序
        const idA = a.id ?? 0;
        const idB = b.id ?? 0;
        return idA - idB;
      });
      
      // 递归排序子菜单
      menuItems.forEach(item => {
        if (item.children && item.children.length > 0) {
          sortMenuItems(item.children);
        }
      });
    };
    
    sortMenuItems(items);
    return items;
  }
  
  // 否则，从平面结构构建树形结构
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
      if (parent && parent.children) {
        parent.children.push(item);
      }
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

  // 递归排序所有层级的菜单，确保同级菜单按order排序
  const sortMenuItems = (menuItems: MenuItem[]): void => {
    menuItems.sort((a, b) => {
      const orderA = a.order ?? 0;
      const orderB = b.order ?? 0;
      if (orderA !== orderB) {
        return orderA - orderB;
      }
      // 如果order相同，按id排序
      const idA = a.id ?? 0;
      const idB = b.id ?? 0;
      return idA - idB;
    });
    
    // 递归排序子菜单
    menuItems.forEach(item => {
      if (item.children && item.children.length > 0) {
        sortMenuItems(item.children);
      }
    });
  };

  // 排序根菜单及其所有子菜单
  sortMenuItems(tree);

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
      })
      // 股票数据下不显示股票追踪
      .filter(item => {
        if (section.type === '股票数据') {
          const path = item.spaPath || item.url || '';
          return path !== '/stock-tracking' && item.name !== '股票追踪';
        }
        return true;
      });
    sectionMap.set(section.type, processedSection);
  });

  /**
   * 合并模块化菜单配置
   * 将前端模块配置中的菜单项合并到后端菜单中
   * 注意：如果后端已经返回了完整的菜单数据，前端配置主要用于向后兼容
   * 如果后端已经有该分组，就不再从前端配置创建新分组，避免重复
   */
  const moduleMenuItems = getAllModuleMenuItems();
  moduleMenuItems.forEach(moduleMenu => {
    const existingSection = sectionMap.get(moduleMenu.moduleName);
    if (existingSection) {
      // 如果已存在该类型的菜单，检查是否需要合并菜单项
      // 构建现有菜单项的路径集合（包括所有层级的菜单项）
      const existingPaths = new Set<string>();
      const collectPaths = (items: MenuItem[]) => {
        items.forEach(item => {
          const path = item.spaPath || item.url || item.id?.toString();
          if (path) existingPaths.add(path);
          if (item.children && item.children.length > 0) {
            collectPaths(item.children);
          }
        });
      };
      collectPaths(existingSection.items);
      
      // 只添加不存在的菜单项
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
            existingPaths.add(item.path);
          }
        });
    }
    // 如果后端没有该分组，且前端配置中有，才创建新分组（向后兼容）
    // 但为了保持一致性，如果后端已经有数据，就不创建前端配置的分组
    // 这样可以避免重复，因为后端数据是权威来源
  });

  // 将 Map 转换为数组
  sectionMap.forEach(section => {
    mergedSections.push(section);
  });

  /**
   * 过滤掉作为独立分组的菜单
   * 这些菜单项应该作为"股票数据"模块的子菜单，而不是独立分组
   * 同时过滤掉"主页面"类型的分组（因为buildSections已经将其按名称分组了）
   * 还要过滤掉可能重复的分组（如果后端返回了type="AI分析"的根节点，而buildSections已经创建了"AI分析"分组）
   */
  const filteredSections = mergedSections.filter(section => {
    // 过滤掉不应该作为独立分组的类型
    const excludedTypes = [
      '股票基本数据',
      '股票指标数据', 
      '股票K线形态', 
      '股票策略数据',
      '主页面'  // 过滤掉"主页面"分组（buildSections已经处理了）
    ];
    
    // 检查是否是重复的分组
    // 如果buildSections已经创建了某个分组（通过"主页面"类型的根节点），
    // 而后端又返回了同名的分组（type相同），则过滤掉后端的这个分组
    // 因为buildSections已经将"主页面"的children添加到了分组中
    if (excludedTypes.includes(section.type)) {
      return false;
    }
    
    return true;
  });
  
  // 去重：如果同一个分组名出现多次，只保留第一个
  const seenSectionTypes = new Set<string>();
  const uniqueSections: MenuSection[] = [];
  filteredSections.forEach(section => {
    if (!seenSectionTypes.has(section.type)) {
      seenSectionTypes.add(section.type);
      uniqueSections.push(section);
    } else {
      // 如果已存在同名分组，合并菜单项（避免重复）
      const existingSection = uniqueSections.find(s => s.type === section.type);
      if (existingSection) {
        const existingPaths = new Set<string>();
        const collectPaths = (items: MenuItem[]) => {
          items.forEach(item => {
            const path = item.spaPath || item.url || item.id?.toString();
            if (path) existingPaths.add(path);
            if (item.children && item.children.length > 0) {
              collectPaths(item.children);
            }
          });
        };
        collectPaths(existingSection.items);
        
        // 添加不存在的菜单项
        section.items.forEach(item => {
          const path = item.spaPath || item.url || item.id?.toString();
          if (path && !existingPaths.has(path)) {
            existingSection.items.push(item);
            existingPaths.add(path);
          }
        });
      }
    }
  });

  /**
   * 将每个section中的菜单项转换为树形结构
   * 注意：第三级菜单（Tab）不应该在侧边栏显示，所以需要清除所有children
   * 因为第三级菜单只在对应的第二级页面内作为Tab显示
   */
  uniqueSections.forEach(section => {
    // 确保每个section的items都是树形结构
    section.items = buildMenuTree(section.items);
    
    // 清除所有菜单项的children，因为第三级菜单（Tab）不在侧边栏显示
    // 第三级菜单只在对应的第二级页面内通过fetchTabsByParentName获取并作为Tab显示
    const removeThirdLevelChildren = (items: MenuItem[]): MenuItem[] => {
      return items.map(item => ({
        ...item,
        children: [] // 第三级菜单（Tab）不在侧边栏显示
      }));
    };
    section.items = removeThirdLevelChildren(section.items);
    
    // 去重：确保同一个菜单项不会重复出现
    const seenPaths = new Set<string>();
    const deduplicateItems = (items: MenuItem[]): MenuItem[] => {
      const result: MenuItem[] = [];
      items.forEach(item => {
        // 使用id、spaPath或url作为唯一标识
        const path = item.id?.toString() || item.spaPath || item.url || item.name;
        if (!seenPaths.has(path)) {
          seenPaths.add(path);
          result.push(item);
        }
      });
      return result;
    };
    section.items = deduplicateItems(section.items);
  });

  /**
   * 确保股票数据模块在第一个位置
   * 提升用户体验，将最常用的模块放在最前面
   */
  const stockDataIndex = uniqueSections.findIndex(s => s.type === '股票数据');
  if (stockDataIndex > 0) {
    const stockDataSection = uniqueSections.splice(stockDataIndex, 1)[0];
    uniqueSections.unshift(stockDataSection);
  }

  return uniqueSections;
}

/**
 * 根据路径获取模块信息
 */
export function getModuleInfoByPath(path: string) {
  return modules.find(m => path.startsWith(m.path));
}

