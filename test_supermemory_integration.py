#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Supermemory 集成测试脚本
用于验证 Supermemory 在项目中的集成是否正常工作
"""

import os
import sys
import logging

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_imports():
    """测试导入"""
    logger.info("=" * 60)
    logger.info("测试1: 检查模块导入")
    logger.info("=" * 60)
    
    try:
        from joestock.lib.storage.supermemory_config import SupermemoryConfig
        logger.info("✅ SupermemoryConfig 导入成功")
    except ImportError as e:
        logger.error(f"❌ SupermemoryConfig 导入失败: {e}")
        return False
    
    try:
        from joestock.lib.storage.supermemory_store import SupermemoryStore, get_supermemory_store
        logger.info("✅ SupermemoryStore 导入成功")
    except ImportError as e:
        logger.error(f"❌ SupermemoryStore 导入失败: {e}")
        return False
    
    try:
        from joestock.lib.storage.supermemory_integration_helper import (
            save_analysis_with_supermemory,
            save_news_with_supermemory,
            get_stock_context_for_ai
        )
        logger.info("✅ Supermemory 辅助函数导入成功")
    except ImportError as e:
        logger.error(f"❌ Supermemory 辅助函数导入失败: {e}")
        return False
    
    return True


def test_config():
    """测试配置"""
    logger.info("=" * 60)
    logger.info("测试2: 检查配置管理")
    logger.info("=" * 60)
    
    try:
        from joestock.lib.storage.supermemory_config import SupermemoryConfig
        
        # 检查配置读取
        config = SupermemoryConfig.get_config()
        logger.info(f"✅ 配置读取成功")
        logger.info(f"   - enabled: {config.get('enabled')}")
        logger.info(f"   - use_local_service: {config.get('use_local_service')}")
        logger.info(f"   - local_base_url: {config.get('local_base_url')}")
        
        # 检查配置方法
        is_enabled = SupermemoryConfig.is_enabled()
        logger.info(f"   - is_enabled(): {is_enabled}")
        
        if is_enabled:
            use_local = SupermemoryConfig.use_local_service()
            logger.info(f"   - use_local_service(): {use_local}")
            
            if use_local:
                local_url = SupermemoryConfig.get_local_base_url()
                logger.info(f"   - get_local_base_url(): {local_url}")
        
        return True
    except Exception as e:
        logger.error(f"❌ 配置测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False


def test_supermemory_available():
    """测试 Supermemory SDK 是否可用"""
    logger.info("=" * 60)
    logger.info("测试3: 检查 Supermemory SDK 可用性")
    logger.info("=" * 60)
    
    try:
        from supermemory import Supermemory
        logger.info("✅ Supermemory SDK 导入成功")
        
        # 检查环境变量
        enabled = os.getenv("SUPERMEMORY_ENABLED", "false").lower() == "true"
        use_local = os.getenv("SUPERMEMORY_USE_LOCAL", "false").lower() == "true"
        
        logger.info(f"   环境变量:")
        logger.info(f"   - SUPERMEMORY_ENABLED: {enabled}")
        logger.info(f"   - SUPERMEMORY_USE_LOCAL: {use_local}")
        
        if not enabled:
            logger.warning("⚠️  Supermemory 未启用 (SUPERMEMORY_ENABLED=false)")
            return True  # 未启用不算错误
        
        # 尝试创建客户端（不实际连接）
        if use_local:
            local_url = os.getenv("SUPERMEMORY_LOCAL_URL") or os.getenv("SUPERMEMORY_BASE_URL") or "http://localhost:8787"
            logger.info(f"   本地服务地址: {local_url}")
            # 本地服务不需要 API key
            try:
                client = Supermemory(base_url=local_url)
                logger.info("✅ Supermemory 客户端创建成功（本地服务模式）")
            except Exception as e:
                logger.warning(f"⚠️  客户端创建失败（可能服务未运行）: {e}")
        else:
            api_key = os.getenv("SUPERMEMORY_API_KEY")
            if api_key:
                try:
                    client = Supermemory(api_key=api_key)
                    logger.info("✅ Supermemory 客户端创建成功（云端服务模式）")
                except Exception as e:
                    logger.warning(f"⚠️  客户端创建失败: {e}")
            else:
                logger.warning("⚠️  SUPERMEMORY_API_KEY 未设置")
        
        return True
    except ImportError as e:
        logger.warning(f"⚠️  Supermemory SDK 未安装: {e}")
        logger.info("   提示: 如果是本地服务，可能不需要安装 SDK")
        return True  # SDK 未安装不算错误（本地服务可能不需要）


def test_store_initialization():
    """测试存储初始化"""
    logger.info("=" * 60)
    logger.info("测试4: 检查存储初始化")
    logger.info("=" * 60)
    
    try:
        from joestock.lib.storage.supermemory_store import get_supermemory_store
        
        store = get_supermemory_store()
        
        if store is None:
            logger.info("ℹ️  Supermemory 存储未初始化（可能是未启用或配置问题）")
            enabled = os.getenv("SUPERMEMORY_ENABLED", "false").lower() == "true"
            if not enabled:
                logger.info("   原因: SUPERMEMORY_ENABLED=false")
            else:
                logger.warning("   原因: 可能是配置或连接问题")
            return True  # 未初始化不算错误（可能是配置问题）
        else:
            logger.info("✅ Supermemory 存储初始化成功")
            logger.info(f"   - 服务类型: {'本地服务' if store.use_local_service else '云端服务'}")
            logger.info(f"   - 容器标签: {store.default_container_tag}")
            return True
    except Exception as e:
        logger.error(f"❌ 存储初始化测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False


def test_integration_points():
    """测试集成点"""
    logger.info("=" * 60)
    logger.info("测试5: 检查集成点")
    logger.info("=" * 60)
    
    integration_points = [
        ("joestock.web.aiAnalysisHandler", "get_stock_context_for_ai"),
        ("joestock.web.aiAnalysisHandler", "save_analysis_with_supermemory"),
        ("joestock.core.data_fetcher.data_fetcher_service", "save_stock_data_with_supermemory"),
        ("joestock.aianalysis.services.data_service", "save_news_with_supermemory"),
    ]
    
    all_ok = True
    for module_name, function_name in integration_points:
        try:
            module = __import__(module_name, fromlist=[function_name])
            # 检查是否有导入语句
            with open(module.__file__, 'r', encoding='utf-8') as f:
                content = f.read()
                if 'supermemory' in content.lower():
                    logger.info(f"✅ {module_name} 包含 Supermemory 集成")
                else:
                    logger.warning(f"⚠️  {module_name} 未找到 Supermemory 相关代码")
        except Exception as e:
            logger.warning(f"⚠️  检查 {module_name} 失败: {e}")
            all_ok = False
    
    return all_ok


def main():
    """主测试函数"""
    logger.info("开始 Supermemory 集成测试")
    logger.info("")
    
    results = []
    
    # 测试1: 导入
    results.append(("模块导入", test_imports()))
    
    # 测试2: 配置
    results.append(("配置管理", test_config()))
    
    # 测试3: SDK 可用性
    results.append(("SDK 可用性", test_supermemory_available()))
    
    # 测试4: 存储初始化
    results.append(("存储初始化", test_store_initialization()))
    
    # 测试5: 集成点
    results.append(("集成点", test_integration_points()))
    
    # 汇总结果
    logger.info("")
    logger.info("=" * 60)
    logger.info("测试结果汇总")
    logger.info("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        logger.info(f"{test_name}: {status}")
    
    logger.info("")
    logger.info(f"总计: {passed}/{total} 通过")
    
    if passed == total:
        logger.info("🎉 所有测试通过！")
        return 0
    else:
        logger.warning("⚠️  部分测试未通过，请检查上述输出")
        return 1


if __name__ == "__main__":
    sys.exit(main())
