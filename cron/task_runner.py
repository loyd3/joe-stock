#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
统一的定时任务执行器
支持从配置文件读取任务配置并执行
"""

import os
import sys
import json
import subprocess
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TaskRunner:
    """定时任务执行器"""
    
    def __init__(self, config_file: str = None, task_name: str = None):
        """
        初始化任务执行器
        
        Args:
            config_file: 配置文件路径，默认为 cron/tasks.json
            task_name: 要执行的任务名称，如果为None则从命令行参数获取
        """
        # 获取项目根目录
        self.project_root = Path(__file__).parent.parent.absolute()
        
        # 配置文件路径
        if config_file is None:
            config_file = self.project_root / "cron" / "tasks.json"
        else:
            config_file = Path(config_file).absolute()
        
        self.config_file = config_file
        self.config = self._load_config()
        
        # 任务名称
        if task_name is None:
            if len(sys.argv) > 1:
                task_name = sys.argv[1]
            else:
                raise ValueError("请指定要执行的任务名称")
        
        self.task_name = task_name
        self.task_config = self._get_task_config()
        
        # 设置环境变量
        self._setup_environment()
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        if not self.config_file.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_file}")
        
        with open(self.config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 替换环境变量（使用递归方式处理嵌套字典）
        def replace_vars(obj):
            if isinstance(obj, dict):
                return {k: replace_vars(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [replace_vars(item) for item in obj]
            elif isinstance(obj, str):
                return obj.replace("${PROJECT_PATH}", str(self.project_root)).replace("${PYTHON_PATH}", sys.executable)
            else:
                return obj
        
        config = replace_vars(config)
        
        return config
    
    def _get_task_config(self) -> Dict[str, Any]:
        """获取任务配置"""
        tasks = self.config.get("tasks", {})
        if self.task_name not in tasks:
            raise ValueError(f"任务 '{self.task_name}' 不存在。可用任务: {', '.join(tasks.keys())}")
        
        task_config = tasks[self.task_name]
        if not task_config.get("enabled", False):
            logger.warning(f"任务 '{self.task_name}' 未启用，跳过执行")
            sys.exit(0)
        
        return task_config
    
    def _setup_environment(self):
        """设置环境变量"""
        os.environ["PROJECT_PATH"] = str(self.project_root)
        os.environ["PYTHON_PATH"] = sys.executable
    
    def _get_script_path(self) -> Path:
        """获取脚本路径"""
        script = self.task_config.get("script")
        if not script:
            raise ValueError(f"任务 '{self.task_name}' 未配置脚本路径")
        
        script_path = self.project_root / script
        if not script_path.exists():
            raise FileNotFoundError(f"脚本文件不存在: {script_path}")
        
        return script_path
    
    def _execute_custom_action(self) -> bool:
        """执行自定义操作"""
        custom_action = self.task_config.get("custom_action")
        if not custom_action:
            return True
        
        action_type = custom_action.get("type")
        if action_type == "shell":
            command = custom_action.get("command", "")
            # 替换环境变量
            command = command.replace("${PROJECT_PATH}", str(self.project_root))
            
            logger.info(f"执行自定义shell命令: {command}")
            try:
                result = subprocess.run(
                    command,
                    shell=True,
                    cwd=self.project_root,
                    check=True,
                    capture_output=True,
                    text=True
                )
                logger.info(f"自定义命令执行成功: {result.stdout}")
                return True
            except subprocess.CalledProcessError as e:
                logger.error(f"自定义命令执行失败: {e.stderr}")
                return False
        
        return True
    
    def _execute_script(self) -> int:
        """执行Python脚本"""
        script_path = self._get_script_path()
        python_path = sys.executable
        
        # 构建命令
        cmd = [python_path, str(script_path)]
        
        # 添加配置文件中的脚本参数（如果有）
        script_args = self.task_config.get("script_args", [])
        if script_args:
            cmd.extend(script_args)
        
        # 添加额外参数（如果有，命令行参数优先）
        if len(sys.argv) > 2:
            cmd.extend(sys.argv[2:])
        
        logger.info(f"执行任务: {self.task_name}")
        logger.info(f"脚本路径: {script_path}")
        logger.info(f"命令: {' '.join(cmd)}")
        
        try:
            # 执行脚本
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                timeout=self.task_config.get("timeout", 3600),
                check=False
            )
            
            return result.returncode
        except subprocess.TimeoutExpired:
            logger.error(f"任务执行超时（超过 {self.task_config.get('timeout', 3600)} 秒）")
            return 1
        except Exception as e:
            logger.error(f"任务执行失败: {e}", exc_info=True)
            return 1
    
    def _retry_task(self) -> int:
        """重试执行任务"""
        retry_config = self.task_config.get("retry", {})
        if not retry_config.get("enabled", False):
            return self._execute_script()
        
        max_retries = retry_config.get("max_retries", 3)
        retry_delay = retry_config.get("retry_delay", 300)
        
        for attempt in range(max_retries + 1):
            if attempt > 0:
                logger.info(f"第 {attempt} 次重试（共 {max_retries} 次）")
                time.sleep(retry_delay)
            
            returncode = self._execute_script()
            if returncode == 0:
                if attempt > 0:
                    logger.info(f"任务在第 {attempt} 次重试后成功")
                return 0
        
        logger.error(f"任务执行失败，已重试 {max_retries} 次")
        return 1
    
    def _write_log(self, success: bool):
        """写入执行日志"""
        log_dir = Path(self.config.get("log_dir", self.project_root / "logs"))
        log_dir.mkdir(parents=True, exist_ok=True)
        
        log_file = log_dir / self.task_config.get("log_file", "cron.log")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        status = "SUCCESS" if success else "FAILED"
        
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {self.task_name} - {status}\n")
    
    def run(self) -> int:
        """运行任务"""
        start_time = time.time()
        
        try:
            # 执行自定义操作（如果有）
            if not self._execute_custom_action():
                self._write_log(False)
                return 1
            
            # 执行脚本（带重试）
            returncode = self._retry_task()
            
            # 记录日志
            success = (returncode == 0)
            self._write_log(success)
            
            elapsed_time = time.time() - start_time
            if success:
                logger.info(f"任务 '{self.task_name}' 执行成功，耗时 {elapsed_time:.2f} 秒")
            else:
                logger.error(f"任务 '{self.task_name}' 执行失败，耗时 {elapsed_time:.2f} 秒")
            
            return returncode
            
        except Exception as e:
            logger.error(f"任务执行异常: {e}", exc_info=True)
            self._write_log(False)
            return 1


def main():
    """主函数"""
    try:
        runner = TaskRunner()
        sys.exit(runner.run())
    except Exception as e:
        logger.error(f"任务执行器启动失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

