-- 添加每日数据概况菜单入口
-- 插入顶级菜单项

INSERT INTO system_menu (
    type,
    name,
    url,
    icon,
    table_name,
    spa_path,
    `order`,
    parent_id,
    is_enabled,
    is_realtime,
    order_columns,
    order_by
) VALUES (
    '主页面',                    -- type: 主页面类型
    '每日数据概况',              -- name: 菜单显示名称
    NULL,                        -- url: 后端URL（前端路由不需要）
    'fa fa-dashboard',           -- icon: 使用仪表盘图标
    NULL,                        -- table_name: 不关联特定表
    '/daily-overview',           -- spa_path: 前端SPA路径
    2,                           -- order: 排序为2，在股票数据(1)和AI分析(3)之间
    NULL,                        -- parent_id: NULL表示顶级菜单
    1,                           -- is_enabled: 启用
    0,                           -- is_realtime: 非实时
    NULL,                        -- order_columns: 不需要
    NULL                         -- order_by: 不需要
);

-- 查询验证
SELECT id, type, name, icon, spa_path, `order`, parent_id, is_enabled
FROM system_menu
WHERE spa_path = '/daily-overview';
