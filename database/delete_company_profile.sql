-- ============================================
-- 删除公司档案相关数据库表和菜单的SQL脚本
-- 执行前请备份数据库！
-- ============================================

USE `stock`;

-- ============================================
-- 第一部分：删除公司档案相关的数据库表
-- 注意：由于有外键约束，需要按顺序删除
-- ============================================

-- 1. 删除公司档案快照表（最外层依赖）
DROP TABLE IF EXISTS `company_profile_snapshot`;

-- 2. 删除公司档案AI分析表
DROP TABLE IF EXISTS `company_profile_analysis`;

-- 3. 删除公司档案新闻表
DROP TABLE IF EXISTS `company_profile_news`;

-- 4. 删除公司档案数据表
DROP TABLE IF EXISTS `company_profile_data`;

-- 5. 删除公司档案主表（最后删除，因为其他表都依赖它）
DROP TABLE IF EXISTS `company_profile`;

-- ============================================
-- 第二部分：删除公司档案相关的菜单项
-- ============================================

-- 删除公司档案子菜单（ID: 116）
DELETE FROM `system_menu` 
WHERE `id` = 116 
  AND `name` = '公司档案' 
  AND `spa_path` = '/company-profile';

-- 删除公司档案子菜单（通过名称和路径匹配，更安全）
DELETE FROM `system_menu` 
WHERE `name` = '公司档案' 
  AND `spa_path` = '/company-profile';

-- 注意：如果"数据研究"主菜单（ID: 115）下还有其他子菜单（如股票追踪），
-- 则保留主菜单；如果只有公司档案一个子菜单，可以考虑删除主菜单：
-- DELETE FROM `system_menu` WHERE `id` = 115 AND `name` = '数据研究';
-- 但建议先检查是否有其他子菜单：
-- SELECT * FROM `system_menu` WHERE `parent_id` = 115;

-- ============================================
-- 第三部分：验证删除结果（可选执行）
-- ============================================

-- 检查表是否已删除
SELECT 
    TABLE_NAME,
    TABLE_COMMENT
FROM 
    INFORMATION_SCHEMA.TABLES
WHERE 
    TABLE_SCHEMA = 'stock'
    AND TABLE_NAME LIKE 'company_profile%';

-- 检查菜单是否已删除
SELECT 
    id,
    type,
    name,
    spa_path,
    parent_id
FROM 
    `system_menu`
WHERE 
    `name` LIKE '%档案%'
    OR `name` LIKE '%数据研究%'
    OR `spa_path` LIKE '%company-profile%'
    OR `spa_path` LIKE '%data-research%';

-- ============================================
-- 脚本执行完成
-- ============================================
