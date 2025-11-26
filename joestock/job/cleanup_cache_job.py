#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
清理缓存数据任务
每月执行，清理过期的缓存文件
"""

import os
import sys
import shutil
import logging
from pathlib import Path
from datetime import datetime, timedelta

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def cleanup_cache(cache_dir: Path, days_to_keep: int = 3):
    """
    清理缓存目录
    
    Args:
        cache_dir: 缓存目录路径
        days_to_keep: 保留最近N天的缓存
    """
    if not cache_dir.exists():
        logger.warning(f"缓存目录不存在: {cache_dir}")
        return
    
    logger.info(f"开始清理缓存目录: {cache_dir}")
    logger.info(f"保留最近 {days_to_keep} 天的缓存")
    
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    deleted_count = 0
    deleted_size = 0
    
    try:
        # 遍历缓存目录
        for item in cache_dir.iterdir():
            if not item.is_dir():
                continue
            
            try:
                # 尝试从目录名解析日期（格式：YYYYMM）
                dir_date = datetime.strptime(item.name, "%Y%m")
                
                # 如果目录日期早于截止日期，删除整个目录
                if dir_date < cutoff_date:
                    size = sum(f.stat().st_size for f in item.rglob('*') if f.is_file())
                    shutil.rmtree(item)
                    deleted_count += 1
                    deleted_size += size
                    logger.info(f"删除过期缓存目录: {item.name} ({size / 1024 / 1024:.2f} MB)")
            except ValueError:
                # 如果目录名不是日期格式，跳过
                logger.debug(f"跳过非日期格式目录: {item.name}")
                continue
        
        logger.info(f"缓存清理完成: 删除 {deleted_count} 个目录，释放 {deleted_size / 1024 / 1024:.2f} MB 空间")
        
    except Exception as e:
        logger.error(f"清理缓存时出错: {e}", exc_info=True)
        raise


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="清理过期的缓存数据")
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="保留最近N天的缓存（默认: 30）"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="试运行模式，不实际删除文件"
    )
    parser.add_argument(
        "--cache-dir",
        type=str,
        default=None,
        help="缓存目录路径（默认: 项目根目录/joestock/cache/hist）"
    )
    
    args = parser.parse_args()
    
    # 获取缓存目录
    if args.cache_dir:
        cache_dir = Path(args.cache_dir).absolute()
    else:
        cache_dir = project_root / "joestock" / "cache" / "hist"
    
    # 清理缓存
    cleanup_cache(cache_dir, days_to_keep=args.days)
    
    logger.info("缓存清理任务完成")


if __name__ == "__main__":
    main()

