-- ============================================
-- 智能选股推荐结果表
-- 表名: cn_stock_recommendation
-- 用途: 存储智能推荐系统生成的股票推荐结果
-- ============================================

CREATE TABLE IF NOT EXISTS `cn_stock_recommendation` (
  `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `date` DATE NOT NULL COMMENT '分析日期',
  `code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL COMMENT '股票代码',
  `name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '股票名称',
  `total_score` FLOAT NULL DEFAULT NULL COMMENT '总分',
  `fundamental_score` FLOAT NULL DEFAULT NULL COMMENT '基本面评分（0-30分）',
  `technical_score` FLOAT NULL DEFAULT NULL COMMENT '技术面评分（0-52分）',
  `capital_score` FLOAT NULL DEFAULT NULL COMMENT '资金面评分（0-15分）',
  `news_score` FLOAT NULL DEFAULT NULL COMMENT '新闻评分（已废弃，保留字段）',
  `market_score` FLOAT NULL DEFAULT NULL COMMENT '市场环境评分（0-15分）',
  `risk_level` VARCHAR(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '风险等级（low/medium/high）',
  `recommendation` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '推荐等级（strong_buy/buy/hold/sell/strong_sell）',
  `details` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT '详细评分信息（JSON格式）',
  `ai_analysis` TEXT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL COMMENT 'AI分析结果（JSON格式，可选）',
  `ai_confidence` FLOAT NULL DEFAULT NULL COMMENT 'AI置信度（0-100，可选）',
  `ai_risk_score` FLOAT NULL DEFAULT NULL COMMENT 'AI风险评分（可选）',
  `create_time` DATETIME NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`) USING BTREE,
  INDEX `idx_date_code` (`date`, `code`) USING BTREE COMMENT '日期和代码联合索引',
  INDEX `idx_total_score` (`total_score`) USING BTREE COMMENT '总分索引',
  INDEX `idx_recommendation` (`recommendation`) USING BTREE COMMENT '推荐等级索引',
  INDEX `idx_date` (`date`) USING BTREE COMMENT '日期索引',
  INDEX `idx_code` (`code`) USING BTREE COMMENT '股票代码索引'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='智能选股推荐结果表' ROW_FORMAT=Dynamic;

-- ============================================
-- 表结构说明
-- ============================================
-- 1. 主键: id (自增)
-- 2. 唯一性: 通过 (date, code) 组合确保同一日期同一股票只有一条记录
-- 3. 评分体系:
--    - 总分 = 基本面(30) + 技术面(52) + 资金面(15) + 市场(15) = 最高112分
--    - 技术面包含: K线形态(12分) + 策略匹配(8分) + 趋势指标(10分) + 扩展指标(8分) + 价格趋势(6分) + 成交量(4分)
-- 4. 推荐等级:
--    - strong_buy: 强烈买入
--    - buy: 买入
--    - hold: 持有
--    - sell: 卖出
--    - strong_sell: 强烈卖出
-- 5. 风险等级:
--    - low: 低风险
--    - medium: 中等风险
--    - high: 高风险
-- 6. details字段: 存储JSON格式的详细评分信息，包括各维度详细得分和原因
-- 7. ai_analysis字段: 可选，存储AI分析结果（JSON格式）
-- ============================================

