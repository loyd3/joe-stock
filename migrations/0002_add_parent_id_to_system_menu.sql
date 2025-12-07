-- Migration: add parent_id column to system_menu table
-- Run this SQL in your MySQL database for the project

ALTER TABLE `system_menu`
ADD COLUMN `parent_id` INT DEFAULT NULL AFTER `order`,
ADD CONSTRAINT `fk_parent_id` FOREIGN KEY (`parent_id`) REFERENCES `system_menu`(`id`) ON DELETE SET NULL;

-- Insert parent menu items
INSERT IGNORE INTO `system_menu` (`type`, `name`, `url`, `icon`, `order`, `is_enabled`)
VALUES 
('股票数据', '股票基本数据', NULL, 'fa fa-book', 0, 1),
('股票数据', '股票指标数据', NULL, 'fa fa-indent', 1, 1),
('股票数据', '股票K线形态', NULL, 'fa fa-tag', 2, 1),
('股票策略', '股票策略数据', NULL, 'fa fa-check-square-o', 3, 1),
('系统功能', '系统管理', NULL, 'fa fa-cog', 4, 1),
('AI分析', 'AI智能分析', NULL, 'fa fa-magic', 5, 1);

-- Update existing menu items to link with parent menus
UPDATE `system_menu` SET `parent_id` = (SELECT `id` FROM `system_menu` WHERE `name` = '股票基本数据' AND `url` IS NULL) WHERE `type` = '股票基本数据' AND `url` IS NOT NULL;
UPDATE `system_menu` SET `parent_id` = (SELECT `id` FROM `system_menu` WHERE `name` = '股票指标数据' AND `url` IS NULL) WHERE `type` = '股票指标数据' AND `url` IS NOT NULL;
UPDATE `system_menu` SET `parent_id` = (SELECT `id` FROM `system_menu` WHERE `name` = '股票K线形态' AND `url` IS NULL) WHERE `type` = '股票K线形态' AND `url` IS NOT NULL;
UPDATE `system_menu` SET `parent_id` = (SELECT `id` FROM `system_menu` WHERE `name` = '股票策略数据' AND `url` IS NULL) WHERE `type` = '股票策略数据' AND `url` IS NOT NULL;
UPDATE `system_menu` SET `parent_id` = (SELECT `id` FROM `system_menu` WHERE `name` = '系统管理' AND `url` IS NULL) WHERE `type` = '系统管理' AND `url` IS NOT NULL;
UPDATE `system_menu` SET `parent_id` = (SELECT `id` FROM `system_menu` WHERE `name` = 'AI智能分析' AND `url` IS NULL) WHERE `type` = 'AI分析' AND `url` IS NOT NULL;
