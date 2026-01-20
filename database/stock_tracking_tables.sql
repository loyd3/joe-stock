-- ============================================
-- 股票追踪表
-- ============================================
CREATE TABLE IF NOT EXISTS `stock_tracking` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID',
  `code` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `name` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '股票名称',
  `market_type` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'A股' COMMENT '市场类型（A股/港股/美股）',
  `tracking_type` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'manual' COMMENT '追踪类型（manual/position/auto）',
  `is_active` TINYINT(1) NULL DEFAULT 1 COMMENT '是否激活（1=是，0=否）',
  `priority` INT NULL DEFAULT 0 COMMENT '优先级（数字越大优先级越高）',
  `notes` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '备注',
  `last_analysis_date` DATE NULL DEFAULT NULL COMMENT '最后分析日期',
  `next_analysis_date` DATE NULL DEFAULT NULL COMMENT '下次分析日期',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `idx_user_code` (`user_id`, `code`) USING BTREE,
  INDEX `idx_code` (`code`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE,
  INDEX `idx_is_active` (`is_active`) USING BTREE,
  INDEX `idx_next_analysis_date` (`next_analysis_date`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='股票追踪表';

-- ============================================
-- 股票追踪分析结果表
-- ============================================
CREATE TABLE IF NOT EXISTS `stock_tracking_analysis` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `tracking_id` INT NOT NULL COMMENT '追踪ID',
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID',
  `code` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `name` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '股票名称',
  `analysis_date` DATE NOT NULL COMMENT '分析日期',
  `current_price` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '当前价格',
  `buy_signal` TINYINT(1) NULL DEFAULT 0 COMMENT '买入信号（1=是，0=否）',
  `sell_signal` TINYINT(1) NULL DEFAULT 0 COMMENT '卖出信号（1=是，0=否）',
  `hold_signal` TINYINT(1) NULL DEFAULT 0 COMMENT '持有信号（1=是，0=否）',
  `buy_price` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '建议买入价',
  `sell_price` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '建议卖出价',
  `target_price` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '目标价',
  `stop_loss_price` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '止损价',
  `confidence` DECIMAL(5,2) NULL DEFAULT NULL COMMENT '置信度（0-100）',
  `risk_level` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '风险等级（low/medium/high）',
  `decision` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '决策（buy/sell/hold）',
  `reasoning` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '分析理由',
  `market_report` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '市场分析报告',
  `fundamentals_report` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '基本面分析报告',
  `sentiment_report` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '情绪分析报告',
  `news_report` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '新闻分析报告',
  `full_analysis` LONGTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '完整分析结果（JSON格式）',
  `analysis_status` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'pending' COMMENT '分析状态（pending/running/completed/failed）',
  `error_message` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '错误信息',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `idx_tracking_date` (`tracking_id`, `analysis_date`) USING BTREE,
  INDEX `idx_code_date` (`code`, `analysis_date`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE,
  INDEX `idx_analysis_date` (`analysis_date`) USING BTREE,
  INDEX `idx_analysis_status` (`analysis_status`) USING BTREE,
  INDEX `idx_buy_signal` (`buy_signal`) USING BTREE,
  INDEX `idx_sell_signal` (`sell_signal`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='股票追踪分析结果表';

-- ============================================
-- 股票追踪菜单项
-- ============================================

-- 注意：菜单ID从115开始，如果115-117已被占用，请手动调整ID或删除对应的INSERT语句

-- 1. 数据研究主菜单（如果不存在）
INSERT IGNORE INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at)
VALUES (115, '主页面', '数据研究', null, 'fa fa-database', null, '/data-research', 2, null, 1, 0, null, null, NOW(), NOW());

-- 2. 公司档案子菜单（如果不存在）
INSERT IGNORE INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at)
SELECT 116, '数据研究', '公司档案', '/joestock/api/company-profile', 'fa fa-folder-open', null, '/company-profile', 1, 
  (SELECT id FROM stock.system_menu WHERE name = '数据研究' AND parent_id IS NULL AND type = '主页面' LIMIT 1),
  1, 0, null, null, NOW(), NOW()
WHERE NOT EXISTS (SELECT 1 FROM stock.system_menu WHERE name = '公司档案' AND spa_path = '/company-profile');

-- 3. 股票追踪子菜单
INSERT IGNORE INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at)
SELECT 117, '数据研究', '股票追踪', '/joestock/api/stock-tracking', 'fa fa-eye', null, '/stock-tracking', 2,
  (SELECT id FROM stock.system_menu WHERE name = '数据研究' AND parent_id IS NULL AND type = '主页面' LIMIT 1),
  1, 0, null, null, NOW(), NOW()
WHERE NOT EXISTS (SELECT 1 FROM stock.system_menu WHERE name = '股票追踪' AND spa_path = '/stock-tracking');
