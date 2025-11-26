#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
清理过期的评估结果任务
定期清理 eval_results 目录中过期的评估结果文件
（因为评估结果已经保存在数据库中）
"""

import os
import sys
import shutil
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Tuple

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_directory_size(directory: Path) -> int:
    """计算目录大小（字节）"""
    total_size = 0
    try:
        for dirpath, dirnames, filenames in os.walk(directory):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                if os.path.exists(filepath):
                    total_size += os.path.getsize(filepath)
    except Exception as e:
        logger.warning(f"计算目录大小失败 {directory}: {e}")
    return total_size


def get_file_modification_time(file_path: Path) -> datetime:
    """获取文件的最后修改时间"""
    try:
        return datetime.fromtimestamp(file_path.stat().st_mtime)
    except Exception:
        return datetime.now()


def cleanup_old_eval_results(
    eval_results_dir: Path,
    days_to_keep: int = 30,
    dry_run: bool = False
) -> Tuple[int, int, int]:
    """
    清理过期的评估结果
    
    Args:
        eval_results_dir: 评估结果目录路径
        days_to_keep: 保留最近N天的结果（默认30天）
        dry_run: 是否为试运行模式（不实际删除）
    
    Returns:
        (删除的目录数, 删除的文件数, 释放的空间字节数)
    """
    if not eval_results_dir.exists():
        logger.warning(f"评估结果目录不存在: {eval_results_dir}")
        return 0, 0, 0
    
    logger.info(f"开始清理评估结果目录: {eval_results_dir}")
    logger.info(f"保留最近 {days_to_keep} 天的结果")
    if dry_run:
        logger.info("⚠️  试运行模式：不会实际删除文件")
    
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    deleted_dirs = 0
    deleted_files = 0
    freed_space = 0
    
    try:
        # 遍历所有股票代码目录
        for stock_dir in eval_results_dir.iterdir():
            if not stock_dir.is_dir():
                continue
            
            stock_code = stock_dir.name
            logger.debug(f"检查股票代码目录: {stock_code}")
            
            # 查找日志文件
            log_file = stock_dir / "TradingAgentsStrategy_logs" / "full_states_log.json"
            
            if not log_file.exists():
                # 如果日志文件不存在，检查目录的最后修改时间
                dir_mtime = get_file_modification_time(stock_dir)
                if dir_mtime < cutoff_date:
                    # 计算目录大小
                    dir_size = get_directory_size(stock_dir)
                    
                    if dry_run:
                        logger.info(f"[试运行] 将删除目录: {stock_dir} (最后修改: {dir_mtime.strftime('%Y-%m-%d')}, 大小: {dir_size / 1024 / 1024:.2f} MB)")
                    else:
                        try:
                            shutil.rmtree(stock_dir)
                            deleted_dirs += 1
                            deleted_files += 1  # 目录也算一个
                            freed_space += dir_size
                            logger.info(f"✅ 删除过期目录: {stock_code} (最后修改: {dir_mtime.strftime('%Y-%m-%d')}, 释放: {dir_size / 1024 / 1024:.2f} MB)")
                        except Exception as e:
                            logger.error(f"❌ 删除目录失败 {stock_dir}: {e}")
                continue
            
            # 检查日志文件的最后修改时间
            file_mtime = get_file_modification_time(log_file)
            
            if file_mtime < cutoff_date:
                # 计算目录大小
                dir_size = get_directory_size(stock_dir)
                
                if dry_run:
                    logger.info(f"[试运行] 将删除: {stock_code} (最后修改: {file_mtime.strftime('%Y-%m-%d')}, 大小: {dir_size / 1024 / 1024:.2f} MB)")
                else:
                    try:
                        shutil.rmtree(stock_dir)
                        deleted_dirs += 1
                        deleted_files += 1
                        freed_space += dir_size
                        logger.info(f"✅ 删除过期评估结果: {stock_code} (最后修改: {file_mtime.strftime('%Y-%m-%d')}, 释放: {dir_size / 1024 / 1024:.2f} MB)")
                    except Exception as e:
                        logger.error(f"❌ 删除失败 {stock_dir}: {e}")
            else:
                logger.debug(f"保留: {stock_code} (最后修改: {file_mtime.strftime('%Y-%m-%d')})")
        
        # 总结
        if dry_run:
            logger.info(f"[试运行] 将删除 {deleted_dirs} 个目录，释放 {freed_space / 1024 / 1024:.2f} MB 空间")
        else:
            logger.info(f"清理完成: 删除 {deleted_dirs} 个目录，释放 {freed_space / 1024 / 1024:.2f} MB 空间")
        
        return deleted_dirs, deleted_files, freed_space
        
    except Exception as e:
        logger.error(f"清理评估结果时出错: {e}", exc_info=True)
        raise


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="清理过期的评估结果")
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="保留最近N天的结果（默认: 30）"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="试运行模式，不实际删除文件"
    )
    parser.add_argument(
        "--eval-dir",
        type=str,
        default=None,
        help="评估结果目录路径（默认: 项目根目录/eval_results）"
    )
    
    args = parser.parse_args()
    
    # 确定评估结果目录
    if args.eval_dir:
        eval_results_dir = Path(args.eval_dir).absolute()
    else:
        eval_results_dir = project_root / "eval_results"
    
    # 执行清理
    try:
        deleted_dirs, deleted_files, freed_space = cleanup_old_eval_results(
            eval_results_dir=eval_results_dir,
            days_to_keep=args.days,
            dry_run=args.dry_run
        )
        
        if not args.dry_run:
            logger.info(f"清理任务完成: 删除 {deleted_dirs} 个目录，释放 {freed_space / 1024 / 1024:.2f} MB 空间")
        
        return 0
    except Exception as e:
        logger.error(f"清理任务失败: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())

