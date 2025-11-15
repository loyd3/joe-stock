(function () {
    if (!window.Vue || !window.ElementPlus) {
        console.warn('Vue 3 或 Element Plus 资源未正确加载，首页增强功能未启用。');
        return;
    }

    const { createApp, ref, computed, onMounted } = Vue;
    const numberFormatter = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 1 });

    const heroActionData = [
        { label: '开始选股', url: '/joestock/data?table_name=cn_stock_strategy_enter', type: 'primary', icon: 'fa fa-play-circle' },
        { label: '查看技术指标', url: '/joestock/data?table_name=cn_stock_indicators', type: 'success', icon: 'fa fa-line-chart' },
        { label: '管理数据表', url: '/joestock/data/management', type: 'warning', icon: 'fa fa-database' }
    ];

    const quickLinkData = [
        { label: '功能介绍', url: '/joestock/introduction', type: 'primary', icon: 'fa fa-info-circle' },
        { label: '数据管理', url: '/joestock/data/management', type: 'success', icon: 'fa fa-cog' },
        { label: '股票数据', url: '/joestock/data?table_name=cn_stock_spot', type: 'info', icon: 'fa fa-table' },
        { label: '盘中监控', url: '/joestock/data?table_name=cn_stock_spot_pool', type: 'danger', icon: 'fa fa-bolt' },
        { label: '策略回测', url: '/joestock/data?table_name=cn_stock_backtest', type: 'warning', icon: 'fa fa-history' }
    ];

    const featureData = [
        {
            title: '多维数据看板',
            desc: '指标、策略、行情一目了然，Element Plus 布局带来更柔和的视觉层次。',
            icon: 'fa fa-area-chart',
            tags: ['Vue3', '自适应', '亮色主题']
        },
        {
            title: '快速导航',
            desc: '左侧菜单自动分组，支持关键字检索与点击跳转，提高查找效率。',
            icon: 'fa fa-compass',
            tags: ['搜索', '分组', '高效']
        },
        {
            title: '实时动态',
            desc: '时间线展示近期任务、同步与回测进度，方便监控系统健康状态。',
            icon: 'fa fa-clock-o',
            tags: ['时间线', '监控']
        },
        {
            title: '一键常用',
            desc: '常用功能封装为快捷按钮，结合 Element Plus Button 提升点击手感。',
            icon: 'fa fa-magic',
            tags: ['快捷', '低门槛']
        }
    ];

    const heroMetricData = [
        { key: 'tables', label: '数据表（含缓存）', value: '-', tag: '数据', tagType: 'primary' },
        { key: 'tasks', label: '自动化任务', value: '8', tag: '调度', tagType: 'info' },
        { key: 'uptime', label: '运行天数', value: '1200+', tag: '稳定', tagType: 'success' }
    ];

    const activityLogData = [
        { time: '09:30', title: '盘前检查完成', desc: '策略依赖项与数据完整性校验通过。', type: 'primary' },
        { time: '10:15', title: '指标增量同步', desc: 'K 线与技术指标已更新至最新交易日。', type: 'success' },
        { time: '11:40', title: '回测任务输出', desc: '三套策略生成最新回测报告。', type: 'warning' },
        { time: '13:05', title: '监控告警', desc: '有 2 支个股触发风控提醒，请关注。', type: 'danger' }
    ];

    const groupMenu = (list) => {
        if (!Array.isArray(list)) {
            return [];
        }
        const grouped = {};
        list.forEach((item) => {
            const type = item.type || '其他功能';
            if (!grouped[type]) {
                grouped[type] = {
                    type,
                    icon: item.icon || 'fa fa-circle',
                    items: []
                };
            }
            grouped[type].items.push({
                name: item.name || '未命名',
                url: item.url || '#',
                icon: item.icon || 'fa fa-link'
            });
        });
        return Object.values(grouped);
    };

    const app = createApp({
        setup() {
            const stats = ref([
                { key: 'tables', label: '数据表', value: '-', suffix: ' 个', icon: 'fa fa-database', description: '实时统计已同步的数据表数量' },
                { key: 'strategies', label: '选股策略', value: 12, suffix: ' 套', icon: 'fa fa-bolt', description: '策略库支持多场景智能选股' },
                { key: 'indicators', label: '技术指标', value: 32, suffix: ' 项', icon: 'fa fa-line-chart', description: '覆盖常见趋势、动量、量能指标' },
                { key: 'jobs', label: '每日任务', value: 18, suffix: ' 个', icon: 'fa fa-calendar-check-o', description: '定时任务保障数据及时更新' }
            ]);

            const heroMetrics = ref(heroMetricData);
            const heroActions = ref(heroActionData);
            const quickLinks = ref(quickLinkData);
            const features = ref(featureData);
            const activityLog = ref(activityLogData);
            const loadingStats = ref(false);
            const searchKeyword = ref('');

            const menuSections = ref([]);
            const activeNav = ref([]);
            
            // 从 API 获取菜单数据
            const fetchMenuData = async () => {
                try {
                    const response = await fetch('/joestock/api/menu');
                    if (response.ok) {
                        const data = await response.json();
                        if (data.status === 'success' && Array.isArray(data.data)) {
                            menuSections.value = groupMenu(data.data);
                            activeNav.value = menuSections.value.map((section) => section.type);
                        }
                    }
                } catch (error) {
                    console.warn('Failed to fetch menu data:', error);
                }
            };
            
            // 组件挂载时获取菜单数据
            onMounted(() => {
                fetchMenuData();
            });

            const filteredMenu = computed(() => {
                const keyword = searchKeyword.value.trim().toLowerCase();
                if (!keyword) {
                    return menuSections.value;
                }
                return menuSections.value
                    .map((section) => {
                        const matchSection = section.type.toLowerCase().includes(keyword);
                        const items = matchSection
                            ? section.items
                            : section.items.filter((item) => {
                                  const name = (item.name || '').toLowerCase();
                                  const url = (item.url || '').toLowerCase();
                                  return name.includes(keyword) || url.includes(keyword);
                              });
                        if (items.length) {
                            return {
                                ...section,
                                items
                            };
                        }
                        return null;
                    })
                    .filter(Boolean);
            });

            const formatStat = (value) => {
                if (value === '-' || value === null || value === undefined) {
                    return '-';
                }
                if (typeof value === 'number') {
                    return numberFormatter.format(value);
                }
                return value;
            };

            const openLink = (url) => {
                if (!url) {
                    return;
                }
                window.location.href = url;
            };

            const updateTableMetric = (count) => {
                const stat = stats.value.find((item) => item.key === 'tables');
                if (stat) {
                    stat.value = typeof count === 'number' ? count : '-';
                }
                const heroMetric = heroMetrics.value.find((item) => item.key === 'tables');
                if (heroMetric) {
                    heroMetric.value = typeof count === 'number' ? `${numberFormatter.format(count)}+` : '-';
                }
            };

            const fetchStats = async () => {
                loadingStats.value = true;
                try {
                    const response = await fetch('/joestock/api/database/info', {
                        headers: { Accept: 'application/json' }
                    });
                    if (!response.ok) {
                        throw new Error('网络请求失败');
                    }
                    const data = await response.json();
                    if (data && data.status === 'success') {
                        const tableCount = data.table_count || data.tableCount || data.tables;
                        if (typeof tableCount === 'number') {
                            updateTableMetric(tableCount);
                        }
                    }
                } catch (error) {
                    console.warn('获取数据库统计信息失败：', error);
                    updateTableMetric('-');
                } finally {
                    loadingStats.value = false;
                }
            };

            onMounted(() => {
                fetchStats();
            });

            return {
                stats,
                heroMetrics,
                heroActions,
                quickLinks,
                features,
                activityLog,
                searchKeyword,
                filteredMenu,
                formatStat,
                openLink,
                loadingStats,
                activeNav
            };
        }
    });

    const locale = window.ElementPlusLocaleZhCn || undefined;
    if (locale) {
        app.use(ElementPlus, { locale });
    } else {
        app.use(ElementPlus);
    }

    if (window.ElementPlusIconsVue) {
        Object.entries(ElementPlusIconsVue).forEach(([name, component]) => {
            app.component(name, component);
        });
    }

    app.mount('#joestock-app');
})();

