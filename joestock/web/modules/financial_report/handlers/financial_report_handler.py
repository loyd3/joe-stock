# -*- coding: utf-8 -*-
"""
财务报告深度研究 Handler
调用 DeepSearchAgent 生成财务/主题深度研究报告（Markdown）
LLM 与 Tavily 配置从 AI 配置（ai_config）读取
"""

import json
import logging

import tornado.escape

import joestock.web.base as webBase

logger = logging.getLogger(__name__)


def _get_user_id(handler):
    """从 session 获取 user_id"""
    try:
        from joestock.web.user_utils import get_user_id_from_session
        return get_user_id_from_session(handler)
    except Exception:
        return None


class FinancialReportResearchHandler(webBase.BaseHandler):
    """深度研究报告生成：POST 提交 query，返回 Markdown 报告内容"""

    def post(self):
        try:
            data = tornado.escape.json_decode(self.request.body)
            query = (data.get("query") or "").strip()
            save_report = data.get("save_report", True)
            llm_provider = data.get("llm_provider")  # 可选，如 deepseek、openai

            if not query:
                self.set_status(400)
                self.set_header("Content-Type", "application/json; charset=utf-8")
                self.write(json.dumps({
                    "status": "error",
                    "message": "请提供 query 参数",
                }, ensure_ascii=False))
                return

            user_id = _get_user_id(self)
            from ..agent.config import get_settings_from_ai_config
            cfg = get_settings_from_ai_config(user_id=user_id, llm_provider=llm_provider)
            if not cfg.QUERY_ENGINE_API_KEY:
                self.set_status(400)
                self.set_header("Content-Type", "application/json; charset=utf-8")
                self.write(json.dumps({
                    "status": "error",
                    "message": "请在 AI 配置中设置 LLM API Key（如 api_key_deepseek）",
                }, ensure_ascii=False))
                return
            if not cfg.TAVILY_API_KEY:
                self.set_status(400)
                self.set_header("Content-Type", "application/json; charset=utf-8")
                self.write(json.dumps({
                    "status": "error",
                    "message": "请在 AI 配置中设置 api_key_tavily（Tavily 搜索 API Key）",
                }, ensure_ascii=False))
                return

            from ..agent.engine import DeepSearchAgent
            agent = DeepSearchAgent(user_id=user_id, llm_provider=llm_provider)
            report = agent.research(query, save_report=save_report)

            self.set_header("Content-Type", "application/json; charset=utf-8")
            self.write(json.dumps({
                "status": "success",
                "report": report,
            }, ensure_ascii=False))
        except Exception as e:
            logger.exception("FinancialReportResearchHandler 处理异常: %s", e)
            self.set_status(500)
            self.set_header("Content-Type", "application/json; charset=utf-8")
            self.write(json.dumps({
                "status": "error",
                "message": str(e),
            }, ensure_ascii=False))
