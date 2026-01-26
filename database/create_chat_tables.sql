-- ============================================
-- 聊天对话和消息表创建脚本
-- ============================================
-- 用于 AI Chatbot 功能的数据库表
-- 数据库：stock
-- ============================================

USE `stock`;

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
