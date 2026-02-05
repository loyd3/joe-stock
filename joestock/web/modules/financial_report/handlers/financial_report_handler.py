# -*- coding: utf-8 -*-
"""
财务报告深度研究 Handler
调用 DeepSearchAgent 生成财务/主题深度研究报告（Markdown）
LLM 与 Tavily 配置从 AI 配置（ai_config）读取
"""

import json
import logging
import os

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


# 表名
TABLE_STOCK_FINANCIAL_REPORT = "stock_financial_report"


class FinancialReportStockReportHandler(webBase.BaseHandler):
    """
    股票高级分析：根据 code/name 生成深度研究报告，转 PDF 并入库，返回 report_id 与下载地址。
    POST Body: { "code": "000001", "name": "平安银行" }
    """

    def post(self):
        try:
            data = tornado.escape.json_decode(self.request.body)
            code = (data.get("code") or "").strip()
            name = (data.get("name") or "").strip()
            if not code:
                self.set_status(400)
                self.set_header("Content-Type", "application/json; charset=utf-8")
                self.write(json.dumps({
                    "status": "error",
                    "message": "请提供股票 code",
                }, ensure_ascii=False))
                return

            user_id = _get_user_id(self)
            from ..agent.config import get_settings_from_ai_config
            cfg = get_settings_from_ai_config(user_id=user_id, llm_provider=None)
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

            query = f"{name or code}（{code}） 财务与估值深度分析"
            from ..agent.engine import DeepSearchAgent
            agent = DeepSearchAgent(user_id=user_id, llm_provider=None)
            report_md = agent.research(query, save_report=True)

            # 生成 PDF 并保存到 REPORTS_DIR
            from ..pdf_utils import save_report_pdf
            reports_dir = cfg.REPORTS_DIR
            filename_prefix = f"{code}_{name or 'report'}"
            pdf_path = save_report_pdf(report_md, reports_dir, filename_prefix)

            # 入库
            report_id = None
            try:
                insert_sql = """
                    INSERT INTO stock_financial_report (user_id, code, name, query_used, report_md, pdf_path)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                self.db.execute(
                    insert_sql,
                    user_id,
                    code,
                    name or "",
                    query,
                    report_md,
                    pdf_path or "",
                )
                # 兼容不同 db 封装：有的无 lastrowid，用 LAST_INSERT_ID() 获取
                try:
                    report_id = getattr(self.db, "lastrowid", None)
                except Exception:
                    report_id = None
                if report_id is None:
                    row = self.db.query("SELECT LAST_INSERT_ID() AS id")
                    if row and len(row) > 0 and row[0].get("id"):
                        report_id = int(row[0]["id"])
            except Exception as e:
                logger.exception("保存报告到数据库失败: %s", e)
                self.set_status(500)
                self.set_header("Content-Type", "application/json; charset=utf-8")
                self.write(json.dumps({
                    "status": "error",
                    "message": "报告已生成但保存到数据库失败: " + str(e),
                }, ensure_ascii=False))
                return

            base_url = self.request.protocol + "://" + self.request.host
            download_url = f"{base_url}/joestock/api/financial-report/download/{report_id}" if report_id else None

            self.set_header("Content-Type", "application/json; charset=utf-8")
            self.write(json.dumps({
                "status": "success",
                "report_id": report_id,
                "download_url": download_url,
                "report": report_md,
                "message": "报告已生成",
            }, ensure_ascii=False))
        except Exception as e:
            logger.exception("FinancialReportStockReportHandler 处理异常: %s", e)
            self.set_status(500)
            self.set_header("Content-Type", "application/json; charset=utf-8")
            self.write(json.dumps({
                "status": "error",
                "message": str(e),
            }, ensure_ascii=False))


class FinancialReportStockReportListHandler(webBase.BaseHandler):
    """按股票 code 查询已生成的报告列表。GET ?code=000001"""

    def get(self):
        try:
            code = (self.get_argument("code", "") or "").strip()
            if not code:
                self.set_status(400)
                self.set_header("Content-Type", "application/json; charset=utf-8")
                self.write(json.dumps({"status": "error", "message": "请提供 code"}, ensure_ascii=False))
                return
            rows = self.db.query(
                "SELECT id, code, name, query_used, created_at FROM stock_financial_report WHERE code = %s ORDER BY created_at DESC LIMIT 50",
                code,
            )
            list_ = [{"id": r["id"], "code": r["code"], "name": r.get("name") or "", "query_used": r.get("query_used") or "", "created_at": (r["created_at"].strftime("%Y-%m-%d %H:%M") if hasattr(r["created_at"], "strftime") else str(r["created_at"]))} for r in (rows or [])]
            self.set_header("Content-Type", "application/json; charset=utf-8")
            self.write(json.dumps({"status": "success", "list": list_}, ensure_ascii=False))
        except Exception as e:
            logger.exception("FinancialReportStockReportListHandler 处理异常: %s", e)
            self.set_status(500)
            self.set_header("Content-Type", "application/json; charset=utf-8")
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


class FinancialReportGetReportHandler(webBase.BaseHandler):
    """根据 report_id 获取报告正文（Markdown）及下载链接。GET /report/<id>"""

    def get(self, report_id):
        try:
            report_id = int(report_id)
        except (ValueError, TypeError):
            self.set_status(400)
            return
        try:
            row = self.db.query(
                "SELECT id, code, name, report_md, pdf_path, created_at FROM stock_financial_report WHERE id = %s",
                report_id,
            )
            if not row or len(row) == 0:
                self.set_status(404)
                self.set_header("Content-Type", "application/json; charset=utf-8")
                self.write(json.dumps({"status": "error", "message": "报告不存在"}, ensure_ascii=False))
                return
            r = row[0]
            base_url = self.request.protocol + "://" + self.request.host
            download_url = f"{base_url}/joestock/api/financial-report/download/{report_id}" if r.get("pdf_path") else None
            created_at = r["created_at"]
            if hasattr(created_at, "strftime"):
                created_at = created_at.strftime("%Y-%m-%d %H:%M")
            self.set_header("Content-Type", "application/json; charset=utf-8")
            self.write(json.dumps({
                "status": "success",
                "report": r.get("report_md") or "",
                "code": r.get("code") or "",
                "name": r.get("name") or "",
                "created_at": created_at,
                "download_url": download_url,
            }, ensure_ascii=False))
        except Exception as e:
            logger.exception("FinancialReportGetReportHandler 处理异常: %s", e)
            self.set_status(500)
            self.set_header("Content-Type", "application/json; charset=utf-8")
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


class FinancialReportDownloadHandler(webBase.BaseHandler):
    """根据 report_id 下载 PDF（从数据库读 pdf_path 后流式返回）"""

    def get(self, report_id):
        try:
            report_id = int(report_id)
        except (ValueError, TypeError):
            self.set_status(400)
            return

        try:
            row = self.db.query(
                "SELECT id, code, name, pdf_path FROM stock_financial_report WHERE id = %s",
                report_id,
            )
            if not row or len(row) == 0:
                self.set_status(404)
                self.set_header("Content-Type", "application/json; charset=utf-8")
                self.write(json.dumps({"status": "error", "message": "报告不存在"}, ensure_ascii=False))
                return

            pdf_path = (row[0].get("pdf_path") or "").strip()
            if not pdf_path or not os.path.isfile(pdf_path):
                self.set_status(404)
                self.set_header("Content-Type", "application/json; charset=utf-8")
                self.write(json.dumps({"status": "error", "message": "PDF 文件不存在"}, ensure_ascii=False))
                return

            code = row[0].get("code") or "report"
            name = row[0].get("name") or "report"
            filename = f"财务报告_{code}_{name}.pdf"

            with open(pdf_path, "rb") as f:
                content = f.read()

            self.set_header("Content-Type", "application/pdf")
            self.set_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.write(content)
        except Exception as e:
            logger.exception("FinancialReportDownloadHandler 处理异常: %s", e)
            self.set_status(500)
            self.set_header("Content-Type", "application/json; charset=utf-8")
            self.write(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))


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
