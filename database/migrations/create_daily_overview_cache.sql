-- 每日数据概况缓存表
CREATE TABLE IF NOT EXISTS `daily_overview_cache` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `date` DATE NOT NULL UNIQUE COMMENT '日期',
  `overview_data` JSON NOT NULL COMMENT '概况数据JSON',
  `data_version` INT DEFAULT 1 COMMENT '数据版本号',
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  INDEX `idx_date` (`date`),
  INDEX `idx_updated_at` (`updated_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='每日数据概况缓存表';
