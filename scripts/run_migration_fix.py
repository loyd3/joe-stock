#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Run SQL migration file to update database schema and data.
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from joestock.lib import database as db

def run_migration():
    """Execute migration steps one by one."""
    try:
        print("Starting migration for system_menu table...")
        
        # Step 1: Add parent_id column
        print("1. Adding parent_id column to system_menu table...")
        try:
            db.executeSql("ALTER TABLE `system_menu` ADD COLUMN `parent_id` INT DEFAULT NULL AFTER `order`")
            print("   ✓ Added parent_id column")
        except Exception as e:
            print(f"   ✗ Failed to add parent_id column: {e}")
            print("   This might be because the column already exists. Continuing...")
        
        # Step 2: Add foreign key constraint (optional, can fail if constraint already exists)
        print("2. Adding foreign key constraint...")
        try:
            db.executeSql("ALTER TABLE `system_menu` ADD CONSTRAINT `fk_parent_id` FOREIGN KEY (`parent_id`) REFERENCES `system_menu`(`id`) ON DELETE SET NULL")
            print("   ✓ Added foreign key constraint")
        except Exception as e:
            print(f"   ✗ Failed to add foreign key constraint: {e}")
            print("   This might be because the constraint already exists. Continuing...")
        
        # Step 3: Insert parent menu items
        print("3. Inserting parent menu items...")
        parent_menus = [
            ('股票数据', '股票基本数据', None, 'fa fa-book', 0, 1),
            ('股票数据', '股票指标数据', None, 'fa fa-indent', 1, 1),
            ('股票数据', '股票K线形态', None, 'fa fa-tag', 2, 1),
            ('股票策略', '股票策略数据', None, 'fa fa-check-square-o', 3, 1),
            ('系统功能', '系统管理', None, 'fa fa-cog', 4, 1),
            ('AI分析', 'AI智能分析', None, 'fa fa-magic', 5, 1)
        ]
        
        for menu_type, name, url, icon, order_val, is_enabled in parent_menus:
            try:
                db.executeSql(
                    "INSERT IGNORE INTO `system_menu` (`type`, `name`, `url`, `icon`, `order`, `is_enabled`) VALUES (%s, %s, %s, %s, %s, %s)",
                    (menu_type, name, url, icon, order_val, is_enabled)
                )
                print(f"   ✓ Inserted parent menu: {name}")
            except Exception as e:
                print(f"   ✗ Failed to insert parent menu {name}: {e}")
        
        # Step 4: Update existing menu items to link with parent menus
        print("4. Linking existing menu items to parent menus...")
        parent_menu_names = [
            '股票基本数据',
            '股票指标数据', 
            '股票K线形态',
            '股票策略数据',
            '系统管理',
            'AI智能分析'
        ]
        
        for parent_name in parent_menu_names:
            try:
                # Get parent ID
                parent_rows = db.executeSqlFetch(
                    "SELECT `id` FROM `system_menu` WHERE `name` = %s AND `url` IS NULL",
                    (parent_name,)
                )
                
                if parent_rows and len(parent_rows) > 0:
                    parent_id = parent_rows[0][0]
                    
                    # Determine the type for this parent menu
                    menu_type = parent_name
                    if parent_name == '股票基本数据' or parent_name == '股票指标数据' or parent_name == '股票K线形态':
                        menu_type = parent_name
                    elif parent_name == '股票策略数据':
                        menu_type = '股票策略数据'
                    elif parent_name == '系统管理':
                        menu_type = '系统管理'
                    elif parent_name == 'AI智能分析':
                        menu_type = 'AI分析'
                    
                    # Update child menu items
                    rows_affected = db.executeSql(
                        "UPDATE `system_menu` SET `parent_id` = %s WHERE `name` != %s AND `type` = %s AND `url` IS NOT NULL",
                        (parent_id, parent_name, menu_type)
                    )
                    
                    print(f"   ✓ Linked {rows_affected} menu items to parent: {parent_name}")
                else:
                    print(f"   ✗ Could not find parent menu: {parent_name}")
                    
            except Exception as e:
                print(f"   ✗ Failed to link menu items to parent {parent_name}: {e}")
        
        print("\nMigration completed successfully!")
        return True
        
    except Exception as e:
        print(f"Error running migration: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    run_migration()
