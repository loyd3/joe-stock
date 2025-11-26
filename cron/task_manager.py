#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
定时任务管理器
用于列出、启用、禁用和管理定时任务
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime


class TaskManager:
    """定时任务管理器"""
    
    def __init__(self, config_file: str = None):
        """初始化任务管理器"""
        self.project_root = Path(__file__).parent.parent.absolute()
        
        if config_file is None:
            config_file = self.project_root / "cron" / "tasks.json"
        else:
            config_file = Path(config_file).absolute()
        
        self.config_file = config_file
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        if not self.config_file.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_file}")
        
        with open(self.config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _save_config(self):
        """保存配置文件"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)
    
    def list_tasks(self):
        """列出所有任务"""
        tasks = self.config.get("tasks", {})
        
        print("\n" + "=" * 80)
        print(f"{'任务名称':<20} {'状态':<10} {'计划':<20} {'描述':<30}")
        print("=" * 80)
        
        for task_name, task_config in tasks.items():
            enabled = "✓ 启用" if task_config.get("enabled", False) else "✗ 禁用"
            schedule = task_config.get("schedule", "N/A")
            description = task_config.get("description", "")
            
            print(f"{task_name:<20} {enabled:<10} {schedule:<20} {description:<30}")
        
        print("=" * 80 + "\n")
    
    def show_task(self, task_name: str):
        """显示任务详情"""
        tasks = self.config.get("tasks", {})
        
        if task_name not in tasks:
            print(f"错误: 任务 '{task_name}' 不存在")
            return
        
        task_config = tasks[task_name]
        
        print(f"\n任务详情: {task_name}")
        print("=" * 80)
        print(f"名称:        {task_config.get('name', 'N/A')}")
        print(f"描述:        {task_config.get('description', 'N/A')}")
        print(f"状态:        {'启用' if task_config.get('enabled', False) else '禁用'}")
        print(f"计划:        {task_config.get('schedule', 'N/A')}")
        print(f"脚本:        {task_config.get('script', 'N/A')}")
        print(f"日志文件:    {task_config.get('log_file', 'N/A')}")
        print(f"超时时间:    {task_config.get('timeout', 'N/A')} 秒")
        
        retry = task_config.get('retry', {})
        print(f"重试:        {'启用' if retry.get('enabled', False) else '禁用'}")
        if retry.get('enabled', False):
            print(f"  最大重试:  {retry.get('max_retries', 0)} 次")
            print(f"  重试延迟: {retry.get('retry_delay', 0)} 秒")
        
        custom_action = task_config.get('custom_action')
        if custom_action:
            print(f"自定义操作:  {custom_action.get('type', 'N/A')}")
            if custom_action.get('type') == 'shell':
                print(f"  命令:      {custom_action.get('command', 'N/A')}")
        
        print("=" * 80 + "\n")
    
    def enable_task(self, task_name: str):
        """启用任务"""
        tasks = self.config.get("tasks", {})
        
        if task_name not in tasks:
            print(f"错误: 任务 '{task_name}' 不存在")
            return
        
        tasks[task_name]["enabled"] = True
        self._save_config()
        print(f"任务 '{task_name}' 已启用")
    
    def disable_task(self, task_name: str):
        """禁用任务"""
        tasks = self.config.get("tasks", {})
        
        if task_name not in tasks:
            print(f"错误: 任务 '{task_name}' 不存在")
            return
        
        tasks[task_name]["enabled"] = False
        self._save_config()
        print(f"任务 '{task_name}' 已禁用")
    
    def generate_crontab(self, output_file: str = None):
        """生成 crontab 配置"""
        tasks = self.config.get("tasks", {})
        project_path = self.config.get("project_path", "${PROJECT_PATH}")
        python_path = self.config.get("python_path", "${PYTHON_PATH}")
        
        lines = [
            "# joestock 定时任务配置",
            "# 自动生成于: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "",
            "# 设置环境变量",
            "SHELL=/bin/sh",
            f"PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin",
            "",
        ]
        
        for task_name, task_config in tasks.items():
            if not task_config.get("enabled", False):
                continue
            
            schedule = task_config.get("schedule", "")
            log_file = task_config.get("log_file", "cron.log")
            log_dir = self.config.get("log_dir", "${PROJECT_PATH}/logs")
            
            # 构建命令
            script_path = Path(__file__).parent / "task_runner.py"
            cmd = f"{python_path} {script_path} {task_name}"
            
            # 构建日志路径
            log_path = f"{log_dir}/{log_file}"
            
            # 添加注释
            description = task_config.get("description", "")
            lines.append(f"# {description}")
            lines.append(f"{schedule} {cmd} >> {log_path} 2>&1")
            lines.append("")
        
        crontab_content = "\n".join(lines)
        
        if output_file:
            output_path = Path(output_file)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(crontab_content)
            print(f"crontab 配置已生成: {output_path}")
        else:
            print(crontab_content)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="定时任务管理器")
    parser.add_argument(
        "action",
        choices=["list", "show", "enable", "disable", "crontab"],
        help="操作类型"
    )
    parser.add_argument(
        "task_name",
        nargs="?",
        help="任务名称（show/enable/disable 时需要）"
    )
    parser.add_argument(
        "--config",
        help="配置文件路径（默认: cron/tasks.json）"
    )
    parser.add_argument(
        "--output",
        help="输出文件路径（crontab 命令使用）"
    )
    
    args = parser.parse_args()
    
    try:
        manager = TaskManager(config_file=args.config)
        
        if args.action == "list":
            manager.list_tasks()
        elif args.action == "show":
            if not args.task_name:
                print("错误: 请指定任务名称")
                sys.exit(1)
            manager.show_task(args.task_name)
        elif args.action == "enable":
            if not args.task_name:
                print("错误: 请指定任务名称")
                sys.exit(1)
            manager.enable_task(args.task_name)
        elif args.action == "disable":
            if not args.task_name:
                print("错误: 请指定任务名称")
                sys.exit(1)
            manager.disable_task(args.task_name)
        elif args.action == "crontab":
            manager.generate_crontab(output_file=args.output)
    
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

