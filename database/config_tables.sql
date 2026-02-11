-- 配置表结构定义

-- 表结构定义表
CREATE TABLE IF NOT EXISTS `config_table_def` (
    `id` INT PRIMARY KEY AUTO_INCREMENT,
    `table_name` VARCHAR(100) UNIQUE NOT NULL,
    `table_cn` VARCHAR(100) NOT NULL,
    `description` TEXT,
    `is_active` BOOLEAN DEFAULT TRUE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='表结构定义表';

-- 字段定义表
CREATE TABLE IF NOT EXISTS `config_field_def` (
    `id` INT PRIMARY KEY AUTO_INCREMENT,
    `table_name` VARCHAR(100) NOT NULL,
    `field_name` VARCHAR(100) NOT NULL,
    `field_cn` VARCHAR(100) NOT NULL,
    `field_type` VARCHAR(50) NOT NULL,
    `field_size` INT DEFAULT 0,
    `is_required` BOOLEAN DEFAULT FALSE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (`table_name`) REFERENCES `config_table_def`(`table_name`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='字段定义表';

-- 策略定义表
CREATE TABLE IF NOT EXISTS `config_strategy_def` (
    `id` INT PRIMARY KEY AUTO_INCREMENT,
    `strategy_name` VARCHAR(100) UNIQUE NOT NULL,
    `strategy_cn` VARCHAR(100) NOT NULL,
    `func_path` VARCHAR(255) NOT NULL,
    `is_active` BOOLEAN DEFAULT TRUE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='策略定义表';

-- K线形态定义表
CREATE TABLE IF NOT EXISTS `config_kline_pattern_def` (
    `id` INT PRIMARY KEY AUTO_INCREMENT,
    `pattern_name` VARCHAR(100) UNIQUE NOT NULL,
    `pattern_cn` VARCHAR(100) NOT NULL,
    `func_name` VARCHAR(100) NOT NULL,
    `is_active` BOOLEAN DEFAULT TRUE,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='K线形态定义表';

-- 初始化配置数据
-- 这里可以添加默认的表结构和字段定义
