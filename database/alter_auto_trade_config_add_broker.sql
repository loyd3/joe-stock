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
