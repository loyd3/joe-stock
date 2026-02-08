-- ============================================
-- joestock 股票系统完整数据库初始化脚本
-- ============================================
-- 此文件整合了所有SQL脚本，按正确顺序执行
-- 
-- 包含内容：
--   1. init_database.sql - 基础数据库和所有股票相关表
--   2. create_system_menu_table.sql - 系统菜单表
--   3. create_auto_trade_tables.sql - 自动交易表
--   4. init_ai_config.sql - AI配置表
--   5. add_user_account_system.sql - 用户账户系统
--   6. alter_ai_analysis_table.sql - 修改AI分析表
--   7. alter_auto_trade_config_add_broker.sql - 修改自动交易配置表
--
-- 数据库：stock
-- 主机：127.0.0.1:3306
-- 字符集：utf8mb4
-- 排序规则：utf8mb4_general_ci
--
-- 使用方法：
--   Windows: database\init_db.bat
--   Linux/Mac: bash database/init_db.sh
--   或直接执行: mysql -u root -p < database/init_all.sql
-- ============================================

-- joestock 股票系统数据库初始化脚本
-- 数据库：stock
-- 主机：127.0.0.1:3306
-- 字符集：utf8mb4
-- 排序规则：utf8mb4_general_ci

-- 创建数据库
CREATE DATABASE IF NOT EXISTS `stock` CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;

USE `stock`;

-- ============================================
-- 1. 我的关注表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_attention` (
  `datetime` DATETIME NULL DEFAULT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  PRIMARY KEY (`code`) USING BTREE,
  INDEX `INIX_DATETIME`(`datetime`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 2. 每日股票数据表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_spot` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `new_price` DOUBLE NULL DEFAULT NULL,
  `change_rate` DOUBLE NULL DEFAULT NULL,
  `ups_downs` DOUBLE NULL DEFAULT NULL,
  `volume` BIGINT NULL DEFAULT NULL,
  `deal_amount` BIGINT NULL DEFAULT NULL,
  `amplitude` DOUBLE NULL DEFAULT NULL,
  `volume_ratio` DOUBLE NULL DEFAULT NULL,
  `turnoverrate` DOUBLE NULL DEFAULT NULL,
  `open_price` DOUBLE NULL DEFAULT NULL,
  `high_price` DOUBLE NULL DEFAULT NULL,
  `low_price` DOUBLE NULL DEFAULT NULL,
  `pre_close_price` DOUBLE NULL DEFAULT NULL,
  `speed_increase` DOUBLE NULL DEFAULT NULL,
  `speed_increase_5` DOUBLE NULL DEFAULT NULL,
  `speed_increase_60` DOUBLE NULL DEFAULT NULL,
  `speed_increase_all` DOUBLE NULL DEFAULT NULL,
  `dtsyl` DOUBLE NULL DEFAULT NULL,
  `pe9` DOUBLE NULL DEFAULT NULL,
  `pe` DOUBLE NULL DEFAULT NULL,
  `pbnewmrq` DOUBLE NULL DEFAULT NULL,
  `basic_eps` DOUBLE NULL DEFAULT NULL,
  `bvps` DOUBLE NULL DEFAULT NULL,
  `per_capital_reserve` DOUBLE NULL DEFAULT NULL,
  `per_unassign_profit` DOUBLE NULL DEFAULT NULL,
  `roe_weight` DOUBLE NULL DEFAULT NULL,
  `sale_gpr` DOUBLE NULL DEFAULT NULL,
  `debt_asset_ratio` DOUBLE NULL DEFAULT NULL,
  `total_operate_income` BIGINT NULL DEFAULT NULL,
  `toi_yoy_ratio` DOUBLE NULL DEFAULT NULL,
  `parent_netprofit` BIGINT NULL DEFAULT NULL,
  `netprofit_yoy_ratio` DOUBLE NULL DEFAULT NULL,
  `report_date` DATE NULL DEFAULT NULL,
  `total_shares` BIGINT NULL DEFAULT NULL,
  `free_shares` BIGINT NULL DEFAULT NULL,
  `total_market_cap` BIGINT NULL DEFAULT NULL,
  `free_cap` BIGINT NULL DEFAULT NULL,
  `industry` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `listing_date` DATE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 3. 基本面选股表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_spot_buy` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `new_price` DOUBLE NULL DEFAULT NULL,
  `change_rate` DOUBLE NULL DEFAULT NULL,
  `ups_downs` DOUBLE NULL DEFAULT NULL,
  `volume` BIGINT NULL DEFAULT NULL,
  `deal_amount` BIGINT NULL DEFAULT NULL,
  `amplitude` DOUBLE NULL DEFAULT NULL,
  `volume_ratio` DOUBLE NULL DEFAULT NULL,
  `turnoverrate` DOUBLE NULL DEFAULT NULL,
  `open_price` DOUBLE NULL DEFAULT NULL,
  `high_price` DOUBLE NULL DEFAULT NULL,
  `low_price` DOUBLE NULL DEFAULT NULL,
  `pre_close_price` DOUBLE NULL DEFAULT NULL,
  `speed_increase` DOUBLE NULL DEFAULT NULL,
  `speed_increase_5` DOUBLE NULL DEFAULT NULL,
  `speed_increase_60` DOUBLE NULL DEFAULT NULL,
  `speed_increase_all` DOUBLE NULL DEFAULT NULL,
  `dtsyl` DOUBLE NULL DEFAULT NULL,
  `pe9` DOUBLE NULL DEFAULT NULL,
  `pe` DOUBLE NULL DEFAULT NULL,
  `pbnewmrq` DOUBLE NULL DEFAULT NULL,
  `basic_eps` DOUBLE NULL DEFAULT NULL,
  `bvps` DOUBLE NULL DEFAULT NULL,
  `per_capital_reserve` DOUBLE NULL DEFAULT NULL,
  `per_unassign_profit` DOUBLE NULL DEFAULT NULL,
  `roe_weight` DOUBLE NULL DEFAULT NULL,
  `sale_gpr` DOUBLE NULL DEFAULT NULL,
  `debt_asset_ratio` DOUBLE NULL DEFAULT NULL,
  `total_operate_income` BIGINT NULL DEFAULT NULL,
  `toi_yoy_ratio` DOUBLE NULL DEFAULT NULL,
  `parent_netprofit` BIGINT NULL DEFAULT NULL,
  `netprofit_yoy_ratio` DOUBLE NULL DEFAULT NULL,
  `report_date` DATE NULL DEFAULT NULL,
  `total_shares` BIGINT NULL DEFAULT NULL,
  `free_shares` BIGINT NULL DEFAULT NULL,
  `total_market_cap` BIGINT NULL DEFAULT NULL,
  `free_cap` BIGINT NULL DEFAULT NULL,
  `industry` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `listing_date` DATE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 4. 每日ETF数据表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_etf_spot` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `new_price` DOUBLE NULL DEFAULT NULL,
  `change_rate` DOUBLE NULL DEFAULT NULL,
  `ups_downs` DOUBLE NULL DEFAULT NULL,
  `volume` BIGINT NULL DEFAULT NULL,
  `deal_amount` BIGINT NULL DEFAULT NULL,
  `open_price` DOUBLE NULL DEFAULT NULL,
  `high_price` DOUBLE NULL DEFAULT NULL,
  `low_price` DOUBLE NULL DEFAULT NULL,
  `pre_close_price` DOUBLE NULL DEFAULT NULL,
  `turnoverrate` DOUBLE NULL DEFAULT NULL,
  `total_market_cap` BIGINT NULL DEFAULT NULL,
  `free_cap` BIGINT NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 5. 股票资金流向表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_fund_flow` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `new_price` DOUBLE NULL DEFAULT NULL,
  `change_rate` DOUBLE NULL DEFAULT NULL,
  `fund_amount` BIGINT NULL DEFAULT NULL,
  `fund_rate` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super` BIGINT NULL DEFAULT NULL,
  `fund_rate_super` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large` BIGINT NULL DEFAULT NULL,
  `fund_rate_large` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small` BIGINT NULL DEFAULT NULL,
  `fund_rate_small` DOUBLE NULL DEFAULT NULL,
  `change_rate_3` DOUBLE NULL DEFAULT NULL,
  `fund_amount_3` BIGINT NULL DEFAULT NULL,
  `fund_rate_3` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super_3` BIGINT NULL DEFAULT NULL,
  `fund_rate_super_3` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large_3` BIGINT NULL DEFAULT NULL,
  `fund_rate_large_3` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium_3` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium_3` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small_3` BIGINT NULL DEFAULT NULL,
  `fund_rate_small_3` DOUBLE NULL DEFAULT NULL,
  `change_rate_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_super_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_large_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_small_5` DOUBLE NULL DEFAULT NULL,
  `change_rate_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_super_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_large_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_small_10` DOUBLE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 6. 行业资金流向表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_fund_flow_industry` (
  `date` DATE NOT NULL,
  `name` VARCHAR(30) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `change_rate` DOUBLE NULL DEFAULT NULL,
  `fund_amount` BIGINT NULL DEFAULT NULL,
  `fund_rate` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super` BIGINT NULL DEFAULT NULL,
  `fund_rate_super` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large` BIGINT NULL DEFAULT NULL,
  `fund_rate_large` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small` BIGINT NULL DEFAULT NULL,
  `fund_rate_small` DOUBLE NULL DEFAULT NULL,
  `stock_name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `change_rate_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_super_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_large_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_small_5` DOUBLE NULL DEFAULT NULL,
  `stock_name_5` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `change_rate_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_super_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_large_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_small_10` DOUBLE NULL DEFAULT NULL,
  `stock_name_10` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `name`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_name`(`name`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 7. 概念资金流向表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_fund_flow_concept` (
  `date` DATE NOT NULL,
  `name` VARCHAR(30) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `change_rate` DOUBLE NULL DEFAULT NULL,
  `fund_amount` BIGINT NULL DEFAULT NULL,
  `fund_rate` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super` BIGINT NULL DEFAULT NULL,
  `fund_rate_super` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large` BIGINT NULL DEFAULT NULL,
  `fund_rate_large` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small` BIGINT NULL DEFAULT NULL,
  `fund_rate_small` DOUBLE NULL DEFAULT NULL,
  `stock_name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `change_rate_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_super_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_large_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium_5` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small_5` BIGINT NULL DEFAULT NULL,
  `fund_rate_small_5` DOUBLE NULL DEFAULT NULL,
  `stock_name_5` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `change_rate_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_super_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_super_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_large_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_large_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_medium_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_medium_10` DOUBLE NULL DEFAULT NULL,
  `fund_amount_small_10` BIGINT NULL DEFAULT NULL,
  `fund_rate_small_10` DOUBLE NULL DEFAULT NULL,
  `stock_name_10` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `name`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_name`(`name`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 8. 股票分红配送表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_bonus` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `convertible_total_rate` DOUBLE NULL DEFAULT NULL,
  `convertible_rate` DOUBLE NULL DEFAULT NULL,
  `convertible_transfer_rate` DOUBLE NULL DEFAULT NULL,
  `bonusaward_rate` DOUBLE NULL DEFAULT NULL,
  `bonusaward_yield` DOUBLE NULL DEFAULT NULL,
  `basic_eps` DOUBLE NULL DEFAULT NULL,
  `bvps` DOUBLE NULL DEFAULT NULL,
  `per_capital_reserve` DOUBLE NULL DEFAULT NULL,
  `per_unassign_profit` DOUBLE NULL DEFAULT NULL,
  `netprofit_yoy_ratio` DOUBLE NULL DEFAULT NULL,
  `total_shares` BIGINT NULL DEFAULT NULL,
  `plan_date` DATE NULL DEFAULT NULL,
  `record_date` DATE NULL DEFAULT NULL,
  `ex_dividend_date` DATE NULL DEFAULT NULL,
  `progress` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `report_date` DATE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 9. 股票龙虎榜表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_top` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `ranking_times` DOUBLE NULL DEFAULT NULL,
  `sum_buy` DOUBLE NULL DEFAULT NULL,
  `sum_sell` DOUBLE NULL DEFAULT NULL,
  `net_amount` DOUBLE NULL DEFAULT NULL,
  `buy_seat` DOUBLE NULL DEFAULT NULL,
  `sell_seat` DOUBLE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 10. 股票大宗交易表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_blocktrade` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `new_price` DOUBLE NULL DEFAULT NULL,
  `change_rate` DOUBLE NULL DEFAULT NULL,
  `average_price` DOUBLE NULL DEFAULT NULL,
  `overflow_rate` DOUBLE NULL DEFAULT NULL,
  `trade_number` DOUBLE NULL DEFAULT NULL,
  `sum_volume` DOUBLE NULL DEFAULT NULL,
  `sum_turnover` DOUBLE NULL DEFAULT NULL,
  `turnover_market_rate` DOUBLE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 11. 股票外键表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_foreign_key` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 12. 股票指标数据表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_indicators` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `close` DOUBLE NULL DEFAULT NULL,
  `macd` DOUBLE NULL DEFAULT NULL,
  `macds` DOUBLE NULL DEFAULT NULL,
  `macdh` DOUBLE NULL DEFAULT NULL,
  `kdjk` DOUBLE NULL DEFAULT NULL,
  `kdjd` DOUBLE NULL DEFAULT NULL,
  `kdjj` DOUBLE NULL DEFAULT NULL,
  `boll_ub` DOUBLE NULL DEFAULT NULL,
  `boll` DOUBLE NULL DEFAULT NULL,
  `boll_lb` DOUBLE NULL DEFAULT NULL,
  `trix` DOUBLE NULL DEFAULT NULL,
  `trix_20_sma` DOUBLE NULL DEFAULT NULL,
  `tema` DOUBLE NULL DEFAULT NULL,
  `cr` DOUBLE NULL DEFAULT NULL,
  `cr-ma1` DOUBLE NULL DEFAULT NULL,
  `cr-ma2` DOUBLE NULL DEFAULT NULL,
  `cr-ma3` DOUBLE NULL DEFAULT NULL,
  `rsi_6` DOUBLE NULL DEFAULT NULL,
  `rsi_12` DOUBLE NULL DEFAULT NULL,
  `rsi` DOUBLE NULL DEFAULT NULL,
  `rsi_24` DOUBLE NULL DEFAULT NULL,
  `vr` DOUBLE NULL DEFAULT NULL,
  `vr_6_sma` DOUBLE NULL DEFAULT NULL,
  `roc` DOUBLE NULL DEFAULT NULL,
  `rocma` DOUBLE NULL DEFAULT NULL,
  `rocema` DOUBLE NULL DEFAULT NULL,
  `pdi` DOUBLE NULL DEFAULT NULL,
  `mdi` DOUBLE NULL DEFAULT NULL,
  `dx` DOUBLE NULL DEFAULT NULL,
  `adx` DOUBLE NULL DEFAULT NULL,
  `adxr` DOUBLE NULL DEFAULT NULL,
  `wr_6` DOUBLE NULL DEFAULT NULL,
  `wr_10` DOUBLE NULL DEFAULT NULL,
  `wr_14` DOUBLE NULL DEFAULT NULL,
  `cci` DOUBLE NULL DEFAULT NULL,
  `cci_84` DOUBLE NULL DEFAULT NULL,
  `tr` DOUBLE NULL DEFAULT NULL,
  `atr` DOUBLE NULL DEFAULT NULL,
  `dma` DOUBLE NULL DEFAULT NULL,
  `dma_10_sma` DOUBLE NULL DEFAULT NULL,
  `obv` DOUBLE NULL DEFAULT NULL,
  `sar` DOUBLE NULL DEFAULT NULL,
  `psy` DOUBLE NULL DEFAULT NULL,
  `psyma` DOUBLE NULL DEFAULT NULL,
  `br` DOUBLE NULL DEFAULT NULL,
  `ar` DOUBLE NULL DEFAULT NULL,
  `emv` DOUBLE NULL DEFAULT NULL,
  `emva` DOUBLE NULL DEFAULT NULL,
  `bias` DOUBLE NULL DEFAULT NULL,
  `mfi` DOUBLE NULL DEFAULT NULL,
  `mfisma` DOUBLE NULL DEFAULT NULL,
  `vwma` DOUBLE NULL DEFAULT NULL,
  `mvwma` DOUBLE NULL DEFAULT NULL,
  `ppo` DOUBLE NULL DEFAULT NULL,
  `ppos` DOUBLE NULL DEFAULT NULL,
  `ppoh` DOUBLE NULL DEFAULT NULL,
  `wt1` DOUBLE NULL DEFAULT NULL,
  `wt2` DOUBLE NULL DEFAULT NULL,
  `supertrend_ub` DOUBLE NULL DEFAULT NULL,
  `supertrend` DOUBLE NULL DEFAULT NULL,
  `supertrend_lb` DOUBLE NULL DEFAULT NULL,
  `dpo` DOUBLE NULL DEFAULT NULL,
  `madpo` DOUBLE NULL DEFAULT NULL,
  `vhf` DOUBLE NULL DEFAULT NULL,
  `rvi` DOUBLE NULL DEFAULT NULL,
  `rvis` DOUBLE NULL DEFAULT NULL,
  `fi` DOUBLE NULL DEFAULT NULL,
  `force_2` DOUBLE NULL DEFAULT NULL,
  `force_13` DOUBLE NULL DEFAULT NULL,
  `ene_ue` DOUBLE NULL DEFAULT NULL,
  `ene` DOUBLE NULL DEFAULT NULL,
  `ene_le` DOUBLE NULL DEFAULT NULL,
  `stochrsi_k` DOUBLE NULL DEFAULT NULL,
  `stochrsi_d` DOUBLE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 13. 股票指标买入表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_indicators_buy` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `rate_1` DOUBLE NULL DEFAULT NULL,
  `rate_2` DOUBLE NULL DEFAULT NULL,
  `rate_3` DOUBLE NULL DEFAULT NULL,
  `rate_4` DOUBLE NULL DEFAULT NULL,
  `rate_5` DOUBLE NULL DEFAULT NULL,
  `rate_6` DOUBLE NULL DEFAULT NULL,
  `rate_7` DOUBLE NULL DEFAULT NULL,
  `rate_8` DOUBLE NULL DEFAULT NULL,
  `rate_9` DOUBLE NULL DEFAULT NULL,
  `rate_10` DOUBLE NULL DEFAULT NULL,
  `rate_11` DOUBLE NULL DEFAULT NULL,
  `rate_12` DOUBLE NULL DEFAULT NULL,
  `rate_13` DOUBLE NULL DEFAULT NULL,
  `rate_14` DOUBLE NULL DEFAULT NULL,
  `rate_15` DOUBLE NULL DEFAULT NULL,
  `rate_16` DOUBLE NULL DEFAULT NULL,
  `rate_17` DOUBLE NULL DEFAULT NULL,
  `rate_18` DOUBLE NULL DEFAULT NULL,
  `rate_19` DOUBLE NULL DEFAULT NULL,
  `rate_20` DOUBLE NULL DEFAULT NULL,
  `rate_21` DOUBLE NULL DEFAULT NULL,
  `rate_22` DOUBLE NULL DEFAULT NULL,
  `rate_23` DOUBLE NULL DEFAULT NULL,
  `rate_24` DOUBLE NULL DEFAULT NULL,
  `rate_25` DOUBLE NULL DEFAULT NULL,
  `rate_26` DOUBLE NULL DEFAULT NULL,
  `rate_27` DOUBLE NULL DEFAULT NULL,
  `rate_28` DOUBLE NULL DEFAULT NULL,
  `rate_29` DOUBLE NULL DEFAULT NULL,
  `rate_30` DOUBLE NULL DEFAULT NULL,
  `rate_31` DOUBLE NULL DEFAULT NULL,
  `rate_32` DOUBLE NULL DEFAULT NULL,
  `rate_33` DOUBLE NULL DEFAULT NULL,
  `rate_34` DOUBLE NULL DEFAULT NULL,
  `rate_35` DOUBLE NULL DEFAULT NULL,
  `rate_36` DOUBLE NULL DEFAULT NULL,
  `rate_37` DOUBLE NULL DEFAULT NULL,
  `rate_38` DOUBLE NULL DEFAULT NULL,
  `rate_39` DOUBLE NULL DEFAULT NULL,
  `rate_40` DOUBLE NULL DEFAULT NULL,
  `rate_41` DOUBLE NULL DEFAULT NULL,
  `rate_42` DOUBLE NULL DEFAULT NULL,
  `rate_43` DOUBLE NULL DEFAULT NULL,
  `rate_44` DOUBLE NULL DEFAULT NULL,
  `rate_45` DOUBLE NULL DEFAULT NULL,
  `rate_46` DOUBLE NULL DEFAULT NULL,
  `rate_47` DOUBLE NULL DEFAULT NULL,
  `rate_48` DOUBLE NULL DEFAULT NULL,
  `rate_49` DOUBLE NULL DEFAULT NULL,
  `rate_50` DOUBLE NULL DEFAULT NULL,
  `rate_51` DOUBLE NULL DEFAULT NULL,
  `rate_52` DOUBLE NULL DEFAULT NULL,
  `rate_53` DOUBLE NULL DEFAULT NULL,
  `rate_54` DOUBLE NULL DEFAULT NULL,
  `rate_55` DOUBLE NULL DEFAULT NULL,
  `rate_56` DOUBLE NULL DEFAULT NULL,
  `rate_57` DOUBLE NULL DEFAULT NULL,
  `rate_58` DOUBLE NULL DEFAULT NULL,
  `rate_59` DOUBLE NULL DEFAULT NULL,
  `rate_60` DOUBLE NULL DEFAULT NULL,
  `rate_61` DOUBLE NULL DEFAULT NULL,
  `rate_62` DOUBLE NULL DEFAULT NULL,
  `rate_63` DOUBLE NULL DEFAULT NULL,
  `rate_64` DOUBLE NULL DEFAULT NULL,
  `rate_65` DOUBLE NULL DEFAULT NULL,
  `rate_66` DOUBLE NULL DEFAULT NULL,
  `rate_67` DOUBLE NULL DEFAULT NULL,
  `rate_68` DOUBLE NULL DEFAULT NULL,
  `rate_69` DOUBLE NULL DEFAULT NULL,
  `rate_70` DOUBLE NULL DEFAULT NULL,
  `rate_71` DOUBLE NULL DEFAULT NULL,
  `rate_72` DOUBLE NULL DEFAULT NULL,
  `rate_73` DOUBLE NULL DEFAULT NULL,
  `rate_74` DOUBLE NULL DEFAULT NULL,
  `rate_75` DOUBLE NULL DEFAULT NULL,
  `rate_76` DOUBLE NULL DEFAULT NULL,
  `rate_77` DOUBLE NULL DEFAULT NULL,
  `rate_78` DOUBLE NULL DEFAULT NULL,
  `rate_79` DOUBLE NULL DEFAULT NULL,
  `rate_80` DOUBLE NULL DEFAULT NULL,
  `rate_81` DOUBLE NULL DEFAULT NULL,
  `rate_82` DOUBLE NULL DEFAULT NULL,
  `rate_83` DOUBLE NULL DEFAULT NULL,
  `rate_84` DOUBLE NULL DEFAULT NULL,
  `rate_85` DOUBLE NULL DEFAULT NULL,
  `rate_86` DOUBLE NULL DEFAULT NULL,
  `rate_87` DOUBLE NULL DEFAULT NULL,
  `rate_88` DOUBLE NULL DEFAULT NULL,
  `rate_89` DOUBLE NULL DEFAULT NULL,
  `rate_90` DOUBLE NULL DEFAULT NULL,
  `rate_91` DOUBLE NULL DEFAULT NULL,
  `rate_92` DOUBLE NULL DEFAULT NULL,
  `rate_93` DOUBLE NULL DEFAULT NULL,
  `rate_94` DOUBLE NULL DEFAULT NULL,
  `rate_95` DOUBLE NULL DEFAULT NULL,
  `rate_96` DOUBLE NULL DEFAULT NULL,
  `rate_97` DOUBLE NULL DEFAULT NULL,
  `rate_98` DOUBLE NULL DEFAULT NULL,
  `rate_99` DOUBLE NULL DEFAULT NULL,
  `rate_100` DOUBLE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 14. 股票指标卖出表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_indicators_sell` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `rate_1` DOUBLE NULL DEFAULT NULL,
  `rate_2` DOUBLE NULL DEFAULT NULL,
  `rate_3` DOUBLE NULL DEFAULT NULL,
  `rate_4` DOUBLE NULL DEFAULT NULL,
  `rate_5` DOUBLE NULL DEFAULT NULL,
  `rate_6` DOUBLE NULL DEFAULT NULL,
  `rate_7` DOUBLE NULL DEFAULT NULL,
  `rate_8` DOUBLE NULL DEFAULT NULL,
  `rate_9` DOUBLE NULL DEFAULT NULL,
  `rate_10` DOUBLE NULL DEFAULT NULL,
  `rate_11` DOUBLE NULL DEFAULT NULL,
  `rate_12` DOUBLE NULL DEFAULT NULL,
  `rate_13` DOUBLE NULL DEFAULT NULL,
  `rate_14` DOUBLE NULL DEFAULT NULL,
  `rate_15` DOUBLE NULL DEFAULT NULL,
  `rate_16` DOUBLE NULL DEFAULT NULL,
  `rate_17` DOUBLE NULL DEFAULT NULL,
  `rate_18` DOUBLE NULL DEFAULT NULL,
  `rate_19` DOUBLE NULL DEFAULT NULL,
  `rate_20` DOUBLE NULL DEFAULT NULL,
  `rate_21` DOUBLE NULL DEFAULT NULL,
  `rate_22` DOUBLE NULL DEFAULT NULL,
  `rate_23` DOUBLE NULL DEFAULT NULL,
  `rate_24` DOUBLE NULL DEFAULT NULL,
  `rate_25` DOUBLE NULL DEFAULT NULL,
  `rate_26` DOUBLE NULL DEFAULT NULL,
  `rate_27` DOUBLE NULL DEFAULT NULL,
  `rate_28` DOUBLE NULL DEFAULT NULL,
  `rate_29` DOUBLE NULL DEFAULT NULL,
  `rate_30` DOUBLE NULL DEFAULT NULL,
  `rate_31` DOUBLE NULL DEFAULT NULL,
  `rate_32` DOUBLE NULL DEFAULT NULL,
  `rate_33` DOUBLE NULL DEFAULT NULL,
  `rate_34` DOUBLE NULL DEFAULT NULL,
  `rate_35` DOUBLE NULL DEFAULT NULL,
  `rate_36` DOUBLE NULL DEFAULT NULL,
  `rate_37` DOUBLE NULL DEFAULT NULL,
  `rate_38` DOUBLE NULL DEFAULT NULL,
  `rate_39` DOUBLE NULL DEFAULT NULL,
  `rate_40` DOUBLE NULL DEFAULT NULL,
  `rate_41` DOUBLE NULL DEFAULT NULL,
  `rate_42` DOUBLE NULL DEFAULT NULL,
  `rate_43` DOUBLE NULL DEFAULT NULL,
  `rate_44` DOUBLE NULL DEFAULT NULL,
  `rate_45` DOUBLE NULL DEFAULT NULL,
  `rate_46` DOUBLE NULL DEFAULT NULL,
  `rate_47` DOUBLE NULL DEFAULT NULL,
  `rate_48` DOUBLE NULL DEFAULT NULL,
  `rate_49` DOUBLE NULL DEFAULT NULL,
  `rate_50` DOUBLE NULL DEFAULT NULL,
  `rate_51` DOUBLE NULL DEFAULT NULL,
  `rate_52` DOUBLE NULL DEFAULT NULL,
  `rate_53` DOUBLE NULL DEFAULT NULL,
  `rate_54` DOUBLE NULL DEFAULT NULL,
  `rate_55` DOUBLE NULL DEFAULT NULL,
  `rate_56` DOUBLE NULL DEFAULT NULL,
  `rate_57` DOUBLE NULL DEFAULT NULL,
  `rate_58` DOUBLE NULL DEFAULT NULL,
  `rate_59` DOUBLE NULL DEFAULT NULL,
  `rate_60` DOUBLE NULL DEFAULT NULL,
  `rate_61` DOUBLE NULL DEFAULT NULL,
  `rate_62` DOUBLE NULL DEFAULT NULL,
  `rate_63` DOUBLE NULL DEFAULT NULL,
  `rate_64` DOUBLE NULL DEFAULT NULL,
  `rate_65` DOUBLE NULL DEFAULT NULL,
  `rate_66` DOUBLE NULL DEFAULT NULL,
  `rate_67` DOUBLE NULL DEFAULT NULL,
  `rate_68` DOUBLE NULL DEFAULT NULL,
  `rate_69` DOUBLE NULL DEFAULT NULL,
  `rate_70` DOUBLE NULL DEFAULT NULL,
  `rate_71` DOUBLE NULL DEFAULT NULL,
  `rate_72` DOUBLE NULL DEFAULT NULL,
  `rate_73` DOUBLE NULL DEFAULT NULL,
  `rate_74` DOUBLE NULL DEFAULT NULL,
  `rate_75` DOUBLE NULL DEFAULT NULL,
  `rate_76` DOUBLE NULL DEFAULT NULL,
  `rate_77` DOUBLE NULL DEFAULT NULL,
  `rate_78` DOUBLE NULL DEFAULT NULL,
  `rate_79` DOUBLE NULL DEFAULT NULL,
  `rate_80` DOUBLE NULL DEFAULT NULL,
  `rate_81` DOUBLE NULL DEFAULT NULL,
  `rate_82` DOUBLE NULL DEFAULT NULL,
  `rate_83` DOUBLE NULL DEFAULT NULL,
  `rate_84` DOUBLE NULL DEFAULT NULL,
  `rate_85` DOUBLE NULL DEFAULT NULL,
  `rate_86` DOUBLE NULL DEFAULT NULL,
  `rate_87` DOUBLE NULL DEFAULT NULL,
  `rate_88` DOUBLE NULL DEFAULT NULL,
  `rate_89` DOUBLE NULL DEFAULT NULL,
  `rate_90` DOUBLE NULL DEFAULT NULL,
  `rate_91` DOUBLE NULL DEFAULT NULL,
  `rate_92` DOUBLE NULL DEFAULT NULL,
  `rate_93` DOUBLE NULL DEFAULT NULL,
  `rate_94` DOUBLE NULL DEFAULT NULL,
  `rate_95` DOUBLE NULL DEFAULT NULL,
  `rate_96` DOUBLE NULL DEFAULT NULL,
  `rate_97` DOUBLE NULL DEFAULT NULL,
  `rate_98` DOUBLE NULL DEFAULT NULL,
  `rate_99` DOUBLE NULL DEFAULT NULL,
  `rate_100` DOUBLE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 15. 股票K线形态表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_pattern` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `tow_crows` SMALLINT NULL DEFAULT NULL,
  `upside_gap_two_crows` SMALLINT NULL DEFAULT NULL,
  `three_black_crows` SMALLINT NULL DEFAULT NULL,
  `identical_three_crows` SMALLINT NULL DEFAULT NULL,
  `three_line_strike` SMALLINT NULL DEFAULT NULL,
  `dark_cloud_cover` SMALLINT NULL DEFAULT NULL,
  `evening_doji_star` SMALLINT NULL DEFAULT NULL,
  `doji_Star` SMALLINT NULL DEFAULT NULL,
  `hanging_man` SMALLINT NULL DEFAULT NULL,
  `hikkake_pattern` SMALLINT NULL DEFAULT NULL,
  `modified_hikkake_pattern` SMALLINT NULL DEFAULT NULL,
  `in_neck_pattern` SMALLINT NULL DEFAULT NULL,
  `on_neck_pattern` SMALLINT NULL DEFAULT NULL,
  `thrusting_pattern` SMALLINT NULL DEFAULT NULL,
  `shooting_star` SMALLINT NULL DEFAULT NULL,
  `stalled_pattern` SMALLINT NULL DEFAULT NULL,
  `advance_block` SMALLINT NULL DEFAULT NULL,
  `high_wave_candle` SMALLINT NULL DEFAULT NULL,
  `engulfing_pattern` SMALLINT NULL DEFAULT NULL,
  `abandoned_baby` SMALLINT NULL DEFAULT NULL,
  `closing_marubozu` SMALLINT NULL DEFAULT NULL,
  `doji` SMALLINT NULL DEFAULT NULL,
  `up_down_gap` SMALLINT NULL DEFAULT NULL,
  `long_legged_doji` SMALLINT NULL DEFAULT NULL,
  `rickshaw_man` SMALLINT NULL DEFAULT NULL,
  `marubozu` SMALLINT NULL DEFAULT NULL,
  `three_inside_up_down` SMALLINT NULL DEFAULT NULL,
  `three_outside_up_down` SMALLINT NULL DEFAULT NULL,
  `three_stars_in_the_south` SMALLINT NULL DEFAULT NULL,
  `three_white_soldiers` SMALLINT NULL DEFAULT NULL,
  `belt_hold` SMALLINT NULL DEFAULT NULL,
  `breakaway` SMALLINT NULL DEFAULT NULL,
  `concealing_baby_swallow` SMALLINT NULL DEFAULT NULL,
  `counterattack` SMALLINT NULL DEFAULT NULL,
  `dragonfly_doji` SMALLINT NULL DEFAULT NULL,
  `evening_star` SMALLINT NULL DEFAULT NULL,
  `gravestone_doji` SMALLINT NULL DEFAULT NULL,
  `hammer` SMALLINT NULL DEFAULT NULL,
  `harami_pattern` SMALLINT NULL DEFAULT NULL,
  `harami_cross_pattern` SMALLINT NULL DEFAULT NULL,
  `homing_pigeon` SMALLINT NULL DEFAULT NULL,
  `inverted_hammer` SMALLINT NULL DEFAULT NULL,
  `kicking` SMALLINT NULL DEFAULT NULL,
  `kicking_bull_bear` SMALLINT NULL DEFAULT NULL,
  `ladder_bottom` SMALLINT NULL DEFAULT NULL,
  `long_line_candle` SMALLINT NULL DEFAULT NULL,
  `matching_low` SMALLINT NULL DEFAULT NULL,
  `mat_hold` SMALLINT NULL DEFAULT NULL,
  `morning_doji_star` SMALLINT NULL DEFAULT NULL,
  `morning_star` SMALLINT NULL DEFAULT NULL,
  `piercing_pattern` SMALLINT NULL DEFAULT NULL,
  `rising_falling_three` SMALLINT NULL DEFAULT NULL,
  `separating_lines` SMALLINT NULL DEFAULT NULL,
  `short_line_candle` SMALLINT NULL DEFAULT NULL,
  `spinning_top` SMALLINT NULL DEFAULT NULL,
  `stick_sandwich` SMALLINT NULL DEFAULT NULL,
  `takuri` SMALLINT NULL DEFAULT NULL,
  `tasuki_gap` SMALLINT NULL DEFAULT NULL,
  `tristar_pattern` SMALLINT NULL DEFAULT NULL,
  `unique_3_river` SMALLINT NULL DEFAULT NULL,
  `upside_downside_gap` SMALLINT NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 16. 股票回测数据表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_backtest_data` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `rate_1` DOUBLE NULL DEFAULT NULL,
  `rate_2` DOUBLE NULL DEFAULT NULL,
  `rate_3` DOUBLE NULL DEFAULT NULL,
  `rate_4` DOUBLE NULL DEFAULT NULL,
  `rate_5` DOUBLE NULL DEFAULT NULL,
  `rate_6` DOUBLE NULL DEFAULT NULL,
  `rate_7` DOUBLE NULL DEFAULT NULL,
  `rate_8` DOUBLE NULL DEFAULT NULL,
  `rate_9` DOUBLE NULL DEFAULT NULL,
  `rate_10` DOUBLE NULL DEFAULT NULL,
  `rate_11` DOUBLE NULL DEFAULT NULL,
  `rate_12` DOUBLE NULL DEFAULT NULL,
  `rate_13` DOUBLE NULL DEFAULT NULL,
  `rate_14` DOUBLE NULL DEFAULT NULL,
  `rate_15` DOUBLE NULL DEFAULT NULL,
  `rate_16` DOUBLE NULL DEFAULT NULL,
  `rate_17` DOUBLE NULL DEFAULT NULL,
  `rate_18` DOUBLE NULL DEFAULT NULL,
  `rate_19` DOUBLE NULL DEFAULT NULL,
  `rate_20` DOUBLE NULL DEFAULT NULL,
  `rate_21` DOUBLE NULL DEFAULT NULL,
  `rate_22` DOUBLE NULL DEFAULT NULL,
  `rate_23` DOUBLE NULL DEFAULT NULL,
  `rate_24` DOUBLE NULL DEFAULT NULL,
  `rate_25` DOUBLE NULL DEFAULT NULL,
  `rate_26` DOUBLE NULL DEFAULT NULL,
  `rate_27` DOUBLE NULL DEFAULT NULL,
  `rate_28` DOUBLE NULL DEFAULT NULL,
  `rate_29` DOUBLE NULL DEFAULT NULL,
  `rate_30` DOUBLE NULL DEFAULT NULL,
  `rate_31` DOUBLE NULL DEFAULT NULL,
  `rate_32` DOUBLE NULL DEFAULT NULL,
  `rate_33` DOUBLE NULL DEFAULT NULL,
  `rate_34` DOUBLE NULL DEFAULT NULL,
  `rate_35` DOUBLE NULL DEFAULT NULL,
  `rate_36` DOUBLE NULL DEFAULT NULL,
  `rate_37` DOUBLE NULL DEFAULT NULL,
  `rate_38` DOUBLE NULL DEFAULT NULL,
  `rate_39` DOUBLE NULL DEFAULT NULL,
  `rate_40` DOUBLE NULL DEFAULT NULL,
  `rate_41` DOUBLE NULL DEFAULT NULL,
  `rate_42` DOUBLE NULL DEFAULT NULL,
  `rate_43` DOUBLE NULL DEFAULT NULL,
  `rate_44` DOUBLE NULL DEFAULT NULL,
  `rate_45` DOUBLE NULL DEFAULT NULL,
  `rate_46` DOUBLE NULL DEFAULT NULL,
  `rate_47` DOUBLE NULL DEFAULT NULL,
  `rate_48` DOUBLE NULL DEFAULT NULL,
  `rate_49` DOUBLE NULL DEFAULT NULL,
  `rate_50` DOUBLE NULL DEFAULT NULL,
  `rate_51` DOUBLE NULL DEFAULT NULL,
  `rate_52` DOUBLE NULL DEFAULT NULL,
  `rate_53` DOUBLE NULL DEFAULT NULL,
  `rate_54` DOUBLE NULL DEFAULT NULL,
  `rate_55` DOUBLE NULL DEFAULT NULL,
  `rate_56` DOUBLE NULL DEFAULT NULL,
  `rate_57` DOUBLE NULL DEFAULT NULL,
  `rate_58` DOUBLE NULL DEFAULT NULL,
  `rate_59` DOUBLE NULL DEFAULT NULL,
  `rate_60` DOUBLE NULL DEFAULT NULL,
  `rate_61` DOUBLE NULL DEFAULT NULL,
  `rate_62` DOUBLE NULL DEFAULT NULL,
  `rate_63` DOUBLE NULL DEFAULT NULL,
  `rate_64` DOUBLE NULL DEFAULT NULL,
  `rate_65` DOUBLE NULL DEFAULT NULL,
  `rate_66` DOUBLE NULL DEFAULT NULL,
  `rate_67` DOUBLE NULL DEFAULT NULL,
  `rate_68` DOUBLE NULL DEFAULT NULL,
  `rate_69` DOUBLE NULL DEFAULT NULL,
  `rate_70` DOUBLE NULL DEFAULT NULL,
  `rate_71` DOUBLE NULL DEFAULT NULL,
  `rate_72` DOUBLE NULL DEFAULT NULL,
  `rate_73` DOUBLE NULL DEFAULT NULL,
  `rate_74` DOUBLE NULL DEFAULT NULL,
  `rate_75` DOUBLE NULL DEFAULT NULL,
  `rate_76` DOUBLE NULL DEFAULT NULL,
  `rate_77` DOUBLE NULL DEFAULT NULL,
  `rate_78` DOUBLE NULL DEFAULT NULL,
  `rate_79` DOUBLE NULL DEFAULT NULL,
  `rate_80` DOUBLE NULL DEFAULT NULL,
  `rate_81` DOUBLE NULL DEFAULT NULL,
  `rate_82` DOUBLE NULL DEFAULT NULL,
  `rate_83` DOUBLE NULL DEFAULT NULL,
  `rate_84` DOUBLE NULL DEFAULT NULL,
  `rate_85` DOUBLE NULL DEFAULT NULL,
  `rate_86` DOUBLE NULL DEFAULT NULL,
  `rate_87` DOUBLE NULL DEFAULT NULL,
  `rate_88` DOUBLE NULL DEFAULT NULL,
  `rate_89` DOUBLE NULL DEFAULT NULL,
  `rate_90` DOUBLE NULL DEFAULT NULL,
  `rate_91` DOUBLE NULL DEFAULT NULL,
  `rate_92` DOUBLE NULL DEFAULT NULL,
  `rate_93` DOUBLE NULL DEFAULT NULL,
  `rate_94` DOUBLE NULL DEFAULT NULL,
  `rate_95` DOUBLE NULL DEFAULT NULL,
  `rate_96` DOUBLE NULL DEFAULT NULL,
  `rate_97` DOUBLE NULL DEFAULT NULL,
  `rate_98` DOUBLE NULL DEFAULT NULL,
  `rate_99` DOUBLE NULL DEFAULT NULL,
  `rate_100` DOUBLE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 17. 策略选股表（11个策略）
-- ============================================

-- 17.1 放量上涨策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_enter` (
  `date` DATE NOT NULL,
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `rate_1` DOUBLE NULL DEFAULT NULL,
  `rate_2` DOUBLE NULL DEFAULT NULL,
  `rate_3` DOUBLE NULL DEFAULT NULL,
  `rate_4` DOUBLE NULL DEFAULT NULL,
  `rate_5` DOUBLE NULL DEFAULT NULL,
  `rate_6` DOUBLE NULL DEFAULT NULL,
  `rate_7` DOUBLE NULL DEFAULT NULL,
  `rate_8` DOUBLE NULL DEFAULT NULL,
  `rate_9` DOUBLE NULL DEFAULT NULL,
  `rate_10` DOUBLE NULL DEFAULT NULL,
  `rate_11` DOUBLE NULL DEFAULT NULL,
  `rate_12` DOUBLE NULL DEFAULT NULL,
  `rate_13` DOUBLE NULL DEFAULT NULL,
  `rate_14` DOUBLE NULL DEFAULT NULL,
  `rate_15` DOUBLE NULL DEFAULT NULL,
  `rate_16` DOUBLE NULL DEFAULT NULL,
  `rate_17` DOUBLE NULL DEFAULT NULL,
  `rate_18` DOUBLE NULL DEFAULT NULL,
  `rate_19` DOUBLE NULL DEFAULT NULL,
  `rate_20` DOUBLE NULL DEFAULT NULL,
  `rate_21` DOUBLE NULL DEFAULT NULL,
  `rate_22` DOUBLE NULL DEFAULT NULL,
  `rate_23` DOUBLE NULL DEFAULT NULL,
  `rate_24` DOUBLE NULL DEFAULT NULL,
  `rate_25` DOUBLE NULL DEFAULT NULL,
  `rate_26` DOUBLE NULL DEFAULT NULL,
  `rate_27` DOUBLE NULL DEFAULT NULL,
  `rate_28` DOUBLE NULL DEFAULT NULL,
  `rate_29` DOUBLE NULL DEFAULT NULL,
  `rate_30` DOUBLE NULL DEFAULT NULL,
  `rate_31` DOUBLE NULL DEFAULT NULL,
  `rate_32` DOUBLE NULL DEFAULT NULL,
  `rate_33` DOUBLE NULL DEFAULT NULL,
  `rate_34` DOUBLE NULL DEFAULT NULL,
  `rate_35` DOUBLE NULL DEFAULT NULL,
  `rate_36` DOUBLE NULL DEFAULT NULL,
  `rate_37` DOUBLE NULL DEFAULT NULL,
  `rate_38` DOUBLE NULL DEFAULT NULL,
  `rate_39` DOUBLE NULL DEFAULT NULL,
  `rate_40` DOUBLE NULL DEFAULT NULL,
  `rate_41` DOUBLE NULL DEFAULT NULL,
  `rate_42` DOUBLE NULL DEFAULT NULL,
  `rate_43` DOUBLE NULL DEFAULT NULL,
  `rate_44` DOUBLE NULL DEFAULT NULL,
  `rate_45` DOUBLE NULL DEFAULT NULL,
  `rate_46` DOUBLE NULL DEFAULT NULL,
  `rate_47` DOUBLE NULL DEFAULT NULL,
  `rate_48` DOUBLE NULL DEFAULT NULL,
  `rate_49` DOUBLE NULL DEFAULT NULL,
  `rate_50` DOUBLE NULL DEFAULT NULL,
  `rate_51` DOUBLE NULL DEFAULT NULL,
  `rate_52` DOUBLE NULL DEFAULT NULL,
  `rate_53` DOUBLE NULL DEFAULT NULL,
  `rate_54` DOUBLE NULL DEFAULT NULL,
  `rate_55` DOUBLE NULL DEFAULT NULL,
  `rate_56` DOUBLE NULL DEFAULT NULL,
  `rate_57` DOUBLE NULL DEFAULT NULL,
  `rate_58` DOUBLE NULL DEFAULT NULL,
  `rate_59` DOUBLE NULL DEFAULT NULL,
  `rate_60` DOUBLE NULL DEFAULT NULL,
  `rate_61` DOUBLE NULL DEFAULT NULL,
  `rate_62` DOUBLE NULL DEFAULT NULL,
  `rate_63` DOUBLE NULL DEFAULT NULL,
  `rate_64` DOUBLE NULL DEFAULT NULL,
  `rate_65` DOUBLE NULL DEFAULT NULL,
  `rate_66` DOUBLE NULL DEFAULT NULL,
  `rate_67` DOUBLE NULL DEFAULT NULL,
  `rate_68` DOUBLE NULL DEFAULT NULL,
  `rate_69` DOUBLE NULL DEFAULT NULL,
  `rate_70` DOUBLE NULL DEFAULT NULL,
  `rate_71` DOUBLE NULL DEFAULT NULL,
  `rate_72` DOUBLE NULL DEFAULT NULL,
  `rate_73` DOUBLE NULL DEFAULT NULL,
  `rate_74` DOUBLE NULL DEFAULT NULL,
  `rate_75` DOUBLE NULL DEFAULT NULL,
  `rate_76` DOUBLE NULL DEFAULT NULL,
  `rate_77` DOUBLE NULL DEFAULT NULL,
  `rate_78` DOUBLE NULL DEFAULT NULL,
  `rate_79` DOUBLE NULL DEFAULT NULL,
  `rate_80` DOUBLE NULL DEFAULT NULL,
  `rate_81` DOUBLE NULL DEFAULT NULL,
  `rate_82` DOUBLE NULL DEFAULT NULL,
  `rate_83` DOUBLE NULL DEFAULT NULL,
  `rate_84` DOUBLE NULL DEFAULT NULL,
  `rate_85` DOUBLE NULL DEFAULT NULL,
  `rate_86` DOUBLE NULL DEFAULT NULL,
  `rate_87` DOUBLE NULL DEFAULT NULL,
  `rate_88` DOUBLE NULL DEFAULT NULL,
  `rate_89` DOUBLE NULL DEFAULT NULL,
  `rate_90` DOUBLE NULL DEFAULT NULL,
  `rate_91` DOUBLE NULL DEFAULT NULL,
  `rate_92` DOUBLE NULL DEFAULT NULL,
  `rate_93` DOUBLE NULL DEFAULT NULL,
  `rate_94` DOUBLE NULL DEFAULT NULL,
  `rate_95` DOUBLE NULL DEFAULT NULL,
  `rate_96` DOUBLE NULL DEFAULT NULL,
  `rate_97` DOUBLE NULL DEFAULT NULL,
  `rate_98` DOUBLE NULL DEFAULT NULL,
  `rate_99` DOUBLE NULL DEFAULT NULL,
  `rate_100` DOUBLE NULL DEFAULT NULL,
  PRIMARY KEY (`date`, `code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- 17.2 均线多头策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_keep_increasing` LIKE `cn_stock_strategy_enter`;

-- 17.3 停机坪策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_parking_apron` LIKE `cn_stock_strategy_enter`;

-- 17.4 回踩年线策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_backtrace_ma250` LIKE `cn_stock_strategy_enter`;

-- 17.5 突破平台策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_breakthrough_platform` LIKE `cn_stock_strategy_enter`;

-- 17.6 无大幅回撤策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_low_backtrace_increase` LIKE `cn_stock_strategy_enter`;

-- 17.7 海龟交易法则
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_turtle_trade` LIKE `cn_stock_strategy_enter`;

-- 17.8 高而窄的旗形策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_high_tight_flag` LIKE `cn_stock_strategy_enter`;

-- 17.9 放量跌停策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_climax_limitdown` LIKE `cn_stock_strategy_enter`;

-- 17.10 低ATR成长策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_low_atr` LIKE `cn_stock_strategy_enter`;

-- 17.11 N型低吸模式策略
CREATE TABLE IF NOT EXISTS `cn_stock_strategy_n_shape_low_buy` LIKE `cn_stock_strategy_enter`;

-- ============================================
-- 28. AI股票分析结果表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_ai_analysis` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
  `name` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `date` DATE NOT NULL,
  `market_type` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `llm_provider` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `llm_model` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `research_depth` SMALLINT NULL DEFAULT NULL,
  `analysts` VARCHAR(200) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `decision_action` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `decision_confidence` DOUBLE NULL DEFAULT NULL,
  `decision_risk_score` DOUBLE NULL DEFAULT NULL,
  `decision_target_price` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
  `decision_reasoning` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `market_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `fundamentals_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `quantitative_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '量化分析报告',
  `sentiment_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `news_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `risk_assessment` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `investment_plan` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `trader_investment_plan` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `final_trade_decision` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `analysis_result` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `stock_data` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL,
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_code`(`code`) USING BTREE,
  INDEX `idx_date`(`date`) USING BTREE,
  INDEX `idx_code_date`(`code`, `date`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 29. AI市场分析结果表
-- ============================================
CREATE TABLE IF NOT EXISTS `ai_market_analysis` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `market_type` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '市场类型（A股、港股、美股等）',
  `date` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '分析日期',
  `llm_provider` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT 'LLM提供商',
  `llm_model` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT 'LLM模型',
  `research_depth` INT NULL DEFAULT NULL COMMENT '研究深度（1-5级）',
  `market_summary_id` INT NULL DEFAULT NULL COMMENT '关联的市场概览统计ID',
  `result` JSON NULL COMMENT '分析结果（JSON格式）',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `idx_market_date` (`market_type`, `date`) USING BTREE,
  INDEX `idx_date` (`date`) USING BTREE,
  INDEX `idx_market_summary_id` (`market_summary_id`) USING BTREE,
  CONSTRAINT `fk_market_analysis_summary` FOREIGN KEY (`market_summary_id`) REFERENCES `market_summary_daily` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='AI市场分析结果表';

-- ============================================
-- 29.1. 智能选股推荐结果表
-- ============================================
CREATE TABLE IF NOT EXISTS `cn_stock_recommendation` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `date` DATE NOT NULL COMMENT '分析日期',
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '股票名称',
  `total_score` FLOAT NULL DEFAULT NULL COMMENT '总分',
  `fundamental_score` FLOAT NULL DEFAULT NULL COMMENT '基本面评分',
  `technical_score` FLOAT NULL DEFAULT NULL COMMENT '技术面评分',
  `capital_score` FLOAT NULL DEFAULT NULL COMMENT '资金面评分',
  `news_score` FLOAT NULL DEFAULT NULL COMMENT '新闻评分',
  `market_score` FLOAT NULL DEFAULT NULL COMMENT '市场环境评分',
  `risk_level` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '风险等级（low/medium/high）',
  `recommendation` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '推荐等级（strong_buy/buy/hold/sell/strong_sell）',
  `details` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '详细评分信息（JSON格式）',
  `ai_analysis` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT 'AI分析结果（JSON格式）',
  `ai_confidence` FLOAT NULL DEFAULT NULL COMMENT 'AI置信度',
  `ai_risk_score` FLOAT NULL DEFAULT NULL COMMENT 'AI风险评分',
  `create_time` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_date_code` (`date`, `code`) USING BTREE,
  INDEX `idx_total_score` (`total_score`) USING BTREE,
  INDEX `idx_recommendation` (`recommendation`) USING BTREE,
  INDEX `idx_date` (`date`) USING BTREE,
  INDEX `idx_code` (`code`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='智能选股推荐结果表' ROW_FORMAT=Dynamic;

-- ============================================
-- 30. 市场概览统计表
-- ============================================
CREATE TABLE IF NOT EXISTS `market_summary_daily` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `date` DATE NOT NULL COMMENT '统计日期',
  `market_type` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'A股' COMMENT '市场类型',
  `total_stocks` INT NULL DEFAULT 0 COMMENT '总股票数',
  `up_count` INT NULL DEFAULT 0 COMMENT '上涨股票数',
  `down_count` INT NULL DEFAULT 0 COMMENT '下跌股票数',
  `flat_count` INT NULL DEFAULT 0 COMMENT '平盘股票数',
  `avg_change` DECIMAL(10,4) NULL DEFAULT 0.0000 COMMENT '平均涨跌幅（%）',
  `total_volume` BIGINT NULL DEFAULT 0 COMMENT '总成交量',
  `total_amount` BIGINT NULL DEFAULT 0 COMMENT '总成交额',
  `weekly_avg_change` DECIMAL(10,4) NULL DEFAULT 0.0000 COMMENT '一周平均涨跌幅（%）',
  `weekly_avg_volume` BIGINT NULL DEFAULT 0 COMMENT '一周平均成交量',
  `weekly_avg_amount` BIGINT NULL DEFAULT 0 COMMENT '一周平均成交额',
  `data_days` INT NULL DEFAULT 0 COMMENT '数据天数',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `idx_date_market` (`date`, `market_type`) USING BTREE,
  INDEX `idx_date` (`date`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='市场概览统计表';

-- ============================================
-- 31. 热点新闻表
-- ============================================
CREATE TABLE IF NOT EXISTS `hotspot_news_daily` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `date` DATE NOT NULL COMMENT '新闻日期',
  `filter_finance` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否过滤财经相关（1=是，0=否）',
  `news_limit` INT NOT NULL DEFAULT 50 COMMENT '获取的新闻条数',
  `news_data` JSON NULL COMMENT '新闻数据（JSON数组）',
  `total_count` INT NULL DEFAULT 0 COMMENT '新闻总数',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `idx_date_filter_limit` (`date`, `filter_finance`, `news_limit`) USING BTREE,
  INDEX `idx_date` (`date`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='热点新闻每日数据表';


-- ============================================n-- 8. 股票详情表n-- ============================================n
CREATE TABLE IF NOT EXISTS `cn_stock_detail` (
`date` DATE NOT NULL,
`code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
`name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
`basic_info` JSON NULL DEFAULT NULL,
`indicators_info` JSON NULL DEFAULT NULL,
`kline_info` JSON NULL DEFAULT NULL,
`last_updated` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
PRIMARY KEY (`date`, `code`) USING BTREE) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;

-- ============================================
-- 初始化完成
-- ============================================
-- 数据库和所有表已创建完成
-- 所有数据将自动保存到对应的表中



-- 系统菜单管理表
-- 用于存储和管理系统菜单配置

USE `stock`;

CREATE TABLE IF NOT EXISTS `system_menu` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `type` VARCHAR(64) DEFAULT NULL,
  `name` VARCHAR(255) DEFAULT NULL,
  `url` VARCHAR(512) DEFAULT NULL,
  `icon` VARCHAR(128) DEFAULT NULL,
  `table_name` VARCHAR(128) DEFAULT NULL,
  `spa_path` VARCHAR(255) DEFAULT NULL,
  `order` INT DEFAULT 0,
  `is_enabled` TINYINT(1) DEFAULT 1,
  `is_realtime` TINYINT(1) DEFAULT 0,
  `order_columns` TEXT,
  `order_by` VARCHAR(255) DEFAULT NULL,
  `created_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_table_name` (`table_name`),
  UNIQUE KEY `uk_spa_path` (`spa_path`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (59, '主页面', '股票数据', null, 'fa fa-database', null, '/stock-data', 1, null, 1, 0, null, null, '2025-12-08 10:06:37', '2025-12-08 06:40:04');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (61, '主页面', 'AI分析', null, 'fa fa-magic', null, '/ai-analysis', 3, null, 1, 0, null, null, '2025-12-08 10:06:37', '2025-12-08 10:06:37');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (62, '主页面', '热点一览', null, 'fa fa-fire', null, '/hotspot', 4, null, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 10:06:38');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (63, '主页面', '系统管理', null, 'fa fa-cogs', null, '/system', 99, null, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 07:07:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (64, '主页面', '用户中心', null, 'fa fa-user', null, '/user', 6, null, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 10:06:38');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (65, '主页面', '自动交易', null, 'fa fa-line-chart', null, '/trade', 7, null, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 10:06:38');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (72, '股票数据', '股票追踪', null, 'fa fa-eye', null, '/stock-tracking', 0, 59, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 10:06:38');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (66, '股票数据', '股票基本数据', null, 'fa fa-book', null, '/stock-data/basic', 1, 59, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 10:06:38');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (67, '股票数据', '股票指标数据', null, 'fa fa-list', null, '/stock-data/indicator', 2, 59, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 10:06:38');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (68, '股票数据', '股票K线形态', null, 'fa fa-tag', null, '/stock-data/kline', 3, 59, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 10:06:38');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (69, '股票数据', '股票策略数据', null, 'fa fa-check-square-o', null, '/stock-data/strategy', 4, 59, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 10:06:38');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (70, '股票数据', '智能选股', null, 'fa fa-magic', null, '/stock-data/smart-selection', 5, 59, 1, 0, null, null, '2025-12-08 10:06:38', '2025-12-08 10:06:38');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (71, '股票数据', '推荐记录', null, 'fa fa-history', null, '/stock-data/recommendation-history', 5, 59, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 08:16:45');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (73, 'AI分析', 'AI 智能分析', '/joestock/ai-analysis', 'fa fa-magic', null, '/ai-analysis', 1, 61, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 10:06:39');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (74, 'AI分析', '市场趋势分析', '/joestock/ai-analysis/market-trend', 'fa fa-line-chart', null, '/ai-analysis/market-trend', 2, 61, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 10:06:39');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (75, 'AI分析', '策略筛选分析', '/joestock/ai-analysis/strategy-screening', 'fa fa-filter', null, '/ai-analysis/strategy-screening', 3, 61, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 10:06:39');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (76, 'AI分析', 'AI 分析记录', '/joestock/ai-analysis/stock-list', 'fa fa-list', null, '/ai-analysis/stock-list', 4, 61, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 10:06:39');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (77, 'AI分析', 'AI 配置管理', '/joestock/ai-config', 'fa fa-cog', null, '/ai-config', 5, 61, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 10:06:39');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (78, '系统管理', '菜单管理', '/joestock/system/menu', 'fa fa-cog', null, '/system/menu', 1, 63, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 10:06:39');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (79, '系统管理', '系统日志', '/joestock/system/logs', 'fa fa-file-text', null, '/system/logs', 2, 63, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 10:06:39');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (80, '用户中心', '个人资料', '/joestock/user/account-settings', 'fa fa-user', null, '/user/account-settings', 1, 64, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 10:06:39');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (81, '用户中心', '我的收藏', '/joestock/favorites', 'fa fa-star', null, '/favorites', 2, 64, 1, 0, null, null, '2025-12-08 10:06:39', '2025-12-08 10:06:39');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (82, '股票基本数据', '每日股票数据', '/joestock/data?table_name=cn_stock_spot', 'fa fa-line-chart', 'cn_stock_spot', '/joestock/data?table_name=cn_stock_spot', 0, 66, 1, 1, null, null, '2025-12-08 10:06:39', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (83, '股票基本数据', '股票资金流向', '/joestock/data?table_name=cn_stock_fund_flow', 'fa fa-money', 'cn_stock_fund_flow', '/joestock/data?table_name=cn_stock_fund_flow', 1, 66, 1, 0, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (84, '股票基本数据', '股票分红配送', '/joestock/data?table_name=cn_stock_bonus', 'fa fa-gift', 'cn_stock_bonus', '/joestock/data?table_name=cn_stock_bonus', 2, 66, 1, 0, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (85, '股票基本数据', '股票龙虎榜', '/joestock/data?table_name=cn_stock_top', 'fa fa-trophy', 'cn_stock_top', '/joestock/data?table_name=cn_stock_top', 3, 66, 1, 0, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (86, '股票基本数据', '股票大宗交易', '/joestock/data?table_name=cn_stock_blocktrade', 'fa fa-exchange', 'cn_stock_blocktrade', '/joestock/data?table_name=cn_stock_blocktrade', 4, 66, 1, 0, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (87, '股票基本数据', '行业资金流向', '/joestock/data?table_name=cn_stock_fund_flow_industry', 'fa fa-industry', 'cn_stock_fund_flow_industry', '/joestock/data?table_name=cn_stock_fund_flow_industry', 5, 66, 1, 0, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (88, '股票基本数据', '概念资金流向', '/joestock/data?table_name=cn_stock_fund_flow_concept', 'fa fa-lightbulb-o', 'cn_stock_fund_flow_concept', '/joestock/data?table_name=cn_stock_fund_flow_concept', 6, 66, 1, 0, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (89, '股票基本数据', '每日ETF数据', '/joestock/data?table_name=cn_etf_spot', 'fa fa-bar-chart', 'cn_etf_spot', '/joestock/data?table_name=cn_etf_spot', 7, 66, 1, 1, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (90, '股票指标数据', '股票指标数据', '/joestock/data?table_name=cn_stock_indicators', 'fa fa-database', 'cn_stock_indicators', '/joestock/data?table_name=cn_stock_indicators', 0, 67, 1, 0, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (91, '股票指标数据', '股票指标买入', '/joestock/data?table_name=cn_stock_indicators_buy', 'fa fa-arrow-up', 'cn_stock_indicators_buy', '/joestock/data?table_name=cn_stock_indicators_buy', 1, 67, 1, 0, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (92, '股票指标数据', '股票指标卖出', '/joestock/data?table_name=cn_stock_indicators_sell', 'fa fa-arrow-down', 'cn_stock_indicators_sell', '/joestock/data?table_name=cn_stock_indicators_sell', 2, 67, 1, 0, null, null, '2025-12-08 10:06:40', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (93, '股票K线形态', 'K线形态数据', '/joestock/data?table_name=cn_stock_pattern', 'fa fa-bar-chart', 'cn_stock_pattern', '/joestock/data?table_name=cn_stock_pattern', 0, 68, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (94, '股票策略数据', '基本面选股', '/joestock/data?table_name=cn_stock_spot_buy', 'fa fa-check-circle', 'cn_stock_spot_buy', '/joestock/data?table_name=cn_stock_spot_buy', 0, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (95, '股票策略数据', '放量上涨', '/joestock/data?table_name=cn_stock_strategy_enter', 'fa fa-arrow-up', 'cn_stock_strategy_enter', '/joestock/data?table_name=cn_stock_strategy_enter', 1, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (96, '股票策略数据', '均线多头', '/joestock/data?table_name=cn_stock_strategy_keep_increasing', 'fa fa-line-chart', 'cn_stock_strategy_keep_increasing', '/joestock/data?table_name=cn_stock_strategy_keep_increasing', 2, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (97, '股票策略数据', '停机坪', '/joestock/data?table_name=cn_stock_strategy_parking_apron', 'fa fa-pause-circle', 'cn_stock_strategy_parking_apron', '/joestock/data?table_name=cn_stock_strategy_parking_apron', 3, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (98, '股票策略数据', '回踩年线', '/joestock/data?table_name=cn_stock_strategy_backtrace_ma250', 'fa fa-undo', 'cn_stock_strategy_backtrace_ma250', '/joestock/data?table_name=cn_stock_strategy_backtrace_ma250', 4, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (99, '股票策略数据', '突破平台', '/joestock/data?table_name=cn_stock_strategy_breakthrough_platform', 'fa fa-rocket', 'cn_stock_strategy_breakthrough_platform', '/joestock/data?table_name=cn_stock_strategy_breakthrough_platform', 5, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (100, '股票策略数据', '无大幅回撤', '/joestock/data?table_name=cn_stock_strategy_low_backtrace_increase', 'fa fa-shield', 'cn_stock_strategy_low_backtrace_increase', '/joestock/data?table_name=cn_stock_strategy_low_backtrace_increase', 6, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (101, '股票策略数据', '海龟交易法则', '/joestock/data?table_name=cn_stock_strategy_turtle_trade', 'fa fa-turtle', 'cn_stock_strategy_turtle_trade', '/joestock/data?table_name=cn_stock_strategy_turtle_trade', 7, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (102, '股票策略数据', '高而窄的旗形', '/joestock/data?table_name=cn_stock_strategy_high_tight_flag', 'fa fa-flag', 'cn_stock_strategy_high_tight_flag', '/joestock/data?table_name=cn_stock_strategy_high_tight_flag', 8, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (103, '股票策略数据', '放量跌停', '/joestock/data?table_name=cn_stock_strategy_climax_limitdown', 'fa fa-arrow-down', 'cn_stock_strategy_climax_limitdown', '/joestock/data?table_name=cn_stock_strategy_climax_limitdown', 9, 69, 1, 0, null, null, '2025-12-08 10:06:41', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (104, '股票策略数据', '低ATR成长', '/joestock/data?table_name=cn_stock_strategy_low_atr', 'fa fa-tachometer', 'cn_stock_strategy_low_atr', '/joestock/data?table_name=cn_stock_strategy_low_atr', 10, 69, 1, 0, null, null, '2025-12-08 10:06:42', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (105, '股票策略数据', 'N型低吸模式', '/joestock/data?table_name=cn_stock_strategy_n_shape_low_buy', 'fa fa-sitemap', 'cn_stock_strategy_n_shape_low_buy', '/joestock/data?table_name=cn_stock_strategy_n_shape_low_buy', 11, 69, 1, 0, null, null, '2025-12-08 10:06:42', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (106, '热点一览', '热点新闻一览', '/joestock/hotspot', 'fa fa-newspaper-o', null, '/hotspot', 1, 62, 1, 0, null, null, '2025-12-08 15:55:14', '2025-12-08 07:57:02');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (107, '热点一览', '热点搜索', '/joestock/hotspot/search', 'fa fa-search', null, '/hotspot/search', 2, 62, 0, 0, null, null, '2025-12-08 15:55:14', '2025-12-08 07:56:59');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (108, '热点一览', '热门话题', '/joestock/hotspot/trending', 'fa fa-fire', null, '/hotspot/trending', 3, 62, 0, 0, null, null, '2025-12-08 15:55:14', '2025-12-08 07:56:56');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (109, '热点一览', '历史热点', '/joestock/data?table_name=hotspot_news_daily', 'fa fa-history', 'hotspot_news_daily', '/joestock/data?table_name=hotspot_news_daily', 4, 62, 0, 0, null, null, '2025-12-08 15:55:14', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (110, '自动交易', '交易配置', '/joestock/trade/config', 'fa fa-cog', null, '/trade/config', 1, 65, 0, 0, null, null, '2025-12-08 15:55:14', '2025-12-08 07:56:52');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (111, '自动交易', '交易订单', '/joestock/data?table_name=auto_trade_orders', 'fa fa-list-alt', 'auto_trade_orders', '/joestock/data?table_name=auto_trade_orders', 2, 65, 0, 0, null, null, '2025-12-08 15:55:14', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (112, '自动交易', '持仓管理', '/joestock/data?table_name=auto_trade_positions', 'fa fa-briefcase', 'auto_trade_positions', '/joestock/data?table_name=auto_trade_positions', 3, 65, 0, 0, null, null, '2025-12-08 15:55:14', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (113, '自动交易', '交易统计', '/joestock/data?table_name=auto_trade_statistics', 'fa fa-bar-chart', 'auto_trade_statistics', '/joestock/data?table_name=auto_trade_statistics', 4, 65, 0, 0, null, null, '2025-12-08 15:55:15', '2025-12-09 11:00:35');
INSERT INTO stock.system_menu (id, type, name, url, icon, table_name, spa_path, `order`, parent_id, is_enabled, is_realtime, order_columns, order_by, created_at, updated_at) VALUES (114, '自动交易', '交易日志', '/joestock/data?table_name=auto_trade_logs', 'fa fa-file-text-o', 'auto_trade_logs', '/joestock/data?table_name=auto_trade_logs', 5, 65, 0, 0, null, null, '2025-12-08 15:55:15', '2025-12-09 11:00:35');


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



-- AI 分析配置表初始化脚本
-- 创建配置表
CREATE TABLE IF NOT EXISTS `ai_config` (
  `id` SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `config_key` VARCHAR(100) NOT NULL COMMENT '配置键',
  `config_value` TEXT NOT NULL COMMENT '配置值',
  `config_type` VARCHAR(50) NOT NULL DEFAULT 'string' COMMENT '配置类型',
  `description` VARCHAR(200) DEFAULT NULL COMMENT '描述',
  `category` VARCHAR(50) NOT NULL DEFAULT 'general' COMMENT '分类',
  `is_active` BIT(1) NOT NULL DEFAULT b'1' COMMENT '是否启用',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_config_key` (`config_key`),
  KEY `idx_category` (`category`),
  KEY `idx_is_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='AI分析配置表';

-- 如果表已存在，修改 config_value 字段类型为 TEXT
ALTER TABLE `ai_config` MODIFY COLUMN `config_value` TEXT NOT NULL COMMENT '配置值';

-- 插入默认配置项
INSERT INTO `ai_config` (`config_key`, `config_value`, `config_type`, `description`, `category`, `is_active`) VALUES
-- LLM 提供商配置
('llm_provider_default', 'dashscope', 'string', '默认 LLM 提供商', 'llm', 1),
('llm_model_dashscope', 'qwen-plus', 'string', 'DashScope 默认模型', 'llm', 1),
('llm_model_openai', 'gpt-4', 'string', 'OpenAI 默认模型', 'llm', 1),
('llm_model_anthropic', 'claude-3-opus-20240229', 'string', 'Anthropic 默认模型', 'llm', 1),
('llm_model_google', 'gemini-pro', 'string', 'Google AI 默认模型', 'llm', 1),
('llm_model_deepseek', 'deepseek-chat', 'string', 'DeepSeek 默认模型', 'llm', 1),
('llm_model_ollama', 'qwen3:30b', 'string', 'Ollama 默认模型', 'llm', 1),
('ollama_base_url', 'http://localhost:11435', 'string', 'Ollama 服务地址（默认端口 11435）', 'llm', 1),
('ollama_auto_start', 'true', 'boolean', 'Ollama 自动启动服务', 'llm', 1),

-- API 密钥配置（需要用户自行配置）
('api_key_dashscope', '', 'string', 'DashScope API 密钥', 'api_keys', 0),
('api_key_openai', '', 'string', 'OpenAI API 密钥', 'api_keys', 0),
('api_key_anthropic', '', 'string', 'Anthropic API 密钥', 'api_keys', 0),
('api_key_google', '', 'string', 'Google AI API 密钥', 'api_keys', 0),
('api_key_deepseek', '', 'string', 'DeepSeek API 密钥', 'api_keys', 0),
('tushare_token', '', 'string', 'Tushare API Token（可选，用于获取股票数据）', 'api_keys', 0),

-- 分析参数配置
('research_depth_default', '3', 'number', '默认研究深度 (1-5)', 'analysis', 1),
('analysts_default', 'market,social,news,fundamentals', 'string', '默认分析师列表', 'analysis', 1),
('analysis_timeout', '300', 'number', '分析超时时间（秒）', 'analysis', 1),
('max_retries', '3', 'number', '最大重试次数', 'analysis', 1),

-- 决策平衡配置
('balance_enabled', 'true', 'boolean', '是否启用决策平衡', 'balance', 1),
('balance_history_size', '50', 'number', '决策历史记录大小', 'balance', 1),
('balance_threshold_high', '0.50', 'number', '高占比阈值（超过此值会调整）', 'balance', 1),
('balance_threshold_low', '0.20', 'number', '低占比阈值（低于此值会提升）', 'balance', 1),
('balance_confidence_threshold', '0.75', 'number', '高置信度阈值（超过此值不调整）', 'balance', 1),

-- 数据源配置
('data_source_primary', 'akshare', 'string', '主要数据源', 'data_source', 1),
('data_source_backup', 'tushare', 'string', '备用数据源', 'data_source', 1),
('data_cache_enabled', 'true', 'boolean', '是否启用数据缓存', 'data_source', 1),
('data_cache_ttl', '3600', 'number', '数据缓存过期时间（秒）', 'data_source', 1),

-- 新闻源配置
('news_sources', 'cailianpress,sina,10jqka,xueqiu,hexun', 'string', '新闻源列表（逗号分隔），可选值：cailianpress(财联社),sina(新浪财经),10jqka(同花顺),xueqiu(雪球),hexun(和讯网)', 'news_source', 1),
('news_max_count', '10', 'number', '每次获取的最大新闻数量', 'news_source', 1),

-- 其他配置
('log_level', 'INFO', 'string', '日志级别', 'system', 1),
('enable_debug', 'false', 'boolean', '是否启用调试模式', 'system', 1)
ON DUPLICATE KEY UPDATE `updated_at` = CURRENT_TIMESTAMP;



-- 账户系统数据库迁移脚本
-- 添加账户表，并将收藏和AI配置与账户关联

USE `stock`;

-- ============================================
-- 1. 创建账户表
-- ============================================
CREATE TABLE IF NOT EXISTS `user_account` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '账户ID',
  `username` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '用户名',
  `email` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '邮箱',
  `password_hash` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '密码哈希',
  `nickname` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '昵称',
  `avatar` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '头像URL',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-正常，0-禁用',
  `is_admin` BIT(1) NOT NULL DEFAULT b'0' COMMENT '是否管理员',
  `last_login_at` DATETIME NULL DEFAULT NULL COMMENT '最后登录时间',
  `last_login_ip` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '最后登录IP',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `uk_username` (`username`) USING BTREE,
  UNIQUE KEY `uk_email` (`email`) USING BTREE,
  KEY `idx_status` (`status`) USING BTREE,
  KEY `idx_created_at` (`created_at`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='用户账户表';

-- ============================================
-- 2. 修改收藏表，添加user_id字段
-- ============================================
-- 检查user_id字段是否存在，如果不存在则添加
SET @dbname = DATABASE();
SET @tablename = 'cn_stock_attention';
SET @columnname = 'user_id';
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
    WHERE
      (TABLE_SCHEMA = @dbname)
      AND (TABLE_NAME = @tablename)
      AND (COLUMN_NAME = @columnname)
  ) > 0,
  'SELECT 1',
  CONCAT('ALTER TABLE ', @tablename, ' ADD COLUMN `user_id` BIGINT NULL DEFAULT NULL COMMENT ''用户ID'' AFTER `code`, ADD INDEX `idx_user_id` (`user_id`) USING BTREE')
));
PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

-- ============================================
-- 3. 修改AI配置表，添加user_id字段
-- ============================================
-- 检查user_id字段是否存在，如果不存在则添加
SET @tablename = 'ai_config';
SET @columnname = 'user_id';
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
    WHERE
      (TABLE_SCHEMA = @dbname)
      AND (TABLE_NAME = @tablename)
      AND (COLUMN_NAME = @columnname)
  ) > 0,
  'SELECT 1',
  CONCAT('ALTER TABLE ', @tablename, ' ADD COLUMN `user_id` BIGINT NULL DEFAULT NULL COMMENT ''用户ID'' AFTER `id`, ADD INDEX `idx_user_id` (`user_id`) USING BTREE, DROP INDEX `uk_config_key`, ADD UNIQUE KEY `uk_config_key_user` (`config_key`, `user_id`) USING BTREE')
));

PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

-- ============================================
-- 4. 创建默认管理员账户（密码：admin123，需要在实际使用时修改）
-- ============================================
-- 注意：这里使用简单的MD5哈希作为示例，实际生产环境应使用更安全的哈希算法（如bcrypt）
-- 默认密码：admin123，对应的MD5哈希：0192023a7bbd73250516f069df18b500
INSERT INTO `user_account` (`username`, `email`, `password_hash`, `nickname`, `status`, `is_admin`) 
VALUES ('admin', 'admin@example.com', '0192023a7bbd73250516f069df18b500', '管理员', 1, b'1')
ON DUPLICATE KEY UPDATE `updated_at` = CURRENT_TIMESTAMP;

-- ============================================
-- 5. 创建用户会话表（可选，用于管理登录状态）
-- ============================================
CREATE TABLE IF NOT EXISTS `user_session` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '会话ID',
  `user_id` BIGINT NOT NULL COMMENT '用户ID',
  `session_token` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '会话令牌',
  `ip_address` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT 'IP地址',
  `user_agent` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '用户代理',
  `expires_at` DATETIME NOT NULL COMMENT '过期时间',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `uk_session_token` (`session_token`) USING BTREE,
  KEY `idx_user_id` (`user_id`) USING BTREE,
  KEY `idx_expires_at` (`expires_at`) USING BTREE,
  CONSTRAINT `fk_session_user` FOREIGN KEY (`user_id`) REFERENCES `user_account` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='用户会话表';




-- ============================================
-- 迁移完成
-- ============================================
-- 账户系统已创建完成
-- 收藏和AI配置已与账户关联
-- 默认管理员账户：admin / admin123（请在生产环境中修改密码）



-- 修改 cn_stock_ai_analysis 表的列类型，支持更大的数据存储
-- 将 TEXT 类型改为 MEDIUMTEXT，并添加分字段存储

USE `stock`;

-- 修改 decision_reasoning 列
ALTER TABLE `cn_stock_ai_analysis` 
MODIFY COLUMN `decision_reasoning` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL;

-- 修改 analysis_result 列
ALTER TABLE `cn_stock_ai_analysis` 
MODIFY COLUMN `analysis_result` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL;

-- 修改 stock_data 列
ALTER TABLE `cn_stock_ai_analysis` 
MODIFY COLUMN `stock_data` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL;

-- 添加新的决策字段（如果不存在则添加）
-- 注意：MySQL 不支持 IF NOT EXISTS，如果列已存在会报错，可以忽略
# ALTER TABLE `cn_stock_ai_analysis`
# ADD COLUMN `decision_risk_score` DOUBLE NULL DEFAULT NULL COMMENT '决策风险评分' AFTER `decision_confidence`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `decision_target_price` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '目标价格' AFTER `decision_risk_score`;

-- 添加分析报告字段（如果不存在则添加）
ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `market_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '市场分析报告' AFTER `decision_reasoning`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `fundamentals_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '基本面分析报告' AFTER `market_report`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `quantitative_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '量化分析报告' AFTER `fundamentals_report`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `sentiment_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '市场情绪分析' AFTER `quantitative_report`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `news_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '新闻事件分析' AFTER `sentiment_report`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `risk_assessment` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '风险评估报告' AFTER `news_report`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `investment_plan` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '投资计划' AFTER `risk_assessment`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `trader_investment_plan` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '交易员投资计划' AFTER `investment_plan`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `final_trade_decision` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '最终交易决策' AFTER `trader_investment_plan`;

-- 修改完成提示
SELECT 'AI分析结果表列类型修改完成：TEXT -> MEDIUMTEXT，并添加分字段存储' AS message;


-- ============================================
-- 1. 公司档案主表
-- ============================================
CREATE TABLE IF NOT EXISTS `company_profile` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `name` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '公司名称',
  `market_type` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'A股' COMMENT '市场类型（A股/港股/美股）',
  `industry` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '所属行业',
  `listing_date` DATE NULL DEFAULT NULL COMMENT '上市日期',
  `profile_status` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'active' COMMENT '档案状态（active/inactive/archived）',
  `description` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '公司简介',
  `tags` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '标签（逗号分隔）',
  `user_id` INT NULL DEFAULT NULL COMMENT '创建用户ID',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `idx_code` (`code`) USING BTREE,
  INDEX `idx_name` (`name`) USING BTREE,
  INDEX `idx_market_type` (`market_type`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE,
  INDEX `idx_status` (`profile_status`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='公司档案主表';

-- ============================================
-- 2. 公司档案数据表（按时间存储）
-- ============================================
CREATE TABLE IF NOT EXISTS `company_profile_data` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `profile_id` INT NOT NULL COMMENT '档案ID',
  `code` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `date` DATE NOT NULL COMMENT '数据日期',
  `data_type` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '数据类型（stock_data/indicators/kline/news/analysis/custom）',
  `data_category` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '数据分类（如：财务数据、技术指标、K线形态等）',
  `data_key` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '数据键（用于标识具体数据项）',
  `data_value` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '数据值（JSON格式）',
  `data_source` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '数据来源',
  `data_quality` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'normal' COMMENT '数据质量（excellent/good/normal/poor）',
  `notes` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '备注',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_profile_id` (`profile_id`) USING BTREE,
  INDEX `idx_code` (`code`) USING BTREE,
  INDEX `idx_date` (`date`) USING BTREE,
  INDEX `idx_data_type` (`data_type`) USING BTREE,
  INDEX `idx_code_date` (`code`, `date`) USING BTREE,
  INDEX `idx_profile_date` (`profile_id`, `date`) USING BTREE,
  CONSTRAINT `fk_profile_data_profile` FOREIGN KEY (`profile_id`) REFERENCES `company_profile` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='公司档案数据表（按时间存储）';

-- ============================================
-- 3. 公司档案新闻表
-- ============================================
CREATE TABLE IF NOT EXISTS `company_profile_news` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `profile_id` INT NOT NULL COMMENT '档案ID',
  `code` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `news_date` DATE NOT NULL COMMENT '新闻日期',
  `news_time` DATETIME NULL DEFAULT NULL COMMENT '新闻时间（精确到时分秒）',
  `title` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '新闻标题',
  `content` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '新闻内容',
  `summary` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '新闻摘要',
  `source` VARCHAR(200) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '新闻来源',
  `url` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '新闻链接',
  `news_type` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '新闻类型（财报/公告/行业/政策等）',
  `sentiment` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '情感倾向（positive/negative/neutral）',
  `importance` INT NULL DEFAULT 0 COMMENT '重要性评分（0-100）',
  `relevance_score` DECIMAL(5,2) NULL DEFAULT NULL COMMENT '相关性评分（0-1）',
  `tags` VARCHAR(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '标签（逗号分隔）',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_profile_id` (`profile_id`) USING BTREE,
  INDEX `idx_code` (`code`) USING BTREE,
  INDEX `idx_news_date` (`news_date`) USING BTREE,
  INDEX `idx_news_time` (`news_time`) USING BTREE,
  INDEX `idx_code_date` (`code`, `news_date`) USING BTREE,
  INDEX `idx_sentiment` (`sentiment`) USING BTREE,
  INDEX `idx_importance` (`importance`) USING BTREE,
  FULLTEXT INDEX `idx_title_content` (`title`, `content`),
  CONSTRAINT `fk_profile_news_profile` FOREIGN KEY (`profile_id`) REFERENCES `company_profile` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='公司档案新闻表';

-- ============================================
-- 4. 公司档案AI分析表
-- ============================================
CREATE TABLE IF NOT EXISTS `company_profile_analysis` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `profile_id` INT NOT NULL COMMENT '档案ID',
  `code` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `analysis_date` DATE NOT NULL COMMENT '分析日期',
  `analysis_type` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '分析类型（comprehensive/fundamental/technical/news/sentiment/custom）',
  `analysis_scope` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '分析范围（如：最近30天、最近1年等）',
  `analysis_prompt` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '分析提示词（用户输入）',
  `analysis_result` LONGTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '分析结果（JSON格式）',
  `analysis_summary` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '分析摘要',
  `key_findings` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '关键发现',
  `recommendations` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '投资建议',
  `risk_assessment` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '风险评估',
  `confidence_score` DECIMAL(5,2) NULL DEFAULT NULL COMMENT '置信度评分（0-1）',
  `model_name` VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '使用的AI模型',
  `user_id` INT NULL DEFAULT NULL COMMENT '发起分析的用户ID',
  `status` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT 'completed' COMMENT '状态（pending/processing/completed/failed）',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_profile_id` (`profile_id`) USING BTREE,
  INDEX `idx_code` (`code`) USING BTREE,
  INDEX `idx_analysis_date` (`analysis_date`) USING BTREE,
  INDEX `idx_analysis_type` (`analysis_type`) USING BTREE,
  INDEX `idx_code_date` (`code`, `analysis_date`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE,
  INDEX `idx_status` (`status`) USING BTREE,
  CONSTRAINT `fk_profile_analysis_profile` FOREIGN KEY (`profile_id`) REFERENCES `company_profile` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='公司档案AI分析表';

-- ============================================
-- 5. 公司档案快照表（用于快速查看历史状态）
-- ============================================
CREATE TABLE IF NOT EXISTS `company_profile_snapshot` (
  `id` BIGINT NOT NULL AUTO_INCREMENT,
  `profile_id` INT NOT NULL COMMENT '档案ID',
  `code` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `snapshot_date` DATE NOT NULL COMMENT '快照日期',
  `snapshot_type` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '快照类型（daily/weekly/monthly/quarterly/yearly）',
  `snapshot_data` LONGTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '快照数据（JSON格式，包含该时间点的所有关键数据）',
  `data_summary` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '数据摘要',
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_profile_id` (`profile_id`) USING BTREE,
  INDEX `idx_code` (`code`) USING BTREE,
  INDEX `idx_snapshot_date` (`snapshot_date`) USING BTREE,
  INDEX `idx_snapshot_type` (`snapshot_type`) USING BTREE,
  UNIQUE INDEX `idx_profile_date_type` (`profile_id`, `snapshot_date`, `snapshot_type`) USING BTREE,
  CONSTRAINT `fk_profile_snapshot_profile` FOREIGN KEY (`profile_id`) REFERENCES `company_profile` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='公司档案快照表';

-- ============================================
-- 初始化数据：创建示例档案（可选）
-- ============================================
-- INSERT INTO `company_profile` (`code`, `name`, `market_type`, `industry`, `profile_status`)
-- VALUES
-- ('000001', '平安银行', 'A股', '银行', 'active'),
-- ('600000', '浦发银行', 'A股', '银行', 'active'),
-- ('000002', '万科A', 'A股', '房地产', 'active')
-- ON DUPLICATE KEY UPDATE `updated_at` = CURRENT_TIMESTAMP;



-- 扩展自动交易配置表，添加 broker 和客户端配置字段
-- 执行前请备份数据库！

USE `stock`;

-- ============================================
-- 检查字段是否已存在，避免重复执行
-- ============================================

-- 检查 broker 字段是否存在
SET @dbname = DATABASE();
SET @tablename = 'auto_trade_config';
SET @columnname = 'broker';
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
    WHERE
      (TABLE_SCHEMA = @dbname)
      AND (TABLE_NAME = @tablename)
      AND (COLUMN_NAME = @columnname)
  ) > 0,
  'SELECT 1',
  CONCAT('ALTER TABLE `', @tablename, '` ADD COLUMN `', @columnname, '` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT ''券商客户端类型（htzq_client/ht_client/gj_client/universal_client/ths/xq/gf_client/eastmoney/dfcf）'' AFTER `user_id`;')
));
PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

-- 检查 client_config_json 字段是否存在
SET @columnname = 'client_config_json';
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
    WHERE
      (TABLE_SCHEMA = @dbname)
      AND (TABLE_NAME = @tablename)
      AND (COLUMN_NAME = @columnname)
  ) > 0,
  'SELECT 1',
  CONCAT('ALTER TABLE `', @tablename, '` ADD COLUMN `', @columnname, '` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT ''交易客户端配置JSON（存储 user, password, exe_path 等）'' AFTER `broker`;')
));
PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

-- ============================================
-- 添加索引（如果不存在）
-- ============================================

-- 添加 broker 索引
SET @indexname = 'idx_broker';
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS
    WHERE
      (TABLE_SCHEMA = @dbname)
      AND (TABLE_NAME = @tablename)
      AND (INDEX_NAME = @indexname)
  ) > 0,
  'SELECT 1',
  CONCAT('ALTER TABLE `', @tablename, '` ADD INDEX `', @indexname, '` (`broker`) USING BTREE;')
));
PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

-- 添加复合索引（user_id, broker, is_enabled）
SET @indexname = 'idx_user_broker_enabled';
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS
    WHERE
      (TABLE_SCHEMA = @dbname)
      AND (TABLE_NAME = @tablename)
      AND (INDEX_NAME = @indexname)
  ) > 0,
  'SELECT 1',
  CONCAT('ALTER TABLE `', @tablename, '` ADD INDEX `', @indexname, '` (`user_id`, `broker`, `is_enabled`) USING BTREE;')
));
PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

-- ============================================
-- 说明
-- ============================================
-- 1. broker 字段：券商客户端类型
--    - 支持的类型：htzq_client, ht_client, gj_client, universal_client, ths, xq, gf_client, eastmoney, dfcf
--    - 允许为 NULL（向后兼容旧数据）
--
-- 2. client_config_json 字段：交易客户端配置
--    - 存储 JSON 格式的配置信息（user, password, exe_path 等）
--    - 根据 broker 类型，配置格式不同
--
-- 3. 索引说明：
--    - idx_broker: 优化按 broker 类型查询
--    - idx_user_broker_enabled: 优化按用户、broker 和启用状态查询
--    - 注意：不添加唯一索引，允许用户为同一 broker 创建多个配置
--      应用层逻辑会确保同一时间只有一个配置被启用
--
-- 4. 数据迁移建议：
--    - 对于现有数据，broker 和 client_config_json 字段将为 NULL
--    - 建议通过 Web 界面重新配置，或手动更新这些字段
--
-- ============================================
-- 验证
-- ============================================
-- 执行后可以运行以下 SQL 验证：
-- SELECT COLUMN_NAME, COLUMN_TYPE, COLUMN_COMMENT 
-- FROM INFORMATION_SCHEMA.COLUMNS 
-- WHERE TABLE_SCHEMA = 'stock' AND TABLE_NAME = 'auto_trade_config' 
-- AND COLUMN_NAME IN ('broker', 'client_config_json');
--
-- SELECT INDEX_NAME, COLUMN_NAME 
-- FROM INFORMATION_SCHEMA.STATISTICS 
-- WHERE TABLE_SCHEMA = 'stock' AND TABLE_NAME = 'auto_trade_config' 
-- AND INDEX_NAME IN ('idx_broker', 'idx_user_broker_enabled');

-- ============================================
-- 爬虫配置表（从 joe-spider-scrapy 迁移）
-- ============================================
-- 包含内容：
--   1. spider_config - 爬虫主配置表
--   2. spider_search_keys - 爬虫搜索关键词表
--   3. v_spider_config_full - 爬虫配置完整视图
-- ============================================

-- 1. 爬虫主配置表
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

-- 2. 爬虫搜索关键词表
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

-- 3. 爬虫配置完整视图（包含搜索关键词）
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
-- 聊天对话表
-- ============================================
CREATE TABLE IF NOT EXISTS `chat_conversation` (
  `id` VARCHAR(100) NOT NULL COMMENT '对话ID',
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID',
  `title` VARCHAR(200) NULL DEFAULT NULL COMMENT '对话标题',
  `created_at` DATETIME NULL DEFAULT NULL COMMENT '创建时间',
  `updated_at` DATETIME NULL DEFAULT NULL COMMENT '更新时间',
  `is_active` TINYINT(1) NULL DEFAULT 1 COMMENT '是否活跃',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_user_id` (`user_id`) USING BTREE,
  INDEX `idx_updated_at` (`updated_at`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='聊天对话表';

-- ============================================
-- 聊天消息表
-- ============================================
CREATE TABLE IF NOT EXISTS `chat_message` (
  `id` VARCHAR(100) NOT NULL COMMENT '消息ID',
  `conversation_id` VARCHAR(100) NULL DEFAULT NULL COMMENT '对话ID',
  `user_id` INT NULL DEFAULT NULL COMMENT '用户ID',
  `role` VARCHAR(20) NULL DEFAULT NULL COMMENT '角色(user/assistant)',
  `content` TEXT NULL COMMENT '消息内容',
  `timestamp` DATETIME NULL DEFAULT NULL COMMENT '时间戳',
  `created_at` DATETIME NULL DEFAULT NULL COMMENT '创建时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_conversation_id` (`conversation_id`) USING BTREE,
  INDEX `idx_timestamp` (`timestamp`) USING BTREE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='聊天消息表';


