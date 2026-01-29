#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ollama 服务管理器
用于自动启动和管理本地 Ollama 服务
"""

import os
import sys
import subprocess
import time
import requests
import logging
import platform
from typing import Optional, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)


class OllamaServiceManager:
    """Ollama 服务管理器"""
    
    def __init__(self, port: int = 11435, base_url: Optional[str] = None):
        """
        初始化 Ollama 服务管理器
        
        Args:
            port: Ollama 服务端口，默认 11435
            base_url: Ollama 服务基础 URL，如果不提供则使用默认值
        """
        self.port = port
        self.base_url = base_url or f"http://localhost:{port}"
        self.process: Optional[subprocess.Popen] = None
        self._check_ollama_installed()
    
    def _check_ollama_installed(self) -> bool:
        """检查 Ollama 是否已安装"""
        try:
            result = subprocess.run(
                ['ollama', '--version'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                logger.info(f"✅ Ollama 已安装: {result.stdout.strip()}")
                return True
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            logger.warning("⚠️ Ollama 未安装或不在 PATH 中")
            return False
        return False
    
    def is_service_running(self) -> bool:
        """
        检查 Ollama 服务是否正在运行
        
        Returns:
            bool: 如果服务正在运行返回 True
        """
        try:
            # 尝试连接健康检查端点
            response = requests.get(f"{self.base_url}/api/tags", timeout=2)
            return response.status_code == 200
        except (requests.exceptions.RequestException, requests.exceptions.Timeout):
            return False
    
    def start_service(self, auto_start: bool = True) -> bool:
        """
        启动 Ollama 服务
        
        Args:
            auto_start: 如果服务未运行，是否自动启动
            
        Returns:
            bool: 如果服务已运行或启动成功返回 True
        """
        # 检查服务是否已在运行
        if self.is_service_running():
            logger.info(f"✅ Ollama 服务已在运行: {self.base_url}")
            return True
        
        if not auto_start:
            logger.warning(f"⚠️ Ollama 服务未运行: {self.base_url}")
            return False
        
        # 检查 Ollama 是否已安装
        if not self._check_ollama_installed():
            logger.error("❌ Ollama 未安装，无法启动服务")
            logger.error("请访问 https://ollama.ai 下载并安装 Ollama")
            return False
        
        try:
            # 设置环境变量，指定端口
            env = os.environ.copy()
            env['OLLAMA_HOST'] = f"0.0.0.0:{self.port}"
            
            # 根据操作系统选择启动方式
            if platform.system() == 'Windows':
                # Windows: 使用 CREATE_NO_WINDOW 标志隐藏窗口
                creation_flags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
                self.process = subprocess.Popen(
                    ['ollama', 'serve'],
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=creation_flags
                )
            else:
                # Linux/Mac: 后台运行
                self.process = subprocess.Popen(
                    ['ollama', 'serve'],
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    start_new_session=True
                )
            
            logger.info(f"🚀 正在启动 Ollama 服务（端口: {self.port}），进程ID: {self.process.pid}")
            
            # 等待服务启动（最多等待 10 秒）
            max_wait = 10
            wait_interval = 0.5
            for _ in range(int(max_wait / wait_interval)):
                time.sleep(wait_interval)
                if self.is_service_running():
                    logger.info(f"✅ Ollama 服务启动成功: {self.base_url}")
                    return True
            
            logger.warning(f"⚠️ Ollama 服务启动超时，但进程已启动（PID: {self.process.pid}）")
            return True
            
        except Exception as e:
            logger.error(f"❌ 启动 Ollama 服务失败: {e}", exc_info=True)
            return False
    
    def stop_service(self) -> bool:
        """
        停止 Ollama 服务（仅停止由本管理器启动的进程）
        
        Returns:
            bool: 如果成功停止返回 True
        """
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
                logger.info("✅ Ollama 服务已停止")
                self.process = None
                return True
            except subprocess.TimeoutExpired:
                self.process.kill()
                logger.warning("⚠️ 强制终止 Ollama 服务进程")
                self.process = None
                return True
            except Exception as e:
                logger.error(f"❌ 停止 Ollama 服务失败: {e}")
                return False
        return True
    
    def get_available_models(self) -> list:
        """
        获取可用的 Ollama 模型列表
        
        Returns:
            list: 模型名称列表
        """
        if not self.is_service_running():
            logger.warning("⚠️ Ollama 服务未运行，无法获取模型列表")
            return []
        
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                data = response.json()
                models = [model.get('name', '') for model in data.get('models', [])]
                logger.info(f"📦 可用模型: {', '.join(models)}")
                return models
        except Exception as e:
            logger.error(f"❌ 获取模型列表失败: {e}")
        
        return []
    
    def pull_model(self, model_name: str) -> bool:
        """
        拉取指定的模型（如果不存在）
        
        Args:
            model_name: 模型名称（如 'qwen3:30b', 'qwen2.5'）
            
        Returns:
            bool: 如果成功拉取或模型已存在返回 True
        """
        if not self.is_service_running():
            logger.warning("⚠️ Ollama 服务未运行，无法拉取模型")
            return False
        
        # 检查模型是否已存在
        available_models = self.get_available_models()
        if model_name in available_models:
            logger.info(f"✅ 模型 {model_name} 已存在")
            return True
        
        try:
            logger.info(f"📥 正在拉取模型: {model_name}（这可能需要一些时间）...")
            response = requests.post(
                f"{self.base_url}/api/pull",
                json={'name': model_name},
                stream=True,
                timeout=300  # 5分钟超时
            )
            
            if response.status_code == 200:
                # 流式读取进度
                for line in response.iter_lines():
                    if line:
                        try:
                            data = response.json() if hasattr(response, 'json') else {}
                            status = data.get('status', '')
                            if status:
                                logger.debug(f"模型拉取进度: {status}")
                        except:
                            pass
                
                logger.info(f"✅ 模型 {model_name} 拉取完成")
                return True
            else:
                logger.error(f"❌ 拉取模型失败: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ 拉取模型失败: {e}")
            return False


# 全局服务管理器实例
_global_manager: Optional[OllamaServiceManager] = None


def try_start_ollama_at_startup() -> bool:
    """
    应用启动时按 AI 配置尝试自动启动 Ollama 服务。
    仅当默认 LLM 提供商为 ollama 或数据库中显式设置了 ollama_auto_start 为 true 时尝试启动。
    从 ai_config 读取配置（全局，user_id=None），失败时静默返回 False。
    
    Returns:
        bool: 若已启动或已在运行返回 True，否则 False
    """
    try:
        from joestock.lib.ai.config_manager import AIConfigManager
        default_provider = AIConfigManager.get_default_llm_provider(user_id=None)
        # 仅当用户显式配置了 Ollama 时才在启动时拉起服务（不采用默认值，避免未用 Ollama 时也启动）
        auto_start_val = AIConfigManager.get_config('ollama', 'auto_start', user_id=None, fallback_to_env=False, fallback_to_default=False)
        auto_start = auto_start_val and str(auto_start_val).lower() in ('true', '1', 'yes', 'on')
        if default_provider != 'ollama' and not auto_start:
            return False
        base_url = AIConfigManager.get_config('ollama', 'base_url', user_id=None, fallback_to_env=False, fallback_to_default=True) or 'http://localhost:11435'
        port = 11435
        if 'localhost:' in base_url:
            try:
                port_str = base_url.split('localhost:')[1].split('/')[0]
                port = int(port_str)
            except Exception:
                pass
        manager = get_ollama_service_manager(port=port, auto_start=True)
        if manager.is_service_running():
            logger.info(f"✅ 启动时已就绪: Ollama 服务运行于 {manager.base_url}")
            return True
        return False
    except Exception as e:
        logger.debug(f"启动时自动启动 Ollama 跳过或失败: {e}")
        return False


def get_ollama_service_manager(port: int = 11435, auto_start: bool = True) -> OllamaServiceManager:
    """
    获取全局 Ollama 服务管理器实例
    
    Args:
        port: Ollama 服务端口，默认 11435
        auto_start: 如果服务未运行，是否自动启动
        
    Returns:
        OllamaServiceManager: 服务管理器实例
    """
    global _global_manager
    
    if _global_manager is None:
        _global_manager = OllamaServiceManager(port=port)
    
    # 如果启用自动启动，尝试启动服务
    if auto_start:
        _global_manager.start_service(auto_start=True)
    
    return _global_manager
