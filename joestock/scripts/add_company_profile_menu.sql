-- 添加 / 更新 "数据研究" 主菜单 与 子菜单 "公司档案"
-- 使用说明：在 MySQL 客户端中以有权限的用户执行此脚本。

START TRANSACTION;

-- 1) 查找是否已存在名为 '数据研究' 的主菜单
SET @parent_id = (SELECT id FROM system_menu WHERE name = '数据研究' LIMIT 1);

-- 2) 如果不存在则插入主菜单
INSERT INTO system_menu
  (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, parent_id, is_enabled, is_realtime, created_at, updated_at)
SELECT
  '研究', '数据研究', '/data-research', 'fa-database', NULL, '/data-research', 100, NULL, 1, 0, NOW(), NOW()
FROM DUAL
WHERE @parent_id IS NULL;

-- 3) 确保 @parent_id 指向主菜单的 id（无论刚插入或已存在）
SET @parent_id = (SELECT id FROM system_menu WHERE name = '数据研究' LIMIT 1);

-- 4) 将已有名为 '公司档案' 的菜单项更新为正确的前端路径与表名（如果存在）
UPDATE system_menu
SET spa_path = '/company-profile', url = '/company-profile', table_name = 'company_profile', icon = 'fa fa-folder-open'
WHERE name = '公司档案';

-- 5) 在 parent 下插入 子菜单 '公司档案'（仅当不存在同名子菜单时插入）
INSERT INTO system_menu
  (`type`, `name`, `url`, `icon`, `table_name`, `spa_path`, `order`, parent_id, is_enabled, is_realtime, created_at, updated_at)
SELECT
  '研究', '公司档案', '/company-profile', 'fa fa-folder-open', 'company_profile', '/company-profile', 200, @parent_id, 1, 0, NOW(), NOW()
FROM DUAL
WHERE NOT EXISTS (
  SELECT 1 FROM system_menu WHERE name = '公司档案' AND parent_id = @parent_id
);

COMMIT;
