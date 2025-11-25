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

