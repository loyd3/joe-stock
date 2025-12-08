import http from '../http';
import type { MenuItem, MenuSection } from '@/types/menu';

export interface TableQueryParams {
  tableName: string;
  page: number;
  pageSize: number;
  sortBy?: string;
  sortDir?: 'asc' | 'desc';
  keyword?: string;
  date?: string;
  dateStart?: string;
  dateEnd?: string;
}

export interface TableQueryResult {
  columns: string[];
  columnNames: string[];
  rows: Record<string, unknown>[];
  total: number;
  page: number;
  pageSize: number;
}

let cachedSections: MenuSection[] | null = null;
let moduleMap: Record<string, MenuItem> = {};

const normalizeMenuItem = (raw: any): MenuItem => {
    // Accept both snake_case from backend and camelCase expected by frontend
    return {
      id: raw.id !== undefined ? raw.id : raw['id'] !== undefined ? raw['id'] : null,
      parentId: raw.parentId !== undefined ? raw.parentId : raw['parent_id'] !== undefined ? raw['parent_id'] : null,
      type: raw.type !== undefined ? raw.type : raw['type'] !== undefined ? raw['type'] : '其他',
      name: raw.name !== undefined ? raw.name : raw['name'] !== undefined ? raw['name'] : '',
      url: raw.url !== undefined ? raw.url : raw['url'] !== undefined ? raw['url'] : '',
      icon: raw.icon !== undefined ? raw.icon : raw['icon'] !== undefined ? raw['icon'] : '',
      tableName: raw.tableName !== undefined ? raw.tableName : raw['table_name'] !== undefined ? raw['table_name'] : undefined,
      spaPath: raw.spaPath !== undefined ? raw.spaPath : raw['spa_path'] !== undefined ? raw['spa_path'] : null,
      columns: raw.columns !== undefined ? raw.columns : raw['columns'] !== undefined ? raw['columns'] : [],
      columnNames: raw.columnNames !== undefined ? raw.columnNames : raw['column_names'] !== undefined ? raw['column_names'] : [],
      order: raw.order !== undefined ? raw.order : raw['order'] !== undefined ? raw['order'] : 0,
      orderBy: raw.orderBy !== undefined ? raw.orderBy : raw['order_by'] !== undefined ? raw['order_by'] : null,
      isRealtime: raw.isRealtime !== undefined ? raw.isRealtime : (raw['is_realtime'] !== undefined ? Boolean(raw['is_realtime']) : false),
      isEnabled: raw.isEnabled !== undefined ? raw.isEnabled : (raw['is_enabled'] !== undefined ? Boolean(raw['is_enabled']) : true),
      children: raw.children !== undefined ? raw.children : []
    } as MenuItem;
  };

const buildSections = (items: MenuItem[] | any[]): MenuSection[] => {
  moduleMap = {};
  const sections: MenuSection[] = [];
  const sectionMap = new Map<string, MenuSection>();
  
  // 递归处理菜单项，提取tableName映射
  const extractTableNames = (item: MenuItem) => {
    if (item.tableName) {
      moduleMap[item.tableName] = item;
    }
    if (item.children && item.children.length > 0) {
      item.children.forEach(child => extractTableNames(child));
    }
  };
  
  // 处理根节点（parentId为null或undefined）
  items.forEach((it: any) => {
    const item = normalizeMenuItem(it || {});
    
    // 提取所有tableName映射
    extractTableNames(item);
    
    // 只处理根节点（parentId为null或undefined）
    if (!item.parentId) {
      // 对于"主页面"类型的根节点，使用其名称作为分组名
      // 例如：type="主页面", name="AI分析" -> 分组名="AI分析"
      // 对于其他类型的根节点，使用type作为分组名
      const sectionType = item.type === '主页面' ? item.name : item.type;
      
      // 检查是否已存在该分组
      let target = sectionMap.get(sectionType);
      if (!target) {
        target = { 
          type: sectionType, 
          icon: item.icon || '', 
          items: [] 
        };
        sectionMap.set(sectionType, target);
        sections.push(target);
      }
      
      // 对于"主页面"类型，将其children（第二级菜单）添加到分组
      // 这样"AI分析"分组下直接显示"AI 智能分析"、"市场趋势分析"等第二级菜单（次页面）
      if (item.type === '主页面' && item.children && item.children.length > 0) {
        // 将第二级菜单项添加到分组（这些是次页面）
        // 注意：避免重复添加，使用id、spaPath或url作为唯一标识
        // 重要：第三级菜单（Tab）不应该在侧边栏显示，所以清除children
        const existingIds = new Set(target.items.map(i => i.id?.toString()).filter(Boolean));
        const existingPaths = new Set(target.items.map(i => i.spaPath || i.url).filter(Boolean));
        
        item.children.forEach((child: MenuItem) => {
          const childId = child.id?.toString();
          const childPath = child.spaPath || child.url;
          // 检查是否已存在（通过id或path）
          const exists = (childId && existingIds.has(childId)) || 
                        (childPath && existingPaths.has(childPath));
          if (!exists) {
            // 创建第二级菜单项的副本，但清除children（第三级Tab不在侧边栏显示）
            const secondLevelItem: MenuItem = {
              ...child,
              children: [] // 第三级菜单（Tab）不在侧边栏显示，只在页面内作为Tab
            };
            target.items.push(secondLevelItem);
            if (childId) existingIds.add(childId);
            if (childPath) existingPaths.add(childPath);
          }
        });
      } else if (item.type !== '主页面') {
        // 其他类型，添加根节点本身（避免重复）
        const existingIds = new Set(target.items.map(i => i.id?.toString()).filter(Boolean));
        const existingPaths = new Set(target.items.map(i => i.spaPath || i.url).filter(Boolean));
        const itemId = item.id?.toString();
        const itemPath = item.spaPath || item.url;
        const exists = (itemId && existingIds.has(itemId)) || 
                      (itemPath && existingPaths.has(itemPath));
        if (!exists) {
          target.items.push(item);
        }
      }
    }
  });
  
  return sections;
};

const getMenuItemsFromAPI = async (): Promise<MenuItem[]> => {
  try {
    const response = await http.get<{ status: string; data: MenuItem[] } | MenuItem[]>('/api/menu');
    const data = response.data;
    // data could be either:
    // 1) { status: 'success', data: [...] }
    // 2) [...] (direct array)
    if (!data) return [];

    if (Array.isArray(data)) {
      return data.map(normalizeMenuItem);
    }

    if (typeof data === 'object' && data?.status === 'success' && Array.isArray(data.data)) {
      return data.data.map(normalizeMenuItem);
    }

    // If the backend returned an object with a top-level 'data' that's not an array,
    // try to handle some common shapes (e.g., {menu_items: [...]})
    if (typeof data === 'object' && data?.data && Array.isArray((data as any).menu_items)) {
      return (data as any).menu_items.map(normalizeMenuItem);
    }

    // eslint-disable-next-line no-console
    console.warn('Menu API returned invalid data shape:', data);
    return [];
  } catch (error) {
    // 捕获所有可能的错误，确保不会影响应用运行
    // eslint-disable-next-line no-console
    console.warn('Error fetching menu items from API:', error instanceof Error ? error.message : String(error));
    return [];
  }
};

export const fetchTableData = async (params: TableQueryParams): Promise<TableQueryResult> => {
  const requestParams: any = {
    table_name: params.tableName,
    page: params.page,
    page_size: params.pageSize,
    sort_by: params.sortBy,
    sort_dir: params.sortDir
  };
  
  if (params.keyword && params.keyword !== '') {
    requestParams.keyword = params.keyword;
  }
  
  // 优先使用日期范围
  if (params.dateStart && params.dateEnd) {
    requestParams.date_start = params.dateStart;
    requestParams.date_end = params.dateEnd;
  } else if (params.date) {
    requestParams.date = params.date;
  }
  
  try {
    // 注意：http 拦截器已经返回了 response.data，所以 response 就是后端返回的数据
    const data = await http.get<{ status: string; message?: string; columns: string[]; columnNames: string[]; data: Record<string, unknown>[]; total: number; page: number; pageSize: number }>('/api/data/simple', {
      params: requestParams
    });

    // 调试：打印响应数据以便排查问题
    console.log('API响应数据:', {
      hasData: !!data,
      status: data?.status,
      hasColumns: Array.isArray(data?.columns),
      hasDataArray: Array.isArray(data?.data),
      total: data?.total,
      fullResponse: data
    });

    // 检查响应格式
    if (!data) {
      console.error('API响应为空');
      throw new Error('服务器返回空响应');
    }

    // 如果响应没有 status 字段，可能是直接返回了数据数组（向后兼容）
    if (!('status' in data)) {
      console.warn('API响应没有status字段，尝试向后兼容处理');
      // 向后兼容：如果响应是数组，直接返回
      if (Array.isArray(data)) {
        return {
          columns: [],
          columnNames: [],
          rows: data,
          total: data.length,
          page: params.page,
          pageSize: params.pageSize
        };
      }
      // 如果响应是对象但没有status，尝试提取数据
      if (typeof data === 'object' && 'data' in data) {
        return {
          columns: (data as any).columns ?? [],
          columnNames: (data as any).columnNames ?? [],
          rows: Array.isArray((data as any).data) ? (data as any).data : [],
          total: (data as any).total ?? 0,
          page: (data as any).page ?? params.page,
          pageSize: (data as any).pageSize ?? params.pageSize
        };
      }
    }

    if (data.status !== 'success') {
      console.error('API响应错误:', {
        status: data.status,
        message: data.message,
        fullResponse: data
      });
      throw new Error(data.message || '加载表数据失败');
    }

    return {
      columns: data.columns ?? [],
      columnNames: data.columnNames ?? [],
      rows: data.data ?? [],
      total: data.total ?? 0,
      page: data.page ?? params.page,
      pageSize: data.pageSize ?? params.pageSize
    };
  } catch (error: any) {
    console.error('fetchTableData 错误:', error);
    // 如果是网络错误或其他错误，重新抛出
    if (error.response) {
      // HTTP 错误响应
      const errorData = error.response.data;
      throw new Error(errorData?.message || `HTTP ${error.response.status}: ${error.response.statusText}`);
    }
    throw error;
  }
};

export const fetchMenuSections = async (): Promise<MenuSection[]> => {
  try {
    if (cachedSections) {
      return cachedSections;
    }
    const items = await getMenuItemsFromAPI();
    cachedSections = buildSections(items);
    return cachedSections;
  } catch (error) {
    // 捕获所有可能的错误，确保不会影响应用运行
    // eslint-disable-next-line no-console
    console.warn('Error fetching menu sections:', error instanceof Error ? error.message : String(error));
    return [];
  }
};

export const invalidateMenuCache = () => {
  cachedSections = null;
  moduleMap = {};
};

export const getModuleMeta = async (tableName: string): Promise<MenuItem | undefined> => {
  try {
    if (!moduleMap[tableName]) {
      await fetchMenuSections();
    }
    return moduleMap[tableName];
  } catch (error) {
    console.error('getModuleMeta 错误:', error);
    return undefined;
  }
};

/**
 * 获取某个次页面的所有Tab分页（第三级菜单）
 * @param parentName 次页面名称，如 '股票基本数据'
 * @returns Tab菜单项数组
 */
export const fetchTabsByParentName = async (parentName: string): Promise<MenuItem[]> => {
  try {
    const items = await getMenuItemsFromAPI();
    // 找到父菜单
    const parentItem = items.find(item => item.name === parentName && item.parentId != null);
    if (!parentItem || !parentItem.id) {
      return [];
    }
    // 找到所有子菜单（tab）
    const tabs = items.filter(item => item.parentId === parentItem.id);
    // 按order排序
    tabs.sort((a, b) => {
      const orderA = a.order ?? 0;
      const orderB = b.order ?? 0;
      if (orderA !== orderB) {
        return orderA - orderB;
      }
      return (a.id ?? 0) - (b.id ?? 0);
    });
    return tabs;
  } catch (error) {
    console.warn('Error fetching tabs:', error instanceof Error ? error.message : String(error));
    return [];
  }
};

export const executeDataFetch = async (): Promise<{ status: string; task_id: string; message: string }> => {
  const response = await http.post<{ status: string; task_id: string; message: string }>('/api/task/execute', {
    task_type: 'all'
  });
  return response.data;
};

export const fetchTaskStatus = async (taskId: string): Promise<any> => {
  const response = await http.get<any>('/api/task/status', {
    params: { task_id: taskId }
  });
  return response.data;
};

