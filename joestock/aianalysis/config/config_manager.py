"""
配置管理器模块

负责管理AI分析项目的配置文件和数据目录路径。
主要功能：
- 定位项目根目录、配置目录和数据目录
- 加载和保存JSON格式的配置文件
- 管理数据目录路径的设置和获取
- 确保必要的目录结构存在
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


class ConfigManager:
    """
    配置管理器类

    管理项目的配置文件和数据目录，提供配置的加载、保存和目录创建功能。
    配置文件位置：{project_root}/config/aianalysis_config.json
    默认数据目录：{project_root}/data
    """

    def __init__(self):
        # 项目根目录：向上四级到项目根目录（joe-stock）
        self.root_dir = Path(__file__).parent.parent.parent.parent
        # 配置文件目录
        self.config_dir = self.root_dir / "config"
        # 具体的配置文件路径
        self.config_file = self.config_dir / "aianalysis_config.json"
        # 内存中的配置字典
        self.config: Dict[str, Any] = {}
        # 默认数据目录
        self.default_data_dir = self.root_dir / "data"

    def load_settings(self) -> Dict[str, Any]:
        """
        从配置文件加载设置

        如果配置文件存在，则读取并解析JSON配置到self.config中。
        如果文件不存在或读取失败，返回空字典并记录错误日志。

        Returns:
            Dict[str, Any]: 加载的配置字典
        """
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    self.config = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load config file: {e}")

        return self.config

    def ensure_directories_exist(self):
        """
        确保必要的目录存在

        创建数据目录和缓存目录，确保后续操作不会因目录不存在而失败。
        创建的目录：
        - 数据目录：get_data_dir()返回的路径
        - 缓存目录：数据目录下的cache子目录
        """
        data_dir = self.get_data_dir()
        os.makedirs(data_dir, exist_ok=True)

        # 确保缓存目录存在
        cache_dir = os.path.join(data_dir, "cache")
        os.makedirs(cache_dir, exist_ok=True)

    def set_data_dir(self, path: str):
        """
        设置数据目录路径

        将数据目录路径保存到配置中，并立即持久化到配置文件。

        Args:
            path (str): 数据目录的路径
        """
        self.config["data_dir"] = path
        self._save_config()

    def get_data_dir(self) -> str:
        """
        获取数据目录路径

        优先从配置中获取data_dir，如果不存在则使用默认数据目录。

        Returns:
            str: 数据目录路径
        """
        return self.config.get("data_dir", str(self.default_data_dir))

    def _save_config(self):
        """
        保存配置到文件

        将当前的配置字典保存到JSON文件中。
        如果配置目录不存在，会先创建配置目录。
        """
        self.config_dir.mkdir(parents=True, exist_ok=True)
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            logger.error(f"Failed to save config file: {e}")


# 全局配置管理器实例，方便在模块中直接使用
config_manager = ConfigManager()