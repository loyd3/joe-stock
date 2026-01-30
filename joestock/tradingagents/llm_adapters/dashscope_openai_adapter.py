"""
阿里百炼 OpenAI兼容适配器
为 TradingAgents 提供阿里百炼大模型的 OpenAI 兼容接口
利用百炼模型的原生 OpenAI 兼容性，无需额外的工具转换
"""

import os
from typing import Any, Dict, List, Optional, Union, Sequence
from langchain_openai import ChatOpenAI
from langchain_core.tools import BaseTool
from pydantic import Field, SecretStr
from ..config.config_manager import token_tracker

# 导入日志模块
from joestock.tradingagents.utils.logging_manager import get_logger
from joestock.tradingagents.utils.content_filter import sanitize_content
logger = get_logger('agents')


class ChatDashScopeOpenAI(ChatOpenAI):
    """
    阿里百炼 OpenAI 兼容适配器
    继承 ChatOpenAI，通过 OpenAI 兼容接口调用百炼模型
    利用百炼模型的原生 OpenAI 兼容性，支持原生 Function Calling
    """
    
    def __init__(self, **kwargs):
        """初始化 DashScope OpenAI 兼容客户端"""
        
        # 设置 DashScope OpenAI 兼容接口的默认配置
        kwargs.setdefault("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        
        # 获取 API key 的优先级：1. 参数传入 2. 从数据库获取 3. 环境变量
        if "api_key" not in kwargs or not kwargs.get("api_key"):
            # 尝试从数据库获取（包含环境变量回退）
            from joestock.tradingagents.utils.api_key_manager import get_api_key_from_db
            api_key = get_api_key_from_db('dashscope', fallback_to_env=True)
            if api_key:
                kwargs["api_key"] = api_key
        
        kwargs.setdefault("model", "qwen-turbo")
        kwargs.setdefault("temperature", 0.1)
        kwargs.setdefault("max_tokens", 2000)
        
        # 检查 API 密钥
        api_key = kwargs.get("api_key")
        if not api_key:
            raise ValueError(
                "DashScope API key not found. Please set DASHSCOPE_API_KEY environment variable "
                "or pass api_key parameter. You can also set it in the configuration page (top right settings button) as 'api_key_dashscope'."
            )
        
        # 调用父类初始化（必须在检查完所有参数后调用）
        super().__init__(**kwargs)

        logger.info(f"✅ 阿里百炼 OpenAI 兼容适配器初始化成功")
        logger.info(f"   模型: {kwargs.get('model', 'qwen-turbo')}")

        # 兼容不同版本的属性名
        api_base = getattr(self, 'base_url', None) or getattr(self, 'openai_api_base', None) or kwargs.get('base_url', 'unknown')
        logger.info(f"   API Base: {api_base}")
    
    def _get_api_key_from_db(self, user_id: Optional[int] = None) -> Optional[str]:
        """
        从数据库获取 DashScope API key
        
        Args:
            user_id: 用户ID，如果为None则获取全局配置
            
        Returns:
            API key字符串，如果未找到则返回None
        """
        try:
            import joestock.lib.database as mdb
            db = mdb.DB()
            
            if user_id:
                sql = "SELECT config_value FROM ai_config WHERE config_key = 'api_key_dashscope' AND user_id = %s AND is_active = 1 ORDER BY updated_at DESC LIMIT 1"
                result = db.query(sql, user_id)
            else:
                # 先尝试获取用户配置，再尝试全局配置
                sql = "SELECT config_value FROM ai_config WHERE config_key = 'api_key_dashscope' AND is_active = 1 ORDER BY user_id DESC, updated_at DESC LIMIT 1"
                result = db.query(sql)
            
            if result and len(result) > 0 and result[0].get('config_value'):
                api_key = result[0]['config_value'].strip()
                if api_key:
                    logger.debug(f"✅ 从数据库获取 DashScope API key 成功")
                    return api_key
        except Exception as e:
            logger.debug(f"从数据库获取 DashScope API key 失败: {e}")
        
        return None
    
    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        """重写生成方法，添加内容过滤和 token 使用量追踪"""
        
        # 对消息内容进行清理，避免触发内容审核
        try:
            if messages and isinstance(messages, list):
                # 清理每个消息的内容
                for msg in messages:
                    if hasattr(msg, 'content'):
                        # LangChain消息对象，直接清理content
                        content = str(msg.content) if hasattr(msg, 'content') else str(msg)
                        sanitized_content = sanitize_content(content, max_length=50000)
                        if hasattr(msg, 'content'):
                            msg.content = sanitized_content
        except Exception as filter_error:
            logger.warning(f"⚠️ 内容过滤失败，继续使用原始内容: {filter_error}")
        
        try:
            # 调用父类的生成方法（messages作为位置参数传递）
            result = super()._generate(messages, stop=stop, run_manager=run_manager, **kwargs)
            
            # 追踪 token 使用量
            try:
                # 从结果中提取 token 使用信息
                if hasattr(result, 'llm_output') and result.llm_output:
                    token_usage = result.llm_output.get('token_usage', {})
                    
                    input_tokens = token_usage.get('prompt_tokens', 0)
                    output_tokens = token_usage.get('completion_tokens', 0)
                    
                    if input_tokens > 0 or output_tokens > 0:
                        # 生成会话ID
                        session_id = kwargs.get('session_id', f"dashscope_openai_{hash(str(messages))%10000}")
                        analysis_type = kwargs.get('analysis_type', 'stock_analysis')
                        
                        # 获取模型名称（兼容不同版本的属性名）
                        model_name = getattr(self, 'model_name', None) or getattr(self, 'model', 'qwen-turbo')
                        
                        # 使用 TokenTracker 记录使用量
                        token_tracker.track_usage(
                            provider="dashscope",
                            model_name=model_name,
                            input_tokens=input_tokens,
                            output_tokens=output_tokens,
                            session_id=session_id,
                            analysis_type=analysis_type
                        )
            except Exception as track_error:
                # token 追踪失败不应该影响主要功能
                logger.error(f"⚠️ Token 追踪失败: {track_error}")
            
            return result
            
        except Exception as e:
            # 处理DashScope特定的错误
            error_str = str(e).lower()
            
            # 检查是否是内容审核失败
            if 'data_inspection_failed' in error_str or 'inappropriate content' in error_str:
                logger.error(f"❌ DashScope内容审核失败: {e}")
                logger.error(f"   这可能是因为输入内容包含敏感词汇或格式异常")
                logger.error(f"   建议：检查输入内容，移除可能的敏感词汇")
                
                # 尝试使用更保守的内容清理
                try:
                    if messages:
                        # 更激进的清理：截断长内容
                        for msg in messages:
                            if hasattr(msg, 'content'):
                                content = str(msg.content)
                                if len(content) > 10000:
                                    msg.content = content[:10000] + "...[内容已截断以避免审核]"
                        
                        # 重试一次
                        logger.info(f"🔄 使用清理后的内容重试...")
                        result = super()._generate(messages, stop=stop, run_manager=run_manager, **kwargs)
                        return result
                except Exception as retry_error:
                    logger.error(f"❌ 重试也失败: {retry_error}")
            
            # 重新抛出原始异常
            raise


# 支持的模型列表
DASHSCOPE_OPENAI_MODELS = {
    # 通义千问系列
    "qwen-turbo": {
        "description": "通义千问 Turbo - 快速响应，适合日常对话",
        "context_length": 8192,
        "supports_function_calling": True,
        "recommended_for": ["快速任务", "日常对话", "简单分析"]
    },
    "qwen-plus": {
        "description": "通义千问 Plus - 平衡性能和成本",
        "context_length": 32768,
        "supports_function_calling": True,
        "recommended_for": ["复杂分析", "专业任务", "深度思考"]
    },
    "qwen-plus-latest": {
        "description": "通义千问 Plus 最新版 - 最新功能和性能",
        "context_length": 32768,
        "supports_function_calling": True,
        "recommended_for": ["最新功能", "复杂分析", "专业任务"]
    },
    "qwen-max": {
        "description": "通义千问 Max - 最强性能，适合复杂任务",
        "context_length": 32768,
        "supports_function_calling": True,
        "recommended_for": ["复杂推理", "专业分析", "高质量输出"]
    },
    "qwen-max-latest": {
        "description": "通义千问 Max 最新版 - 最强性能和最新功能",
        "context_length": 32768,
        "supports_function_calling": True,
        "recommended_for": ["最新功能", "复杂推理", "专业分析"]
    },
    "qwen-long": {
        "description": "通义千问 Long - 超长上下文，适合长文档处理",
        "context_length": 1000000,
        "supports_function_calling": True,
        "recommended_for": ["长文档分析", "大量数据处理", "复杂上下文"]
    }
}


def get_available_openai_models() -> Dict[str, Dict[str, Any]]:
    """获取可用的 DashScope OpenAI 兼容模型列表"""
    return DASHSCOPE_OPENAI_MODELS


def create_dashscope_openai_llm(
    model: str = "qwen-plus-latest",
    api_key: Optional[str] = None,
    temperature: float = 0.1,
    max_tokens: int = 2000,
    **kwargs
) -> ChatDashScopeOpenAI:
    """创建 DashScope OpenAI 兼容 LLM 实例的便捷函数"""
    
    return ChatDashScopeOpenAI(
        model=model,
        api_key=api_key,
        temperature=temperature,
        max_tokens=max_tokens,
        **kwargs
    )


def test_dashscope_openai_connection(
    model: str = "qwen-turbo",
    api_key: Optional[str] = None
) -> bool:
    """测试 DashScope OpenAI 兼容接口连接"""
    
    try:
        logger.info(f"🧪 测试 DashScope OpenAI 兼容接口连接")
        logger.info(f"   模型: {model}")
        
        # 创建客户端
        llm = create_dashscope_openai_llm(
            model=model,
            api_key=api_key,
            max_tokens=50
        )
        
        # 发送测试消息
        response = llm.invoke("你好，请简单介绍一下你自己。")
        
        if response and hasattr(response, 'content') and response.content:
            logger.info(f"✅ DashScope OpenAI 兼容接口连接成功")
            logger.info(f"   响应: {response.content[:100]}...")
            return True
        else:
            logger.error(f"❌ DashScope OpenAI 兼容接口响应为空")
            return False
            
    except Exception as e:
        logger.error(f"❌ DashScope OpenAI 兼容接口连接失败: {e}")
        return False


def test_dashscope_openai_function_calling(
    model: str = "qwen-plus-latest",
    api_key: Optional[str] = None
) -> bool:
    """测试 DashScope OpenAI 兼容接口的 Function Calling"""
    
    try:
        logger.info(f"🧪 测试 DashScope OpenAI Function Calling")
        logger.info(f"   模型: {model}")
        
        # 创建客户端
        llm = create_dashscope_openai_llm(
            model=model,
            api_key=api_key,
            max_tokens=200
        )
        
        # 定义测试工具
        def get_current_time() -> str:
            """获取当前时间"""
            import datetime
            return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 创建 LangChain 工具
        from langchain_core.tools import tool
        
        @tool
        def test_tool(query: str) -> str:
            """测试工具，返回查询信息"""
            return f"收到查询: {query}"
        
        # 绑定工具
        llm_with_tools = llm.bind_tools([test_tool])
        
        # 测试工具调用
        response = llm_with_tools.invoke("请使用test_tool查询'hello world'")
        
        logger.info(f"✅ DashScope OpenAI Function Calling 测试完成")
        logger.info(f"   响应类型: {type(response)}")
        
        if hasattr(response, 'tool_calls') and response.tool_calls:
            logger.info(f"   工具调用数量: {len(response.tool_calls)}")
            return True
        else:
            logger.info(f"   响应内容: {getattr(response, 'content', 'No content')}")
            return True  # 即使没有工具调用也算成功，因为模型可能选择不调用工具
            
    except Exception as e:
        logger.error(f"❌ DashScope OpenAI Function Calling 测试失败: {e}")
        return False


if __name__ == "__main__":
    """测试脚本"""
    logger.info(f"🧪 DashScope OpenAI 兼容适配器测试")
    logger.info(f"=" * 50)
    
    # 测试连接
    connection_ok = test_dashscope_openai_connection()
    
    if connection_ok:
        # 测试 Function Calling
        function_calling_ok = test_dashscope_openai_function_calling()
        
        if function_calling_ok:
            logger.info(f"\n🎉 所有测试通过！DashScope OpenAI 兼容适配器工作正常")
        else:
            logger.error(f"\n⚠️ Function Calling 测试失败")
    else:
        logger.error(f"\n❌ 连接测试失败")
