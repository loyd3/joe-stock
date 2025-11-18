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

const buildSections = (items: MenuItem[]): MenuSection[] => {
  moduleMap = {};
  const sections: MenuSection[] = [];
  items.forEach(item => {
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
    const response = await http.get('/api/menu');
    if (response?.status === 'success' && Array.isArray(response.data)) {
      return response.data;
    }
    // eslint-disable-next-line no-console
    console.warn('Menu API returned invalid data:', response);
    return [];
  } catch (error) {
    // 捕获所有可能的错误，确保不会影响应用运行
    // eslint-disable-next-line no-console
    console.warn('Error fetching menu items from API:', error instanceof Error ? error.message : String(error));
    return [];
  }
};

export const fetchDashboardStats = async (): Promise<Record<string, string>> => {
  try {
    const data = await http.get('/api/database/info');
    if (data?.status === 'success') {
      return {
        tables: String(data.table_count ?? data.tableCount ?? '-'),
        strategies: '12+',
        indicators: '32'
      };
    }
  } catch (error) {
    console.warn('Failed to load stats', error);
  }
  return { tables: '-', strategies: '12+', indicators: '32' };
};

export const fetchTableData = async (params: TableQueryParams): Promise<TableQueryResult> => {
  const requestParams: any = {
    table_name: params.tableName,
    page: params.page,
    page_size: params.pageSize,
    sort_by: params.sortBy,
    sort_dir: params.sortDir
  };
  
  if (params.keyword) {
    requestParams.keyword = params.keyword;
  }
  
  // 优先使用日期范围
  if (params.dateStart && params.dateEnd) {
    requestParams.date_start = params.dateStart;
    requestParams.date_end = params.dateEnd;
  } else if (params.date) {
    requestParams.date = params.date;
  }
  
  const response = await http.get('/api/data/simple', {
    params: requestParams
  });

  if (!response || response.status !== 'success') {
    throw new Error(response?.message || '加载表数据失败');
  }

  return {
    columns: response.columns ?? [],
    columnNames: response.columnNames ?? [],
    rows: response.data ?? [],
    total: response.total ?? 0,
    page: response.page ?? params.page,
    pageSize: response.pageSize ?? params.pageSize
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

export const getModuleMeta = async (tableName: string): Promise<MenuItem | undefined> => {
  if (!moduleMap[tableName]) {
    await fetchMenuSections();
  }
  return moduleMap[tableName];
};

export const executeDataFetch = async (): Promise<{ status: string; task_id: string; message: string }> => {
  const response = await http.post('/api/task/execute', {
    task_type: 'all'
  });
  return response;
};

export const fetchTaskStatus = async (taskId: string): Promise<any> => {
  const response = await http.get('/api/task/status', {
    params: { task_id: taskId }
  });
  return response;
};

