-- ============================================n-- 8. 股票详情表n-- ============================================n
CREATE TABLE IF NOT EXISTS `cn_stock_detail` (
`date` DATE NOT NULL,
`code` VARCHAR(6) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NOT NULL,
`name` VARCHAR(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL,
`basic_info` JSON NULL DEFAULT NULL,
`indicators_info` JSON NULL DEFAULT NULL,
`kline_info` JSON NULL DEFAULT NULL,
`last_updated` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
PRIMARY KEY (`date`, `code`) USING BTREE,n  INDEX `idx_date`(`date`) USING BTREE,
INDEX `idx_code`(`code`) USING BTREE,
INDEX `idx_last_updated`(`last_updated`) USING BTREEn) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci ROW_FORMAT=Dynamic;