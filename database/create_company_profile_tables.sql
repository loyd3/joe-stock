-- ============================================
-- 公司档案系统数据库表
-- ============================================
-- 功能：建立公司档案，存储收集的数据、信息、新闻，按时间建档，支持AI分析
-- 创建时间：2025-12-12
-- ============================================

USE `stock`;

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
