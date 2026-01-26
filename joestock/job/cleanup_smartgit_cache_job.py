#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
清理 SmartGit 缓存任务
清除 SmartGit 的缓存文件，包括日志、临时文件等
"""

import os
import sys
import shutil
import logging
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_smartgit_cache_dirs():
    """
    获取 SmartGit 缓存目录路径
    
    Returns:
        list: SmartGit 缓存目录路径列表
    """
    cache_dirs = []
    
    # Windows 上的 SmartGit 缓存位置
    appdata = os.getenv('APPDATA')
    localappdata = os.getenv('LOCALAPPDATA')
    
    if appdata:
        smartgit_appdata = Path(appdata) / 'syntevo' / 'SmartGit'
        if smartgit_appdata.exists():
            cache_dirs.append(smartgit_appdata)
    
    if localappdata:
        smartgit_localappdata = Path(localappdata) / 'syntevo' / 'SmartGit'
        if smartgit_localappdata.exists():
            cache_dirs.append(smartgit_localappdata)
    
    return cache_dirs


def cleanup_smartgit_cache(cache_dir: Path, dry_run: bool = False):
    """
    清理 SmartGit 缓存目录
    
    Args:
        cache_dir: SmartGit 缓存目录路径
        dry_run: 是否为试运行模式（不实际删除）
    
    Returns:
        tuple: (删除的文件数, 释放的空间大小(字节))
    """
    if not cache_dir.exists():
        logger.warning(f"缓存目录不存在: {cache_dir}")
        return 0, 0
    
    logger.info(f"开始清理 SmartGit 缓存目录: {cache_dir}")
    if dry_run:
        logger.info("试运行模式：不会实际删除文件")
    
    deleted_count = 0
    deleted_size = 0
    
    try:
        # 需要清理的缓存子目录和文件
        cache_items = [
            'logs',           # 日志目录
            'cache',          # 缓存目录
            'tmp',            # 临时文件目录
            'index',          # 索引目录
            '*.log',          # 日志文件
            '*.tmp',          # 临时文件
        ]
        
        # 清理子目录
        for item_name in ['logs', 'cache', 'tmp', 'index']:
            item_path = cache_dir / item_name
            if item_path.exists() and item_path.is_dir():
                size = sum(f.stat().st_size for f in item_path.rglob('*') if f.is_file())
                if not dry_run:
                    shutil.rmtree(item_path)
                    logger.info(f"删除目录: {item_path} ({size / 1024 / 1024:.2f} MB)")
                else:
                    logger.info(f"[试运行] 将删除目录: {item_path} ({size / 1024 / 1024:.2f} MB)")
                deleted_count += 1
                deleted_size += size
        
        # 清理根目录下的日志和临时文件
        for pattern in ['*.log', '*.tmp']:
            for file_path in cache_dir.glob(pattern):
                if file_path.is_file():
                    size = file_path.stat().st_size
                    if not dry_run:
                        file_path.unlink()
                        logger.info(f"删除文件: {file_path} ({size / 1024:.2f} KB)")
                    else:
                        logger.info(f"[试运行] 将删除文件: {file_path} ({size / 1024:.2f} KB)")
                    deleted_count += 1
                    deleted_size += size
        
        # 清理版本特定的缓存目录（如 SmartGit-20.1, SmartGit-21.1 等）
        for item in cache_dir.iterdir():
            if item.is_dir() and item.name.startswith('SmartGit-'):
                # 检查是否是版本目录，清理其中的缓存
                for sub_item in ['logs', 'cache', 'tmp']:
                    sub_path = item / sub_item
                    if sub_path.exists() and sub_path.is_dir():
                        size = sum(f.stat().st_size for f in sub_path.rglob('*') if f.is_file())
                        if not dry_run:
                            shutil.rmtree(sub_path)
                            logger.info(f"删除版本缓存目录: {sub_path} ({size / 1024 / 1024:.2f} MB)")
                        else:
                            logger.info(f"[试运行] 将删除版本缓存目录: {sub_path} ({size / 1024 / 1024:.2f} MB)")
                        deleted_count += 1
                        deleted_size += size
        
        logger.info(f"缓存清理完成: 删除 {deleted_count} 个项目，释放 {deleted_size / 1024 / 1024:.2f} MB 空间")
        
    except Exception as e:
        logger.error(f"清理缓存时出错: {e}", exc_info=True)
        raise
    
    return deleted_count, deleted_size


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="清理 SmartGit 缓存")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="试运行模式，不实际删除文件"
    )
    parser.add_argument(
        "--cache-dir",
        type=str,
        default=None,
        help="SmartGit 缓存目录路径（默认: 自动检测）"
    )
    
    args = parser.parse_args()
    
    start_time = datetime.now()
    logger.info("=" * 60)
    logger.info(f"SmartGit 缓存清理任务开始: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)
    
    try:
        total_deleted = 0
        total_size = 0
        
        if args.cache_dir:
            # 使用指定的缓存目录
            cache_dir = Path(args.cache_dir).absolute()
            if cache_dir.exists():
                deleted, size = cleanup_smartgit_cache(cache_dir, dry_run=args.dry_run)
                total_deleted += deleted
                total_size += size
            else:
                logger.warning(f"指定的缓存目录不存在: {cache_dir}")
        else:
            # 自动检测 SmartGit 缓存目录
            cache_dirs = get_smartgit_cache_dirs()
            if not cache_dirs:
                logger.warning("未找到 SmartGit 缓存目录")
                logger.info("请确保 SmartGit 已安装，或使用 --cache-dir 参数指定缓存目录")
            else:
                for cache_dir in cache_dirs:
                    logger.info(f"处理缓存目录: {cache_dir}")
                    deleted, size = cleanup_smartgit_cache(cache_dir, dry_run=args.dry_run)
                    total_deleted += deleted
                    total_size += size
        
        elapsed_time = (datetime.now() - start_time).total_seconds()
        logger.info("=" * 60)
        logger.info(f"SmartGit 缓存清理任务完成")
        logger.info(f"总计: 删除 {total_deleted} 个项目，释放 {total_size / 1024 / 1024:.2f} MB 空间")
        logger.info(f"耗时: {elapsed_time:.2f} 秒")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"SmartGit 缓存清理任务执行失败: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
