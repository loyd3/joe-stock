#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将 JSON 配置文件迁移到数据库的脚本
"""

import json
import logging
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))))

from joestock.core.spider.config_manager import get_config_manager
from joestock.lib.storage.file_store import FileStore
from joestock.lib.utils.os_main import get_abs_file_path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def migrate_json_to_db(json_file_path: str, script_name: str = None):
    """
    将 JSON 配置文件迁移到数据库
    
    Args:
        json_file_path: JSON 配置文件路径
        script_name: 爬虫脚本名称（如果不提供，则从 JSON 文件中的 script_name 读取）
    """
    try:
        # 读取 JSON 文件
        absolute_file_path = get_abs_file_path(json_file_path)
        if not os.path.exists(absolute_file_path):
            logger.error(f"JSON 文件不存在: {absolute_file_path}")
            return False
        
        file_store = FileStore(absolute_file_path)
        config = file_store.read()
        
        if not isinstance(config, dict):
            logger.error(f"JSON 文件格式错误: {absolute_file_path}")
            return False
        
        # 获取 script_name
        if not script_name:
            script_name = config.get('script_name')
            if not script_name:
                logger.error("JSON 配置中缺少 script_name 字段")
                return False
        
        logger.info(f"开始迁移配置: {script_name}")
        
        # 转换配置格式
        # 将 stored_search_keys 转换为 search_conditions 格式
        if 'stored_search_keys' in config:
            stored_keys = config.get('stored_search_keys', [])
            # 同时保留 stored_search_keys 和 search_conditions
            config['stored_search_keys'] = stored_keys
            # 如果没有 search_conditions，从 stored_search_keys 创建
            if 'search_conditions' not in config:
                config['search_conditions'] = [
                    {
                        'name': key.get('name', ''),
                        'value': key.get('value', ''),
                        'period': key.get('period', '1mo')
                    }
                    for key in stored_keys if key.get('isSelected', True)
                ]
        
        # 保存到数据库
        config_manager = get_config_manager()
        success = config_manager.save_config(config)
        
        if success:
            logger.info(f"配置迁移成功: {script_name}")
            return True
        else:
            logger.error(f"配置迁移失败: {script_name}")
            return False
            
    except Exception as e:
        logger.error(f"迁移配置时发生错误: {e}", exc_info=True)
        return False


def migrate_all_json_files(scripts_dir: str = 'joestock/core/spider/scripts'):
    """
    迁移指定目录下的所有 JSON 配置文件
    
    Args:
        scripts_dir: 脚本目录路径
    """
    try:
        absolute_dir = get_abs_file_path(scripts_dir)
        if not os.path.exists(absolute_dir):
            logger.warning(f"目录不存在: {absolute_dir}")
            return
        
        json_files = [f for f in os.listdir(absolute_dir) if f.endswith('.json')]
        
        if not json_files:
            logger.info(f"目录中没有找到 JSON 文件: {absolute_dir}")
            return
        
        logger.info(f"找到 {len(json_files)} 个 JSON 文件，开始迁移...")
        
        success_count = 0
        for json_file in json_files:
            json_path = os.path.join(scripts_dir, json_file)
            script_name = json_file.replace('.json', '')
            
            if migrate_json_to_db(json_path, script_name):
                success_count += 1
        
        logger.info(f"迁移完成: 成功 {success_count}/{len(json_files)}")
        
    except Exception as e:
        logger.error(f"批量迁移时发生错误: {e}", exc_info=True)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='将 JSON 配置文件迁移到数据库')
    parser.add_argument('--file', '-f', type=str, help='JSON 配置文件路径')
    parser.add_argument('--script-name', '-n', type=str, help='爬虫脚本名称')
    parser.add_argument('--all', '-a', action='store_true', help='迁移所有 JSON 文件')
    parser.add_argument('--dir', '-d', type=str, default='joestock/core/spider/scripts', 
                        help='脚本目录路径（默认: joestock/core/spider/scripts）')
    
    args = parser.parse_args()
    
    if args.all:
        migrate_all_json_files(args.dir)
    elif args.file:
        migrate_json_to_db(args.file, args.script_name)
    else:
        parser.print_help()

