import http from '../http';
import type { MenuItem, MenuSection } from '@/types/menu';
/**
 * 仪表盘/数据管理模块 API
 *
 * 本模块提供数据管理和菜单相关的所有API接口，包括：
 * - 数据表查询和管理
 * - 菜单配置获取
 * - 数据获取任务执行
 * - 任务状态监控
 *
 * 使用示例：
 * ```typescript
 * import { fetchTableData, fetchMenuSections, executeDataFetch } from '@/api/modules/dashboard';
 *
 * // 获取表数据
 * const data = await fetchTableData({ menuId: 1, page: 1, pageSize: 20 });
 *
 * // 获取菜单
 * const sections = await fetchMenuSections();
 *
 * // 执行数据获取任务
 * const task = await executeDataFetch({ date: '2024-01-15' });
 * ```
 */
export interface TableQueryParams {
  tableName?: string;  // 向后兼容，但优先使用 menuId
  menuId?: number;     // 优先使用菜单ID（更安全，不暴露表名）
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
let moduleMap: Record<string, MenuItem> = {};  // tableName -> MenuItem 映射（用于向后兼容查找）
let menuIdMap: Record<number, MenuItem> = {};  // menuId -> MenuItem 映射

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
  menuIdMap = {};
  const sections: MenuSection[] = [];
  const sectionMap = new Map<string, MenuSection>();

  // 递归处理菜单项，提取tableName映射和menuId映射
  const extractMappings = (item: MenuItem) => {
    // 注意：由于菜单API不再返回 tableName，这里无法建立 tableName 映射
    // 但我们可以建立 menuId 映射
    if (item.id) {
      menuIdMap[item.id] = item;
    }
    if (item.children && item.children.length > 0) {
      item.children.forEach(child => extractMappings(child));
    }
  };

  // 处理根节点（parentId为null或undefined）
  items.forEach((it: any) => {
    const item = normalizeMenuItem(it || {});

    // 提取所有映射
    extractMappings(item);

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
    page: params.page,
    page_size: params.pageSize,
    sort_by: params.sortBy,
    sort_dir: params.sortDir
  };

  // 强制使用 menuId（安全措施：不暴露表名）
  if (params.menuId) {
    requestParams.menu_id = params.menuId;
  } else {
    // 不再支持直接传递 tableName，必须使用 menuId
    throw new Error('menuId 参数不能为空。为了安全，此接口不再接受表名参数，请使用菜单ID来获取数据。');
  }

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
    const response = await http.get('/api/data/simple', {
      params: requestParams
    });

    // 检查响应格式
    if (!response) {
      console.error('API响应为空');
      throw new Error('服务器返回空响应');
    }

    // 处理不同的响应格式
    let data: any = response;

    // 如果响应是 AxiosResponse 对象，提取 data
    if (response && typeof response === 'object' && 'data' in response && !('status' in response)) {
      data = (response as any).data;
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

    // 确保 data.data 是数组
    const rows = Array.isArray(data.data) ? data.data : [];
    const columns = Array.isArray(data.columns) ? data.columns : [];
    const columnNames = Array.isArray(data.columnNames) ? data.columnNames : [];

    return {
      columns: columns,
      columnNames: columnNames,
      rows: rows,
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
 * 通过菜单ID获取菜单元数据
 * @param menuId 菜单ID
 * @returns 菜单项信息
 */
export const getModuleMetaByMenuId = async (menuId: number): Promise<MenuItem | undefined> => {
  try {
    // 先尝试从缓存中获取
    if (menuIdMap[menuId]) {
      return menuIdMap[menuId];
    }

    // 如果缓存中没有，重新加载菜单
    await fetchMenuSections();
    return menuIdMap[menuId];
  } catch (error) {
    console.error('getModuleMetaByMenuId 错误:', error);
    return undefined;
  }
};

// 注意：不再提供通过表名查找菜单ID的功能
// 为了安全，前端不应直接使用表名，必须使用菜单ID
// 如果需要在后端通过表名查找菜单ID，应在后端内部处理，不要暴露给前端

/**
 * 通过父菜单ID获取子菜单（tabs）
 * @param parentId 父菜单ID
 * @returns Tab菜单项数组
 */
export const fetchTabsByParentId = async (parentId: number | string): Promise<MenuItem[]> => {
  try {
    // 确保 parentId 是数字
    const parentIdNum = typeof parentId === 'string' ? parseInt(parentId, 10) : parentId;
    if (isNaN(parentIdNum)) {
      console.error(`fetchTabsByParentId: 无效的父菜单ID: ${parentId}`);
      return [];
    }

    const response = await http.get<{ status: string; data?: MenuItem[]; message?: string }>('/api/menu/tabs-by-parent-id', {
      params: { parent_id: parentIdNum }
    });

    if (response && typeof response === 'object' && 'status' in response) {
      if (response.status === 'success' && response.data && Array.isArray(response.data)) {
        return response.data.map(normalizeMenuItem);
      }
    }

    console.warn(`fetchTabsByParentId: 未找到父菜单ID ${parentIdNum} 对应的tabs`);
    return [];
  } catch (error) {
    console.error('fetchTabsByParentId 错误:', error);
    return [];
  }
};

/**
 * 获取某个次页面的所有Tab分页（第三级菜单）
 * @deprecated 使用 fetchTabsByParentId 替代
 * @param parentName 次页面名称，如 '股票基本数据'
 * @returns Tab菜单项数组
 */
export const fetchTabsByParentName = async (parentName: string): Promise<MenuItem[]> => {
  try {
    const items = await getMenuItemsFromAPI();
    // 找到父菜单
    const parentItem = items.find(item => item.name === parentName && item.parentId != null);
    if (!parentItem || parentItem.id === null || parentItem.id === undefined) {
      return [];
    }
    // 使用新的API通过父菜单ID获取tabs
    return await fetchTabsByParentId(Number(parentItem.id));
  } catch (error) {
    console.warn('Error fetching tabs:', error instanceof Error ? error.message : String(error));
    return [];
  }
};

/** 获取今天的日期字符串 YYYY-MM-DD */
export const getTodayDateString = (): string => {
  return new Date().toISOString().slice(0, 10);
};

export interface ExecuteDataFetchOptions {
  /** 单日，与 date_start/date_end 二选一；不传则默认今天 */
  date?: string;
  /** 日期范围起点，与 date_end 同时传入时按区间执行 */
  date_start?: string;
  /** 日期范围终点 */
  date_end?: string;
}

export const executeDataFetch = async (
  options?: ExecuteDataFetchOptions
): Promise<{ status: string; task_id?: string; message?: string; has_new_data?: boolean }> => {
  try {
    const body: Record<string, string> = {};
    if (options?.date_start != null && options?.date_end != null) {
      body.date_start = options.date_start;
      body.date_end = options.date_end;
    } else if (options?.date != null) {
      body.date = options.date;
    }
    // 调用封装 execute_daily_job.py 的专用接口；不传日期时脚本使用 get_trade_date_last()
    const response = await http.post<{ status: string; task_id?: string; message?: string; has_new_data?: boolean }>('/api/data/execute-daily-job', body);

    if (!response) {
      throw new Error('服务器返回空响应');
    }

    let data: any = response;
    if (response && typeof response === 'object' && 'data' in response) {
      data = (response as any).data;
    }

    const msg = typeof data?.message === 'string' ? data.message : '';
    let hasNewData: boolean | undefined = undefined;
    if (typeof data?.has_new_data === 'boolean') {
      hasNewData = data.has_new_data;
    } else if (data?.data && typeof data.data.has_new_data === 'boolean') {
      hasNewData = data.data.has_new_data;
    } else {
      const lowerMsg = String(msg).toLowerCase();
      const enHints = ['no new data', 'no data updates', 'up to date', 'already up to date'];
      const cnHints = ['没有新数据', '无新数据', '无需更新', '已是最新', '已经是最新'];
      if (enHints.some(s => lowerMsg.includes(s)) || cnHints.some(s => String(msg).includes(s))) {
        hasNewData = false;
      }
    }

    return {
      status: data?.status,
      task_id: data?.task_id,
      message: msg,
      has_new_data: hasNewData
    };
  } catch (error: any) {
    console.error('executeDataFetch 错误:', error);
    if (error.response) {
      const errorData = error.response.data || error.response;
      throw new Error(errorData?.message || `HTTP ${error.response.status}: ${error.response.statusText}`);
    }
    throw error;
  }
};

export const fetchTaskStatus = async (taskId: string): Promise<any> => {
  try {
    // 注意：HTTP响应拦截器已经将响应转换为response.data
    // 所以这里直接使用 response 即可
    const response = await http.get<any>('/api/task/status', {
      params: { task_id: taskId }
    });

    // 检查响应是否存在
    if (!response) {
      console.error('fetchTaskStatus: 响应为空');
      return null;
    }

    // 如果响应有 data 字段，返回 data；否则返回整个响应
    if (response && typeof response === 'object' && 'data' in response) {
      return response.data;
    }

    // 如果响应本身就是要返回的数据
    return response;
  } catch (error: any) {
    console.error('fetchTaskStatus 错误:', error);
    // 如果是网络错误或其他错误，返回一个错误状态对象
    if (error.response) {
      const errorData = error.response.data || error.response;
      return {
        status: 'failed',
        message: errorData?.message || `HTTP ${error.response.status}: ${error.response.statusText}`
      };
    }
    throw error;
  }
};

