-- ============================================
-- 从 JSON 文件迁移爬虫配置到数据库
-- ============================================
-- 此脚本用于将现有的 JSON 配置文件迁移到数据库
-- 执行前请确保已执行 create_spider_config_tables.sql
-- ============================================

USE `stock`;

-- 示例：迁移 stock.json 配置
-- 注意：需要根据实际的 JSON 文件内容调整以下 SQL

-- 如果配置已存在，先删除
DELETE FROM `spider_search_keys` WHERE `config_id` IN (SELECT `id` FROM `spider_config` WHERE `script_name` = 'stock');
DELETE FROM `spider_config` WHERE `script_name` = 'stock' AND `user_id` IS NULL;

-- 插入主配置
INSERT INTO `spider_config` (
  `script_name`, 
  `target_dir`, 
  `enable_multi_process`, 
  `enable_new_only`, 
  `enable_save_local`, 
  `enable_save_database`, 
  `enable_random_proxy`,
  `period`, 
  `tushare_token`, 
  `description`,
  `is_active`
) VALUES (
  'stock',
  'D:\\stock',
  0,
  1,
  1,
  0,
  0,
  JSON_ARRAY('5天', '一周', '一月', '一季', '半年', '一年'),
  'eb3fb098130f6e3cae04cf2b21db921fc81dc8f2fc0434d287be81df',
  '股票数据爬虫配置',
  1
);

-- 获取配置ID
SET @config_id = LAST_INSERT_ID();

-- 插入搜索关键词
INSERT INTO `spider_search_keys` (`config_id`, `name`, `value`, `is_selected`, `store_index`, `sort_order`) VALUES
(@config_id, '绝味食品', '603517.SH', 1, 0, 0),
(@config_id, '大东方', '600327.SH', 0, 0, 1),
(@config_id, '中科金财', '002657.SZ', 0, 1, 2),
(@config_id, '长江电力', '600900.SH', 0, 3, 3),
(@config_id, '机器人ETF', '159770.OF', 0, 4, 4);

-- 验证迁移结果
SELECT 
  c.`script_name`,
  c.`target_dir`,
  c.`tushare_token`,
  COUNT(s.`id`) AS `search_keys_count`
FROM `spider_config` c
LEFT JOIN `spider_search_keys` s ON c.`id` = s.`config_id`
WHERE c.`script_name` = 'stock'
GROUP BY c.`id`;

-- ============================================
-- 完成
-- ============================================

