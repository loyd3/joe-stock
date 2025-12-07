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
      isEnabled: raw.isEnabled !== undefined ? raw.isEnabled : (raw['is_enabled'] !== undefined ? Boolean(raw['is_enabled']) : true)
    } as MenuItem;
  };

const buildSections = (items: MenuItem[] | any[]): MenuSection[] => {
  moduleMap = {};
  const sections: MenuSection[] = [];
  items.forEach((it: any) => {
    const item = normalizeMenuItem(it || {});
    if (item.tableName) {
      moduleMap[item.tableName] = item;
    }
    let target = sections.find(section => section.type === item.type);
    if (!target) {
      target = { type: item.type, icon: item.icon, items: [] };
      sections.push(target);
    }
    target.items.push(item);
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
  
  const response = await http.get<{ status: string; message?: string; columns: string[]; columnNames: string[]; data: Record<string, unknown>[]; total: number; page: number; pageSize: number }>('/api/data/simple', {
    params: requestParams
  });

  const data = response.data;

  if (!data || data.status !== 'success') {
    throw new Error(data?.message || '加载表数据失败');
  }

  return {
    columns: data.columns ?? [],
    columnNames: data.columnNames ?? [],
    rows: data.data ?? [],
    total: data.total ?? 0,
    page: data.page ?? params.page,
    pageSize: data.pageSize ?? params.pageSize
  };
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
  if (!moduleMap[tableName]) {
    await fetchMenuSections();
  }
  return moduleMap[tableName];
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

