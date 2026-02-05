# -*- coding: utf-8 -*-
"""Markdown 转 PDF 工具"""

import logging
import os
from datetime import datetime
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


def markdown_to_html(md: str) -> str:
    """Markdown 转 HTML，用于后续转 PDF"""
    try:
        import markdown
        return markdown.markdown(
            md,
            extensions=["extra", "nl2br", "sane_lists"],
            extension_configs={"extra": {"enable_attributes": True}},
        )
    except ImportError:
        import html
        return "<pre>" + html.escape(md) + "</pre>"


def html_to_pdf_bytes(html_content: str) -> Optional[bytes]:
    """HTML 转 PDF 字节流（使用 xhtml2pdf）"""
    try:
        from xhtml2pdf import pisa
        from io import BytesIO
        buf = BytesIO()
        pisa_status = pisa.CreatePDF(
            html_content.encode("utf-8"),
            dest=buf,
            encoding="utf-8",
        )
        if pisa_status.err:
            logger.warning("xhtml2pdf 产生错误: %s", pisa_status.err)
            return None
        return buf.getvalue()
    except ImportError as e:
        logger.warning("未安装 xhtml2pdf，无法生成 PDF: %s", e)
        return None
    except Exception as e:
        logger.exception("HTML 转 PDF 失败: %s", e)
        return None


def markdown_to_pdf_bytes(md: str) -> Optional[bytes]:
    """Markdown 转 PDF 字节流"""
    html_content = markdown_to_html(md)
    # 包裹基础样式，便于 PDF 排版
    wrapped = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<style>
body {{ font-family: "SimSun", "Microsoft YaHei", sans-serif; font-size: 12px; line-height: 1.6; padding: 20px; }}
h1 {{ font-size: 18px; margin-top: 12px; }}
h2 {{ font-size: 16px; margin-top: 10px; }}
h3 {{ font-size: 14px; margin-top: 8px; }}
p {{ margin: 6px 0; }}
ul, ol {{ margin: 6px 0; padding-left: 24px; }}
table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
th, td {{ border: 1px solid #333; padding: 6px 8px; text-align: left; }}
th {{ background: #f0f0f0; }}
</style>
</head>
<body>
{html_content}
</body>
</html>
"""
    return html_to_pdf_bytes(wrapped)


def save_report_pdf(md: str, output_dir: str, filename_prefix: str) -> Optional[str]:
    """
    将 Markdown 报告转为 PDF 并保存到指定目录。
    Returns:
        保存成功的文件绝对路径，失败返回 None
    """
    pdf_bytes = markdown_to_pdf_bytes(md)
    if not pdf_bytes:
        return None
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_prefix = "".join(c for c in filename_prefix if c.isalnum() or c in " -_").strip().replace(" ", "_")[:40]
    path = os.path.join(output_dir, f"{safe_prefix}_{ts}.pdf")
    try:
        with open(path, "wb") as f:
            f.write(pdf_bytes)
        return os.path.abspath(path)
    except Exception as e:
        logger.exception("保存 PDF 失败: %s", e)
        return None
