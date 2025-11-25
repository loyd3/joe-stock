#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
交易配置管理器
支持从数据库加载用户配置并初始化 easytrader
"""

import json
import pathlib
import logging
from typing import Dict, Optional, List
import easytrader
import joestock.lib.torndb as torndb
from joestock.lib.database import MYSQL_CONN_TORNDB

__author__ = 'joe'
__date__ = '2024/12/20'


class TradeConfigManager:
    """交易配置管理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._user_traders = {}  # 缓存用户交易对象
    
    def get_user_config(self, user_id: int) -> Optional[Dict]:
        """
        获取用户的交易配置
        
        Args:
            user_id: 用户ID
            
        Returns:
            配置字典，包含 broker, client_config 等信息
        """
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            sql = """
                SELECT * FROM auto_trade_config 
                WHERE user_id = %s AND is_enabled = 1
                ORDER BY created_at DESC
                LIMIT 1
            """
            config = db.get(sql, user_id)
            if config:
                # 解析 JSON 配置
                config_json = json.loads(config.get('config_json', '{}'))
                config.update(config_json)
                
                # 解析客户端配置
                client_config_json = config.get('client_config_json')
                if client_config_json:
                    try:
                        client_config = json.loads(client_config_json)
                        config['client_config'] = client_config
                    except Exception as e:
                        self.logger.warning(f"解析客户端配置失败: {e}")
                
                return config
            return None
        finally:
            db.close()
    
    def get_all_enabled_configs(self) -> List[Dict]:
        """
        获取所有启用的交易配置
        
        Returns:
            配置列表
        """
        db = torndb.Connection(**MYSQL_CONN_TORNDB)
        try:
            sql = """
                SELECT * FROM auto_trade_config 
                WHERE is_enabled = 1
                ORDER BY user_id DESC, created_at DESC
            """
            configs = db.query(sql) or []
            
            result = []
            for config in configs:
                # 解析 JSON 配置
                config_json = json.loads(config.get('config_json', '{}'))
                config.update(config_json)
                
                # 解析客户端配置
                client_config_json = config.get('client_config_json')
                if client_config_json:
                    try:
                        client_config = json.loads(client_config_json)
                        config['client_config'] = client_config
                    except Exception as e:
                        self.logger.warning(f"解析客户端配置失败: {e}")
                
                result.append(config)
            
            return result
        finally:
            db.close()
    
    def init_trader(self, config: Dict) -> Optional[object]:
        """
        根据配置初始化 easytrader 用户对象
        
        Args:
            config: 交易配置字典，包含 broker 和 client_config
            
        Returns:
            easytrader 用户对象，失败返回 None
        """
        broker = config.get('broker')
        if not broker:
            self.logger.warning("配置中缺少 broker 类型")
            return None
        
        client_config = config.get('client_config', {})
        if not client_config:
            self.logger.warning("配置中缺少 client_config")
            return None
        
        try:
            # 创建 easytrader 用户对象
            user = easytrader.use(broker)
            
            # 根据 broker 类型初始化
            if broker == 'ths' or broker == 'gf_client':
                # 同花顺客户端需要 connect
                exe_path = client_config.get('exe_path')
                if exe_path:
                    user.connect(exe_path)
                    self.logger.info(f"已连接同花顺客户端: {exe_path}")
                else:
                    self.logger.warning("ths/gf_client 类型需要 exe_path 配置")
                    return None
            elif broker == 'eastmoney' or broker == 'dfcf':
                # 东方财富客户端
                # 方式1：如果有 exe_path，使用同花顺方式连接
                exe_path = client_config.get('exe_path')
                if exe_path:
                    user.connect(exe_path)
                    self.logger.info(f"已连接东方财富客户端（同花顺方式）: {exe_path}")
                else:
                    # 方式2：使用 prepare 自动登录（需要 user 和 password）
                    if 'user' in client_config and 'password' in client_config:
                        # 创建临时配置文件
                        import tempfile
                        import os
                        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
                        try:
                            json.dump(client_config, temp_file, ensure_ascii=False, indent=2)
                            temp_file.close()
                            user.prepare(temp_file.name)
                            self.logger.info(f"已初始化东方财富客户端（自动登录方式）")
                        finally:
                            # 删除临时文件
                            try:
                                os.unlink(temp_file.name)
                            except:
                                pass
                    else:
                        self.logger.warning("eastmoney/dfcf 类型需要 exe_path 或 user/password 配置")
                        return None
            else:
                # 其他客户端使用 prepare
                # 创建临时配置文件
                import tempfile
                import os
                temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
                try:
                    json.dump(client_config, temp_file, ensure_ascii=False, indent=2)
                    temp_file.close()
                    user.prepare(temp_file.name)
                    self.logger.info(f"已初始化交易客户端: {broker}")
                finally:
                    # 删除临时文件
                    try:
                        os.unlink(temp_file.name)
                    except:
                        pass
            
            return user
            
        except Exception as e:
            self.logger.error(f"初始化交易客户端失败: {e}", exc_info=True)
            return None
    
    def get_trader_for_user(self, user_id: int, force_reload: bool = False) -> Optional[object]:
        """
        获取用户的交易对象（带缓存）
        
        Args:
            user_id: 用户ID
            force_reload: 是否强制重新加载
            
        Returns:
            easytrader 用户对象
        """
        if not force_reload and user_id in self._user_traders:
            return self._user_traders[user_id]
        
        config = self.get_user_config(user_id)
        if not config:
            self.logger.warning(f"用户 {user_id} 没有找到交易配置")
            return None
        
        trader = self.init_trader(config)
        if trader:
            self._user_traders[user_id] = trader
        
        return trader
    
    def clear_cache(self, user_id: Optional[int] = None):
        """
        清除缓存
        
        Args:
            user_id: 用户ID，如果为 None 则清除所有缓存
        """
        if user_id:
            self._user_traders.pop(user_id, None)
        else:
            self._user_traders.clear()

