-- 自动交易系统数据库表

USE `stock`;

-- ============================================
-- 1. 交易配置表
-- ============================================
CREATE TABLE IF NOT EXISTS `auto_trade_config` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID（NULL表示系统默认配置）',
  `strategy_name` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '策略名称',
  `strategy_type` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '策略类型（strategy/ai/manual）',
  `is_enabled` TINYINT(1) NULL DEFAULT 1 COMMENT '是否启用',
  `max_position_count` INT NULL DEFAULT 10 COMMENT '最大持仓数量',
  `max_single_position_ratio` DECIMAL(5,2) NULL DEFAULT 20.00 COMMENT '单只股票最大仓位比例（%）',
  `max_total_position_ratio` DECIMAL(5,2) NULL DEFAULT 80.00 COMMENT '总仓位最大比例（%）',
  `min_trade_amount` DECIMAL(10,2) NULL DEFAULT 1000.00 COMMENT '最小交易金额',
  `max_trade_amount` DECIMAL(10,2) NULL DEFAULT 100000.00 COMMENT '最大单次交易金额',
  `stop_loss_ratio` DECIMAL(5,2) NULL DEFAULT 5.00 COMMENT '止损比例（%）',
  `take_profit_ratio` DECIMAL(5,2) NULL DEFAULT 10.00 COMMENT '止盈比例（%）',
  `trade_time_start` TIME NULL DEFAULT '09:30:00' COMMENT '交易开始时间',
  `trade_time_end` TIME NULL DEFAULT '15:00:00' COMMENT '交易结束时间',
  `config_json` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '策略配置JSON',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE,
  INDEX `idx_strategy_name` (`strategy_name`) USING BTREE,
  INDEX `idx_enabled` (`is_enabled`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='自动交易配置表';

-- ============================================
-- 2. 交易订单表
-- ============================================
CREATE TABLE IF NOT EXISTS `auto_trade_orders` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID',
  `config_id` INT NULL DEFAULT NULL COMMENT '交易配置ID',
  `order_no` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '券商订单号',
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '股票名称',
  `trade_type` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '交易类型（buy/sell）',
  `order_type` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'limit' COMMENT '订单类型（limit/market）',
  `price` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '委托价格',
  `amount` INT NULL DEFAULT NULL COMMENT '委托数量',
  `amount_filled` INT NULL DEFAULT 0 COMMENT '成交数量',
  `price_filled` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '成交均价',
  `status` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'pending' COMMENT '订单状态（pending/filled/partial/cancelled/failed）',
  `strategy_name` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '策略名称',
  `reason` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '交易原因',
  `error_message` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '错误信息',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `filled_at` DATETIME NULL DEFAULT NULL COMMENT '成交时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE,
  INDEX `idx_code` (`code`) USING BTREE,
  INDEX `idx_status` (`status`) USING BTREE,
  INDEX `idx_created_at` (`created_at`) USING BTREE,
  INDEX `idx_order_no` (`order_no`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='自动交易订单表';

-- ============================================
-- 3. 交易持仓表
-- ============================================
CREATE TABLE IF NOT EXISTS `auto_trade_positions` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID',
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '股票名称',
  `amount` INT NOT NULL DEFAULT 0 COMMENT '持仓数量',
  `cost_price` DECIMAL(10,3) NOT NULL COMMENT '成本价',
  `current_price` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '当前价格',
  `profit_loss` DECIMAL(12,2) NULL DEFAULT 0.00 COMMENT '盈亏金额',
  `profit_loss_ratio` DECIMAL(5,2) NULL DEFAULT 0.00 COMMENT '盈亏比例（%）',
  `first_buy_date` DATE NULL DEFAULT NULL COMMENT '首次买入日期',
  `last_trade_date` DATE NULL DEFAULT NULL COMMENT '最后交易日期',
  `strategy_name` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '策略名称',
  `stop_loss_price` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '止损价',
  `take_profit_price` DECIMAL(10,3) NULL DEFAULT NULL COMMENT '止盈价',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `idx_user_code` (`user_id`, `code`) USING BTREE,
  INDEX `idx_code` (`code`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='自动交易持仓表';

-- ============================================
-- 4. 交易日志表
-- ============================================
CREATE TABLE IF NOT EXISTS `auto_trade_logs` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID',
  `log_type` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '日志类型（trade/error/warning/info）',
  `order_id` INT NULL DEFAULT NULL COMMENT '订单ID',
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '股票代码',
  `message` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '日志消息',
  `details` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '详细信息（JSON）',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE,
  INDEX `idx_log_type` (`log_type`) USING BTREE,
  INDEX `idx_created_at` (`created_at`) USING BTREE,
  INDEX `idx_order_id` (`order_id`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='自动交易日志表';

-- ============================================
-- 5. 交易统计表
-- ============================================
CREATE TABLE IF NOT EXISTS `auto_trade_statistics` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID',
  `date` DATE NOT NULL COMMENT '统计日期',
  `total_trades` INT NULL DEFAULT 0 COMMENT '总交易次数',
  `buy_trades` INT NULL DEFAULT 0 COMMENT '买入次数',
  `sell_trades` INT NULL DEFAULT 0 COMMENT '卖出次数',
  `total_amount` DECIMAL(12,2) NULL DEFAULT 0.00 COMMENT '总交易金额',
  `buy_amount` DECIMAL(12,2) NULL DEFAULT 0.00 COMMENT '买入金额',
  `sell_amount` DECIMAL(12,2) NULL DEFAULT 0.00 COMMENT '卖出金额',
  `profit_loss` DECIMAL(12,2) NULL DEFAULT 0.00 COMMENT '盈亏金额',
  `profit_loss_ratio` DECIMAL(5,2) NULL DEFAULT 0.00 COMMENT '盈亏比例（%）',
  `position_count` INT NULL DEFAULT 0 COMMENT '持仓数量',
  `position_value` DECIMAL(12,2) NULL DEFAULT 0.00 COMMENT '持仓市值',
  `available_cash` DECIMAL(12,2) NULL DEFAULT 0.00 COMMENT '可用资金',
  `total_assets` DECIMAL(12,2) NULL DEFAULT 0.00 COMMENT '总资产',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `idx_user_date` (`user_id`, `date`) USING BTREE,
  INDEX `idx_date` (`date`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='自动交易统计表';

