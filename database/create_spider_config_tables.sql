-- ============================================
-- 爬虫配置表
-- ============================================
-- 将爬虫配置从 JSON 文件迁移到数据库
-- 数据库：stock
-- 字符集：utf8mb4
-- 排序规则：utf8mb4_general_ci
-- ============================================

USE `stock`;

-- ============================================
-- 1. 爬虫主配置表
-- ============================================
CREATE TABLE IF NOT EXISTS `spider_config` (
  `id` INT NOT NULL AUTO_INCREMENT COMMENT '配置ID',
  `script_name` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '爬虫脚本名称（唯一标识）',
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID（NULL表示系统默认配置）',
  `host` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '主机地址',
  `target_dir` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '目标目录',
  `save_path` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '保存路径',
  `search_url` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '搜索URL模板',
  `paging_url` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '分页URL模板',
  `detail_url` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '详情URL模板',
  `detail_paging_url` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '详情分页URL模板',
  `profile_url` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '个人资料URL',
  `cookie` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT 'Cookie',
  `headers` JSON NULL COMMENT '请求头（JSON格式）',
  `proxy` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '代理地址',
  `tushare_token` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT 'Tushare Token',
  `query_hash` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '查询哈希',
  `user_id_param` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '用户ID参数',
  `www_claim` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT 'WWW Claim',
  `search_by_username` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '按用户名搜索',
  `search_by_userid` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '按用户ID搜索',
  `period` JSON NULL COMMENT '周期配置（JSON数组）',
  `enable_multi_process` TINYINT(1) NULL DEFAULT 0 COMMENT '是否启用多进程',
  `enable_new_only` TINYINT(1) NULL DEFAULT 1 COMMENT '是否仅获取新数据',
  `enable_save_local` TINYINT(1) NULL DEFAULT 1 COMMENT '是否保存到本地',
  `enable_save_database` TINYINT(1) NULL DEFAULT 0 COMMENT '是否保存到数据库',
  `enable_random_proxy` TINYINT(1) NULL DEFAULT 0 COMMENT '是否启用随机代理',
  `database_config_name` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '数据库配置名称（mongodb/mysql/elasticsearch）',
  `database_config_param` JSON NULL COMMENT '数据库配置参数（JSON格式）',
  `config_json` JSON NULL COMMENT '其他配置（JSON格式，存储额外配置项）',
  `is_active` TINYINT(1) NULL DEFAULT 1 COMMENT '是否启用',
  `description` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '配置描述',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `uk_script_name` (`script_name`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE,
  INDEX `idx_is_active` (`is_active`) USING BTREE,
  INDEX `idx_created_at` (`created_at`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='爬虫配置表';

-- ============================================
-- 2. 爬虫搜索关键词表
-- ============================================
CREATE TABLE IF NOT EXISTS `spider_search_keys` (
  `id` INT NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `config_id` INT NOT NULL COMMENT '配置ID（关联spider_config.id）',
  `name` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '搜索关键词名称',
  `value` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '搜索关键词值',
  `period` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '周期（如：1mo,1y，支持逗号分隔）',
  `is_selected` TINYINT(1) NULL DEFAULT 1 COMMENT '是否选中（用于前端显示）',
  `store_index` INT NULL DEFAULT 0 COMMENT '存储索引（用于排序）',
  `sort_order` INT NULL DEFAULT 0 COMMENT '排序顺序',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_config_id` (`config_id`) USING BTREE,
  INDEX `idx_name` (`name`) USING BTREE,
  INDEX `idx_is_selected` (`is_selected`) USING BTREE,
  CONSTRAINT `fk_spider_search_keys_config` FOREIGN KEY (`config_id`) REFERENCES `spider_config` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='爬虫搜索关键词表';

-- ============================================
-- 3. 插入示例配置（从 stock.json 迁移）
-- ============================================
-- 注意：这里插入的是示例数据，实际使用时需要根据实际情况修改
INSERT INTO `spider_config` (
  `script_name`, `target_dir`, `enable_multi_process`, `enable_new_only`, 
  `enable_save_local`, `enable_save_database`, `enable_random_proxy`,
  `period`, `tushare_token`, `description`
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
  '股票数据爬虫配置'
) ON DUPLICATE KEY UPDATE `updated_at` = CURRENT_TIMESTAMP;

-- 获取刚插入的配置ID（如果已存在则获取现有ID）
SET @config_id = (SELECT `id` FROM `spider_config` WHERE `script_name` = 'stock' LIMIT 1);

-- 插入搜索关键词
INSERT INTO `spider_search_keys` (`config_id`, `name`, `value`, `is_selected`, `store_index`, `sort_order`) VALUES
(@config_id, '绝味食品', '603517.SH', 1, 0, 0),
(@config_id, '大东方', '600327.SH', 0, 0, 1),
(@config_id, '中科金财', '002657.SZ', 0, 1, 2),
(@config_id, '长江电力', '600900.SH', 0, 3, 3),
(@config_id, '机器人ETF', '159770.OF', 0, 4, 4)
ON DUPLICATE KEY UPDATE `updated_at` = CURRENT_TIMESTAMP;

-- ============================================
-- 4. 创建视图：爬虫配置完整视图（包含搜索关键词）
-- ============================================
CREATE OR REPLACE VIEW `v_spider_config_full` AS
SELECT 
  c.`id`,
  c.`script_name`,
  c.`user_id`,
  c.`host`,
  c.`target_dir`,
  c.`save_path`,
  c.`search_url`,
  c.`paging_url`,
  c.`detail_url`,
  c.`detail_paging_url`,
  c.`profile_url`,
  c.`cookie`,
  c.`headers`,
  c.`proxy`,
  c.`tushare_token`,
  c.`query_hash`,
  c.`user_id_param`,
  c.`www_claim`,
  c.`search_by_username`,
  c.`search_by_userid`,
  c.`period`,
  c.`enable_multi_process`,
  c.`enable_new_only`,
  c.`enable_save_local`,
  c.`enable_save_database`,
  c.`enable_random_proxy`,
  c.`database_config_name`,
  c.`database_config_param`,
  c.`config_json`,
  c.`is_active`,
  c.`description`,
  c.`created_at`,
  c.`updated_at`,
  JSON_ARRAYAGG(
    JSON_OBJECT(
      'id', s.`id`,
      'name', s.`name`,
      'value', s.`value`,
      'period', s.`period`,
      'isSelected', s.`is_selected`,
      'storeIndex', s.`store_index`
    )
  ) AS `search_keys`,
  JSON_ARRAYAGG(
    JSON_OBJECT(
      'id', s.`id`,
      'name', s.`name`,
      'value', s.`value`,
      'isSelected', s.`is_selected`,
      'storeIndex', s.`store_index`
    )
  ) AS `stored_search_keys`
FROM `spider_config` c
LEFT JOIN `spider_search_keys` s ON c.`id` = s.`config_id`
WHERE c.`is_active` = 1
GROUP BY c.`id`;

-- ============================================
-- 完成
-- ============================================

