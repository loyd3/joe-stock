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
ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `decision_risk_score` DOUBLE NULL DEFAULT NULL COMMENT '决策风险评分' AFTER `decision_confidence`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `decision_target_price` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '目标价格' AFTER `decision_risk_score`;

-- 添加分析报告字段（如果不存在则添加）
ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `market_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '市场分析报告' AFTER `decision_reasoning`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `fundamentals_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '基本面分析报告' AFTER `market_report`;

ALTER TABLE `cn_stock_ai_analysis` 
ADD COLUMN `sentiment_report` MEDIUMTEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '市场情绪分析' AFTER `fundamentals_report`;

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

