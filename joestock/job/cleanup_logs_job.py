#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
日志清理任务
每周执行一次，清理过期的日志文件
"""

import os
import logging
import sys
import glob
from datetime import datetime, timedelta

# 在项目运行时，临时将项目路径添加到环境变量
cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)

log_path = os.path.join(cpath_current, 'log')
if not os.path.exists(log_path):
    os.makedirs(log_path)

# 设置日志记录
cleanup_log_file = os.path.join(log_path, 'log_cleanup.log')
logging.basicConfig(
    format='%(asctime)s %(levelname)s: %(message)s',
    filename=cleanup_log_file,
    level=logging.INFO
)
logger = logging.getLogger(__name__)

__author__ = 'system'
__date__ = '2024/12/19'


def cleanup_old_logs(log_directory, days_to_keep=7):
    """
    清理指定天数之前的日志文件
    
    Args:
        log_directory: 日志目录路径
        days_to_keep: 保留最近多少天的日志，默认7天
    """
    if not os.path.exists(log_directory):
        logger.warning(f"日志目录不存在: {log_directory}")
        return
    
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    deleted_count = 0
    freed_space = 0
    
    logger.info(f"开始清理日志目录: {log_directory}")
    logger.info(f"保留最近 {days_to_keep} 天的日志，删除 {cutoff_date.strftime('%Y-%m-%d')} 之前的日志")
    
    # 遍历日志目录中的所有文件
    for root, dirs, files in os.walk(log_directory):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                # 获取文件的修改时间
                file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                
                # 如果文件修改时间早于截止日期，则删除
                if file_mtime < cutoff_date:
                    file_size = os.path.getsize(file_path)
                    os.remove(file_path)
                    deleted_count += 1
                    freed_space += file_size
                    logger.info(f"已删除: {file_path} (修改时间: {file_mtime.strftime('%Y-%m-%d %H:%M:%S')}, 大小: {file_size} bytes)")
            except Exception as e:
                logger.error(f"删除文件失败: {file_path}, 错误: {str(e)}")
    
    logger.info(f"日志清理完成: 删除了 {deleted_count} 个文件，释放空间 {freed_space / 1024 / 1024:.2f} MB")


def cleanup_rotated_logs(log_directory, max_backups=10):
    """
    清理轮转日志的旧备份文件
    
    Args:
        log_directory: 日志目录路径
        max_backups: 保留的最大备份数量，默认10个
    """
    if not os.path.exists(log_directory):
        return
    
    logger.info(f"开始清理轮转日志备份，保留最近 {max_backups} 个备份")
    
    # 查找所有可能的轮转日志文件（如 *.log.1, *.log.2 等）
    rotated_patterns = [
        os.path.join(log_directory, '*.log.*'),
        os.path.join(log_directory, '*.log.*.*'),
    ]
    
    deleted_count = 0
    freed_space = 0
    
    for pattern in rotated_patterns:
        rotated_files = glob.glob(pattern)
        # 按修改时间排序，最新的在前
        rotated_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        
        # 删除超出保留数量的备份文件
        if len(rotated_files) > max_backups:
            for file_path in rotated_files[max_backups:]:
                try:
                    file_size = os.path.getsize(file_path)
                    os.remove(file_path)
                    deleted_count += 1
                    freed_space += file_size
                    logger.info(f"已删除轮转备份: {file_path} (大小: {file_size} bytes)")
                except Exception as e:
                    logger.error(f"删除轮转备份失败: {file_path}, 错误: {str(e)}")
    
    if deleted_count > 0:
        logger.info(f"轮转日志清理完成: 删除了 {deleted_count} 个备份文件，释放空间 {freed_space / 1024 / 1024:.2f} MB")


def main():
    """主函数"""
    start_time = datetime.now()
    logger.info("=" * 60)
    logger.info(f"日志清理任务开始执行: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)
    
    try:
        # 清理主日志目录 (joestock/log/)
        main_log_dir = os.path.join(cpath_current, 'log')
        cleanup_old_logs(main_log_dir, days_to_keep=7)
        cleanup_rotated_logs(main_log_dir, max_backups=10)
        
        # 清理项目根目录的日志目录 (logs/)
        root_log_dir = os.path.join(cpath, 'logs')
        if os.path.exists(root_log_dir):
            cleanup_old_logs(root_log_dir, days_to_keep=7)
            cleanup_rotated_logs(root_log_dir, max_backups=10)
        
        # 清理tradingagents日志目录
        tradingagents_log_dir = os.path.join(cpath_current, 'tradingagents', 'logs')
        if os.path.exists(tradingagents_log_dir):
            cleanup_old_logs(tradingagents_log_dir, days_to_keep=7)
            cleanup_rotated_logs(tradingagents_log_dir, max_backups=10)
        
        elapsed_time = (datetime.now() - start_time).total_seconds()
        logger.info("=" * 60)
        logger.info(f"日志清理任务执行完成，耗时: {elapsed_time:.2f} 秒")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"日志清理任务执行失败: {str(e)}", exc_info=True)
        raise


if __name__ == '__main__':
    main()

