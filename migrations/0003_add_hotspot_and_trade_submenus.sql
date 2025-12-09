-- Migration: 为"热点一览"和"自动交易"添加次页面
-- 执行此SQL以补齐缺失的次页面菜单项

USE `stock`;

-- ============================================
-- 1. 为"热点一览"（id=62）添加次页面
-- ============================================

-- 热点新闻一览
INSERT INTO `system_menu` (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, `parent_id`, `is_enabled`, `is_realtime`, `order_columns`, `order_by`)
SELECT '热点一览', '热点新闻一览', '/joestock/hotspot', 'fa fa-newspaper-o', NULL, '/hotspot', 1, id, 1, 0, NULL, NULL
FROM `system_menu` WHERE `name` = '热点一览' AND `parent_id` IS NULL
LIMIT 1;

-- 热点搜索
INSERT INTO `system_menu` (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, `parent_id`, `is_enabled`, `is_realtime`, `order_columns`, `order_by`)
SELECT '热点一览', '热点搜索', '/joestock/hotspot/search', 'fa fa-search', NULL, '/hotspot/search', 2, id, 1, 0, NULL, NULL
FROM `system_menu` WHERE `name` = '热点一览' AND `parent_id` IS NULL
LIMIT 1;

-- 热门话题
INSERT INTO `system_menu` (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, `parent_id`, `is_enabled`, `is_realtime`, `order_columns`, `order_by`)
SELECT '热点一览', '热门话题', '/joestock/hotspot/trending', 'fa fa-fire', NULL, '/hotspot/trending', 3, id, 1, 0, NULL, NULL
FROM `system_menu` WHERE `name` = '热点一览' AND `parent_id` IS NULL
LIMIT 1;

-- 历史热点数据（如果有表的话）
INSERT INTO `system_menu` (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, `parent_id`, `is_enabled`, `is_realtime`, `order_columns`, `order_by`)
SELECT '热点一览', '历史热点', '/joestock/data?table_name=hotspot_news_daily', 'fa fa-history', 'hotspot_news_daily', '/joestock/data?table_name=hotspot_news_daily', 4, id, 1, 0, NULL, ' `date` DESC'
FROM `system_menu` WHERE `name` = '热点一览' AND `parent_id` IS NULL
LIMIT 1;

-- ============================================
-- 2. 为"自动交易"（id=65）添加次页面
-- ============================================

-- 交易配置
INSERT INTO `system_menu` (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, `parent_id`, `is_enabled`, `is_realtime`, `order_columns`, `order_by`)
SELECT '自动交易', '交易配置', '/joestock/trade/config', 'fa fa-cog', NULL, '/trade/config', 1, id, 1, 0, NULL, NULL
FROM `system_menu` WHERE `name` = '自动交易' AND `parent_id` IS NULL
LIMIT 1;

-- 交易订单
INSERT INTO `system_menu` (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, `parent_id`, `is_enabled`, `is_realtime`, `order_columns`, `order_by`)
SELECT '自动交易', '交易订单', '/joestock/data?table_name=auto_trade_orders', 'fa fa-list-alt', 'auto_trade_orders', '/joestock/data?table_name=auto_trade_orders', 2, id, 1, 0, NULL, ' `created_at` DESC'
FROM `system_menu` WHERE `name` = '自动交易' AND `parent_id` IS NULL
LIMIT 1;

-- 持仓管理
INSERT INTO `system_menu` (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, `parent_id`, `is_enabled`, `is_realtime`, `order_columns`, `order_by`)
SELECT '自动交易', '持仓管理', '/joestock/data?table_name=auto_trade_positions', 'fa fa-briefcase', 'auto_trade_positions', '/joestock/data?table_name=auto_trade_positions', 3, id, 1, 0, NULL, ' `updated_at` DESC'
FROM `system_menu` WHERE `name` = '自动交易' AND `parent_id` IS NULL
LIMIT 1;

-- 交易统计
INSERT INTO `system_menu` (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, `parent_id`, `is_enabled`, `is_realtime`, `order_columns`, `order_by`)
SELECT '自动交易', '交易统计', '/joestock/data?table_name=auto_trade_statistics', 'fa fa-bar-chart', 'auto_trade_statistics', '/joestock/data?table_name=auto_trade_statistics', 4, id, 1, 0, NULL, ' `trade_date` DESC'
FROM `system_menu` WHERE `name` = '自动交易' AND `parent_id` IS NULL
LIMIT 1;

-- 交易日志
INSERT INTO `system_menu` (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, `parent_id`, `is_enabled`, `is_realtime`, `order_columns`, `order_by`)
SELECT '自动交易', '交易日志', '/joestock/data?table_name=auto_trade_logs', 'fa fa-file-text-o', 'auto_trade_logs', '/joestock/data?table_name=auto_trade_logs', 5, id, 1, 0, NULL, ' `created_at` DESC'
FROM `system_menu` WHERE `name` = '自动交易' AND `parent_id` IS NULL
LIMIT 1;
