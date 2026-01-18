/**
 * 模块配置系统
 * 用于定义和管理系统的各个功能模块
 */

export interface ModuleRoute {
  path: string;
  name: string;
  component: () => Promise<any>;
  meta?: {
    title: string;
    icon?: string;
    requiresAuth?: boolean;
    [key: string]: any;
  };
  children?: ModuleRoute[];
}

export interface ModuleConfig {
  id: string;
  name: string;
  icon: string;
  path: string; // 模块基础路径，如 '/stock-data', '/ai-analysis'
  description?: string;
  routes: ModuleRoute[];
  menuItems?: Array<{
    path: string;
    name: string;
    icon: string;
    order?: number;
  }>;
  apiModule?: string; // 对应的 API 模块名称
}

/**
 * 股票数据模块配置
 */
const stockDataModule: ModuleConfig = {
  id: 'stock-data',
  name: '股票数据',
  icon: 'fa fa-database',
  path: '/stock-data',
  description: '股票数据查询和管理',
  routes: [
    {
      path: '/stock-data',
      name: 'stock-data',
      component: () => import('@/modules/stock-data/views/StockDataIndex.vue'),
      meta: { title: '股票数据', icon: 'fa fa-database' }
    },
    // 保持向后兼容的路由
    {
      path: '/data/:tableName?',
      name: 'data-table',
      component: () => import('@/views/DataTableView.vue'),
      meta: { title: '数据表' }
    },
    {
      path: '/indicators',
      name: 'indicators',
      component: () => import('@/views/IndicatorsView.vue'),
      meta: { title: '技术指标' }
    },
    // 新的模块化路由
    {
      path: '/stock-data/basic',
      name: 'stock-data-basic',
      component: () => import('@/modules/stock-data/views/BasicDataView.vue'),
      meta: { title: '股票基本数据', icon: 'fa fa-book' }
    },
    {
      path: '/stock-data/indicator',
      name: 'stock-data-indicator',
      component: () => import('@/modules/stock-data/views/IndicatorDataView.vue'),
      meta: { title: '股票指标数据', icon: 'fa fa-list' }
    },
    {
      path: '/stock-data/kline',
      name: 'stock-data-kline',
      component: () => import('@/modules/stock-data/views/KlinePatternView.vue'),
      meta: { title: '股票K线形态', icon: 'fa fa-tag' }
    },
    {
      path: '/stock-data/strategy',
      name: 'stock-data-strategy',
      component: () => import('@/modules/stock-data/views/StrategyDataView.vue'),
      meta: { title: '股票策略数据', icon: 'fa fa-check-square-o' }
    },
    {
      path: '/stock-data/smart-selection',
      name: 'stock-data-smart-selection',
      component: () => import('@/modules/stock-data/views/SmartStockSelectionView.vue'),
      meta: { title: '智能选股', icon: 'fa fa-magic' }
    },
    {
      path: '/stock-data/recommendation-history',
      name: 'stock-data-recommendation-history',
      component: () => import('@/modules/stock-data/views/RecommendationHistoryView.vue'),
      meta: { title: '推荐记录', icon: 'fa fa-history' }
    },
    {
      path: '/stock-data/detail/:code',
      name: 'stock-data-detail',
      component: () => import('@/modules/stock-data/views/StockDetailView.vue'),
      meta: { title: '股票详情', icon: 'fa fa-info-circle' }
    },
    {
      path: '/stock-data/table/:tableName?',
      name: 'stock-data-table',
      component: () => import('@/views/DataTableView.vue'),
      meta: { title: '数据表' }
    },
    {
      path: '/stock-data/indicators',
      name: 'stock-data-indicators',
      component: () => import('@/views/IndicatorsView.vue'),
      meta: { title: '技术指标' }
    },
    // {
    //   path: '/stock-data/integration',
    //   name: 'stock-data-integration',
    //   component: () => import('@/modules/stock-data/views/StockDataIntegrationView.vue'),
    //   meta: { title: '数据整合', icon: 'fa fa-puzzle-piece' }
    // }
  ],
  menuItems: [
    { path: '/stock-data/basic', name: '股票基本数据', icon: 'fa fa-book', order: 1 },
    { path: '/stock-data/indicator', name: '股票指标数据', icon: 'fa fa-list', order: 2 },
    { path: '/stock-data/kline', name: '股票K线形态', icon: 'fa fa-tag', order: 3 },
    { path: '/stock-data/strategy', name: '股票策略数据', icon: 'fa fa-check-square-o', order: 4 },
    { path: '/stock-data/smart-selection', name: '智能选股', icon: 'fa fa-magic', order: 5 },
    { path: '/stock-data/recommendation-history', name: '推荐记录', icon: 'fa fa-history', order: 6 },
    // { path: '/stock-data/integration', name: '数据整合', icon: 'fa fa-puzzle-piece', order: 7 }
  ],
  apiModule: 'dashboard'
};

/**
 * AI分析模块配置
 */
const aiAnalysisModule: ModuleConfig = {
  id: 'ai-analysis',
  name: 'AI分析',
  icon: 'fa fa-magic',
  path: '/ai-analysis',
  description: '基于大语言模型的智能股票分析',
  routes: [
    {
      path: '/ai-analysis',
      name: 'ai-analysis',
      component: () => import('@/views/AIAnalysisView.vue'),
      meta: { title: 'AI 智能分析', icon: 'fa fa-magic' }
    },
    {
      path: '/ai-analysis/strategy-screening',
      name: 'strategy-screening',
      component: () => import('@/views/StrategyScreeningView.vue'),
      meta: { title: '策略筛选分析', icon: 'fa fa-filter' }
    },
    {
      path: '/ai-analysis/stock-list',
      name: 'ai-analysis-stock-list',
      component: () => import('@/views/AIAnalysisStockListView.vue'),
      meta: { title: 'AI 分析记录', icon: 'fa fa-list' }
    },
    {
      path: '/ai-analysis/market-trend',
      name: 'market-trend-analysis',
      component: () => import('@/views/MarketTrendAnalysisView.vue'),
      meta: { title: '市场趋势分析', icon: 'fa fa-line-chart' }
    },
    // 保持向后兼容的路由
    {
      path: '/ai-config',
      name: 'ai-config',
      component: () => import('@/views/AIConfigView.vue'),
      meta: { title: 'AI 配置管理', icon: 'fa fa-cog' }
    },
    // 新的模块化路由
    {
      path: '/ai-analysis/config',
      name: 'ai-analysis-config',
      component: () => import('@/views/AIConfigView.vue'),
      meta: { 
        title: 'AI 配置管理', 
        icon: 'fa fa-cog',
        requiresAuth: true,
        permission: 'config:view'
      }
    }
  ],
  menuItems: [
    { path: '/ai-analysis', name: 'AI 智能分析', icon: 'fa fa-magic', order: 1 },
    { path: '/ai-analysis/market-trend', name: '市场趋势分析', icon: 'fa fa-line-chart', order: 2 },
    { path: '/ai-analysis/strategy-screening', name: '策略筛选分析', icon: 'fa fa-filter', order: 3 },
    { path: '/ai-analysis/stock-list', name: 'AI 分析记录', icon: 'fa fa-list', order: 4 },
    { path: '/ai-config', name: 'AI 配置管理', icon: 'fa fa-cog', order: 5 }
  ],
  apiModule: 'aiAnalysis'
};

/**
 * 热点一览模块配置
 */
const hotspotModule: ModuleConfig = {
  id: 'hotspot',
  name: '热点一览',
  icon: 'fa fa-fire',
  path: '/hotspot',
  description: '实时追踪全网热点新闻',
  routes: [
    {
      path: '/hotspot',
      name: 'hotspot-overview',
      component: () => import('@/views/HotspotOverviewView.vue'),
      meta: { title: '热点一览', icon: 'fa fa-fire' }
    }
  ],
  menuItems: [
    { path: '/hotspot', name: '热点新闻', icon: 'fa fa-fire', order: 1 }
  ],
  apiModule: 'hotspot'
};

/**
 * 系统管理模块配置
 */
const systemManagementModule: ModuleConfig = {
  id: 'system-management',
  name: '系统管理',
  icon: 'fa fa-cogs',
  path: '/system',
  description: '系统设置和管理',
  routes: [
    {
      path: '/system',
      name: 'system-management',
      component: () => import('@/modules/system-management/views/SystemManagementIndex.vue'),
      meta: { title: '系统管理', icon: 'fa fa-cogs' }
    },
    // 隐藏系统设置页面
    // {
    //   path: '/system/settings',
    //   name: 'system-settings',
    //   component: () => import('@/modules/system-management/views/SystemSettingsView.vue'),
    //   meta: { 
    //     title: '系统设置',
    //     requiresAuth: true,
    //     permission: 'config:view',
    //     requireAdmin: true
    //   }
    // },
    {
      path: '/system/logs',
      name: 'system-logs',
      component: () => import('@/modules/system-management/views/SystemLogsView.vue'),
      meta: { 
        title: '系统日志',
        requiresAuth: true,
        requireAdmin: true
      }
    },
    {
      path: '/system/menu',
      name: 'system-menu',
      component: () => import('@/modules/system-management/views/MenuManagementView.vue'),
      meta: {
        title: '菜单管理',
        requiresAuth: true,
        requireAdmin: true
      }
    },
    /**
     * 数据管理页面路由（已隐藏）
     * 如需恢复，取消以下注释即可
     */
    // {
    //   path: '/system/management',
    //   name: 'system-management-data',
    //   component: () => import('@/views/DataManagementView.vue'),
    //   meta: { 
    //     title: '数据管理', 
    //     icon: 'fa fa-cog',
    //     requiresAuth: true,
    //     permission: 'data:view'
    //   }
    // }
  ],
  menuItems: [
    /**
     * 数据管理和系统设置菜单项（已隐藏）
     * 如需恢复，取消以下注释即可
     */
    // { path: '/system/management', name: '数据管理', icon: 'fa fa-cog', order: 1 },
    { path: '/system/menu', name: '菜单管理', icon: 'fa fa-cog', order: 1 },
    { path: '/system/logs', name: '系统日志', icon: 'fa fa-file-text', order: 2 }
  ],
  apiModule: 'management'
};

/**
 * 用户模块配置
 */
const userModule: ModuleConfig = {
  id: 'user',
  name: '用户中心',
  icon: 'fa fa-user',
  path: '/user',
  description: '用户信息和管理',
  routes: [
    {
      path: '/user',
      name: 'user-center',
      component: () => import('@/modules/user/views/UserCenterView.vue'),
      meta: { title: '用户中心', icon: 'fa fa-user' }
    },
    {
      path: '/user/profile',
      name: 'user-profile',
      component: () => import('@/modules/user/views/UserProfileView.vue'),
      meta: { title: '个人资料' }
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { 
        title: '登录', 
        requiresAuth: false // 登录页面不需要登录
      }
    },
    {
      path: '/user/account-settings',
      name: 'account-settings',
      component: () => import('@/views/AccountSettingsView.vue'),
      meta: { 
        title: '个人资料', 
        icon: 'fa fa-user',
        requiresAuth: true
      }
    },
    // 保持向后兼容的路由
    {
      path: '/favorites',
      name: 'favorites',
      component: () => import('@/views/FavoritesView.vue'),
      meta: { title: '我的收藏' }
    },
    // 新的模块化路由
    {
      path: '/user/favorites',
      name: 'user-favorites',
      component: () => import('@/views/FavoritesView.vue'),
      meta: { title: '我的收藏' }
    }
  ],
  menuItems: [
    { path: '/user/account-settings', name: '个人资料', icon: 'fa fa-user', order: 1 },
    { path: '/favorites', name: '我的收藏', icon: 'fa fa-star', order: 2 }
  ],
  apiModule: 'user'
};

/**
 * 交易模块配置
 */
const tradeModule: ModuleConfig = {
  id: 'trade',
  name: '自动交易',
  icon: 'fa fa-line-chart',
  path: '/trade',
  description: '基于策略选股的自动交易系统',
  routes: [
    {
      path: '/trade',
      name: 'auto-trade',
      component: () => import('@/modules/trade/views/AutoTradeView.vue'),
      meta: {
        title: '自动交易',
        icon: 'fa fa-line-chart',
        requiresAuth: true,
        requireAdmin: false
      }
    }
  ],
  menuItems: [
    { path: '/trade', name: '自动交易', icon: 'fa fa-line-chart', order: 1 }
  ],
  apiModule: 'trade'
};

/**
 * 数据研究（父模块）配置，包含公司档案子菜单
 */
const dataResearchModule: ModuleConfig = {
  id: 'data-research',
  name: '数据研究',
  icon: 'fa fa-database',
  path: '/data-research',
  description: '数据驱动的研究与工具集合（公司档案、智能分析等）',
  routes: [
    {
      path: '/data-research',
      name: 'data-research',
      component: () => import('@/views/CompanyProfileView.vue'),
      meta: { title: '数据研究', icon: 'fa fa-database', requiresAuth: true }
    },
    {
      path: '/company-profile',
      name: 'company-profile',
      component: () => import('@/views/CompanyProfileView.vue'),
      meta: { title: '公司档案', icon: 'fa fa-folder-open', requiresAuth: true }
    },
    {
      path: '/stock-tracking',
      name: 'stock-tracking',
      component: () => import('@/views/StockTrackingView.vue'),
      meta: { title: '股票追踪', icon: 'fa fa-eye', requiresAuth: true }
    }
  ],
  menuItems: [
    { path: '/data-research', name: '数据研究', icon: 'fa fa-database', order: 1 },
    { parentName: '数据研究', parentPath: '/data-research', path: '/company-profile', name: '公司档案', icon: 'fa fa-folder-open', order: 1 },
    { parentName: '数据研究', parentPath: '/data-research', path: '/stock-tracking', name: '股票追踪', icon: 'fa fa-eye', order: 2 }
  ],
  apiModule: 'company-profile'
};

/**
 * 所有模块配置
 */
export const modules: ModuleConfig[] = [
  stockDataModule,
  aiAnalysisModule,
  hotspotModule,
  systemManagementModule,
  userModule,
  tradeModule,
  dataResearchModule
];

/**
 * 根据模块 ID 获取模块配置
 */
export function getModuleById(id: string): ModuleConfig | undefined {
  return modules.find(m => m.id === id);
}

/**
 * 根据路径获取模块配置
 */
export function getModuleByPath(path: string): ModuleConfig | undefined {
  return modules.find(m => path.startsWith(m.path));
}

/**
 * 获取所有模块的路由配置（扁平化）
 */
export function getAllModuleRoutes(): ModuleRoute[] {
  return modules.flatMap(module => module.routes);
}

/**
 * 获取所有模块的菜单项
 */
export function getAllModuleMenuItems(): Array<{
  moduleId: string;
  moduleName: string;
  moduleIcon: string;
  items: Array<{
    path: string;
    name: string;
    icon: string;
    order?: number;
  }>;
}> {
  return modules
    .filter(module => module.menuItems && module.menuItems.length > 0)
    .map(module => ({
      moduleId: module.id,
      moduleName: module.name,
      moduleIcon: module.icon,
      items: module.menuItems!
    }));
}

/**
 * 注册新模块
 * 方便后续添加新模块
 */
export function registerModule(module: ModuleConfig): void {
  // 检查是否已存在相同 ID 的模块
  const existingIndex = modules.findIndex(m => m.id === module.id);
  if (existingIndex >= 0) {
    console.warn(`Module with id "${module.id}" already exists. Replacing...`);
    modules[existingIndex] = module;
  } else {
    modules.push(module);
  }
}

/**
 * 取消注册模块
 */
export function unregisterModule(moduleId: string): boolean {
  const index = modules.findIndex(m => m.id === moduleId);
  if (index >= 0) {
    modules.splice(index, 1);
    return true;
  }
  return false;
}

