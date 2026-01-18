#!/usr/bin/env python3
"""
统一新闻分析工具
整合A股、港股、美股等不同市场的新闻获取逻辑到一个工具函数中
让大模型只需要调用一个工具就能获取所有类型股票的新闻数据
"""

import logging
from datetime import datetime
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

logger = logging.getLogger(__name__)

class UnifiedNewsAnalyzer:
    """统一新闻分析器，整合所有新闻获取逻辑"""
    
    def __init__(self, toolkit):
        """初始化统一新闻分析器
        
        Args:
            toolkit: 包含各种新闻获取工具的工具包
        """
        self.toolkit = toolkit
        
    def get_stock_news_unified(self, stock_code: str, max_news: int = 10, model_info: str = "", company_name: str = "") -> str:
        """
        统一新闻获取接口（优化版：支持缓存和时效性检查）
        根据股票代码自动识别股票类型并获取相应新闻
        
        Args:
            stock_code: 股票代码
            max_news: 最大新闻数量
            model_info: 当前使用的模型信息，用于特殊处理
            company_name: 公司名称（用于优化搜索和过滤）
            
        Returns:
            str: 格式化的新闻内容
        """
        logger.info(f"[统一新闻工具] 开始获取 {stock_code} 的新闻，模型: {model_info}")
        logger.info(f"[统一新闻工具] 🤖 当前模型信息: {model_info}")
        if company_name:
            logger.info(f"[统一新闻工具] 📝 公司名称: {company_name}")
        
        # 检查缓存（优化：只缓存30分钟内的新闻）
        cache_key = f"news_{stock_code}_{company_name}"
        cached_result = self._get_cached_news(cache_key, max_age_minutes=30)
        if cached_result:
            logger.info(f"[统一新闻工具] ✅ 从缓存获取新闻: {len(cached_result)} 字符")
            return cached_result
        
        # 如果没有提供公司名称，尝试获取
        if not company_name:
            company_name = self._get_stock_name(stock_code)
            logger.info(f"[统一新闻工具] 🔍 自动获取公司名称: {company_name}")
        
        # 识别股票类型
        stock_type = self._identify_stock_type(stock_code)
        logger.info(f"[统一新闻工具] 股票类型: {stock_type}")
        
        # 根据股票类型调用相应的获取方法
        if stock_type == "A股":
            result = self._get_a_share_news(stock_code, max_news, model_info, company_name)
        elif stock_type == "港股":
            result = self._get_hk_share_news(stock_code, max_news, model_info, company_name)
        elif stock_type == "美股":
            result = self._get_us_share_news(stock_code, max_news, model_info, company_name)
        else:
            # 默认使用A股逻辑
            result = self._get_a_share_news(stock_code, max_news, model_info, company_name)
        
        # 保存到缓存（只缓存成功的、非错误的结果）
        if result and len(result.strip()) > 100 and not result.startswith("❌"):
            self._save_cached_news(cache_key, result)
        
        # 🔍 添加详细的结果调试日志
        logger.info(f"[统一新闻工具] 📊 新闻获取完成，结果长度: {len(result)} 字符")
        logger.info(f"[统一新闻工具] 📋 返回结果预览 (前1000字符): {result[:1000]}")
        
        # 如果结果为空或过短，记录警告
        if not result or len(result.strip()) < 50:
            logger.warning(f"[统一新闻工具] ⚠️ 返回结果异常短或为空！")
            logger.warning(f"[统一新闻工具] 📝 完整结果内容: '{result}'")
        
        return result
    
    def _get_cached_news(self, cache_key: str, max_age_minutes: int = 30) -> Optional[str]:
        """
        从缓存获取新闻（如果缓存未过期）
        
        Args:
            cache_key: 缓存键（格式：news_{stock_code}_{company_name}）
            max_age_minutes: 最大缓存时间（分钟），默认30分钟
            
        Returns:
            str: 缓存的新闻内容，如果不存在或已过期则返回None
        """
        try:
            from joestock.aianalysis.core.dataflow.cache_manager import get_cache
            cache = get_cache()
            
            # 从缓存键中提取股票代码
            # cache_key格式: news_{stock_code}_{company_name}
            parts = cache_key.split('_', 2)
            if len(parts) >= 2:
                symbol = parts[1] if len(parts) > 1 else cache_key
            else:
                symbol = cache_key
            
            # 查找缓存（使用较短的TTL，因为新闻时效性要求高）
            max_age_hours = max_age_minutes / 60.0
            cached_key = cache.find_cached_news_data(symbol, data_source="unified_news_tool", max_age_hours=max_age_hours)
            if cached_key:
                news_content = cache.load_news_data(cached_key)
                if news_content:
                    logger.info(f"[统一新闻工具] ✅ 从缓存加载新闻: {cache_key} (TTL: {max_age_minutes}分钟)")
                    return news_content
        except Exception as e:
            logger.debug(f"[统一新闻工具] 缓存获取失败: {e}")
        
        return None
    
    def _save_cached_news(self, cache_key: str, news_content: str):
        """
        保存新闻到缓存
        
        Args:
            cache_key: 缓存键（格式：news_{stock_code}_{company_name}）
            news_content: 新闻内容
        """
        try:
            from joestock.aianalysis.core.dataflow import get_cache
            cache = get_cache()
            
            # 从缓存键中提取股票代码
            parts = cache_key.split('_', 2)
            if len(parts) >= 2:
                symbol = parts[1] if len(parts) > 1 else cache_key
            else:
                symbol = cache_key
            
            # 保存到缓存
            saved_key = cache.save_news_data(symbol, news_content, data_source="unified_news_tool")
            if saved_key:
                logger.info(f"[统一新闻工具] ✅ 新闻已缓存: {cache_key} -> {saved_key}")
        except Exception as e:
            logger.debug(f"[统一新闻工具] 缓存保存失败: {e}")
    
    def _identify_stock_type(self, stock_code: str) -> str:
        """识别股票类型"""
        stock_code = stock_code.upper().strip()
        
        # A股判断
        if re.match(r'^(00|30|60|68)\d{4}$', stock_code):
            return "A股"
        elif re.match(r'^(SZ|SH)\d{6}$', stock_code):
            return "A股"
        
        # 港股判断
        elif re.match(r'^\d{4,5}\.HK$', stock_code):
            return "港股"
        elif re.match(r'^\d{4,5}$', stock_code) and len(stock_code) <= 5:
            return "港股"
        
        # 美股判断
        elif re.match(r'^[A-Z]{1,5}$', stock_code):
            return "美股"
        elif '.' in stock_code and not stock_code.endswith('.HK'):
            return "美股"
        
        # 默认按A股处理
        else:
            return "A股"
    
    def _get_a_share_news(self, stock_code: str, max_news: int, model_info: str = "", company_name: str = "") -> str:
        """获取A股新闻（优化版：多数据源融合，时效性排序，智能过滤）"""
        logger.info(f"[统一新闻工具] 获取A股 {stock_code} 新闻，公司名称: {company_name}")
        
        all_news_sources = []
        
        # 0. 优先使用 StockNewsSocialCrawler 爬取新闻（AI增强版）
        try:
            logger.info(f"[统一新闻工具] 🔧 使用 StockNewsSocialCrawler（AI增强）爬取新闻...")
            from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler
            
            # 创建爬取器（强制启用AI智能解析，使用deepseek）
            # 确保AI功能开启，以获得情绪分析、关键点提取等AI增强功能
            crawler = StockNewsSocialCrawler(
                use_ai=True, 
                ai_provider="deepseek"  # 使用deepseek作为AI提供商
            )
            
            # 爬取新闻（最近30天，扩大时间范围以获取更多新闻）
            # 增加max_news数量，因为后续会用AI进行筛选和排序
            news_items = crawler.crawl_stock_news(
                stock_code=stock_code,
                stock_name=company_name,
                days=30,  # 扩大时间范围到一个月，获取更多历史新闻
                max_news=max_news * 3,  # 获取更多新闻，供AI筛选和排序
                sources=None  # 使用所有启用的源
            )
            
            if news_items and len(news_items) > 0:
                # 使用AI增强新闻分析和格式化
                formatted_news = self._format_crawler_news_with_ai(
                    news_items, 
                    stock_code, 
                    company_name,
                    max_news=max_news
                )
                if formatted_news and len(formatted_news.strip()) > 100:
                    all_news_sources.append(('StockNewsSocialCrawler-AI增强', formatted_news))
                    logger.info(f"[统一新闻工具] ✅ StockNewsSocialCrawler（AI增强）获取成功: {len(news_items)} 条原始新闻，处理后 {len(formatted_news)} 字符")
                else:
                    logger.warning(f"[统一新闻工具] ⚠️ StockNewsSocialCrawler 格式化后内容过短")
            else:
                logger.warning(f"[统一新闻工具] ⚠️ StockNewsSocialCrawler 未获取到新闻")
        except Exception as e:
            logger.warning(f"[统一新闻工具] ⚠️ StockNewsSocialCrawler 获取失败: {e}，继续尝试其他新闻源", exc_info=True)
        
        # 1. 使用国内新闻源（并行获取多个源）
        try:
            # 获取新闻源配置
            news_sources = self._get_news_sources_config()
            logger.info(f"[统一新闻工具] 配置的新闻源: {news_sources}")
            
            # 导入国内新闻工具
            from joestock.aianalysis.core.dataflow.china_news_utils import get_china_stock_news
            
            # 调用国内新闻获取函数（传入公司名称用于过滤）
            result = get_china_stock_news(stock_code, max_news=max_news * 2, sources=news_sources, company_name=company_name)
            
            if result and len(result.strip()) > 100:
                # 检查是否是错误消息
                if not result.startswith("❌"):
                    all_news_sources.append(('国内新闻源', result))
                    logger.info(f"[统一新闻工具] ✅ 国内新闻获取成功: {len(result)} 字符")
                else:
                    logger.warning(f"[统一新闻工具] ⚠️ 国内新闻返回错误消息: {result[:100]}")
            else:
                logger.warning(f"[统一新闻工具] ⚠️ 国内新闻返回结果过短或为空: {len(result) if result else 0} 字符")
        except Exception as e:
            logger.error(f"[统一新闻工具] ❌ 国内新闻获取失败: {e}", exc_info=True)
            # 即使失败也继续尝试其他新闻源
        
        # 2. 尝试使用百度新闻作为补充（使用代码和公司名搜索，尝试多种查询方式）
        try:
            from joestock.aianalysis.core.dataflow.interface import get_baidu_news
            from datetime import datetime, timedelta
            
            # 构建搜索查询：同时包含代码和公司名
            clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                           .replace('.XSHE', '').replace('.XSHG', '')
            
            # 获取当前日期
            curr_date = datetime.now().strftime('%Y-%m-%d')
            
            # 尝试多种查询方式，从最具体到最通用
            search_queries = []
            
            # 查询1: 代码 + 公司名（完整）
            if company_name and company_name != stock_code and len(company_name) > 2:
                clean_company_name = company_name.replace('股份有限公司', '').replace('有限公司', '')\
                                                 .replace('股份', '').replace('集团', '').strip()
                if clean_company_name:
                    search_queries.append(f"{clean_code} {clean_company_name} 股票")
                    search_queries.append(f"{clean_company_name} 股票")
            
            # 查询2: 仅代码
            search_queries.append(f"{clean_code} 股票")
            
            # 查询3: 仅公司名（如果有）
            if company_name and company_name != stock_code and len(company_name) > 2:
                clean_company_name = company_name.replace('股份有限公司', '').replace('有限公司', '')\
                                                 .replace('股份', '').replace('集团', '').strip()
                if clean_company_name and clean_company_name not in search_queries[-1]:
                    search_queries.append(f"{clean_company_name}")
            
            baidu_news = None
            for search_query in search_queries:
                logger.info(f"[统一新闻工具] 🔍 尝试百度新闻搜索查询: {search_query}")
                try:
                    baidu_news = get_baidu_news(search_query, curr_date, look_back_days=30)  # 扩大时间范围到30天
                    
                    if baidu_news and len(baidu_news.strip()) > 100:
                        # 过滤无关新闻
                        filtered_news = self._filter_irrelevant_news(baidu_news, stock_code, company_name)
                        if filtered_news:
                            all_news_sources.append(('百度新闻', filtered_news))
                            logger.info(f"[统一新闻工具] ✅ 百度新闻获取成功（查询: {search_query}）: {len(filtered_news)} 字符")
                            break  # 找到新闻后停止尝试其他查询
                        else:
                            logger.warning(f"[统一新闻工具] ⚠️ 百度新闻过滤后为空（查询: {search_query}）")
                    else:
                        logger.debug(f"[统一新闻工具] ⚠️ 百度新闻查询无结果（查询: {search_query}）")
                except Exception as query_e:
                    logger.debug(f"[统一新闻工具] ⚠️ 百度新闻查询失败（查询: {search_query}）: {query_e}")
                    continue  # 继续尝试下一个查询
            
            if not baidu_news or len(baidu_news.strip()) <= 100:
                logger.warning(f"[统一新闻工具] ⚠️ 所有百度新闻查询都未找到结果")
        except Exception as e:
            logger.warning(f"[统一新闻工具] ⚠️ 百度新闻获取过程失败: {e}")
        
        # 3. 尝试使用Google新闻作为补充（如果可用）
        try:
            from joestock.aianalysis.core.dataflow.interface import get_google_news
            from datetime import datetime, timedelta
            
            curr_date = datetime.now().strftime('%Y-%m-%d')
            
            # 构建搜索查询
            clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                           .replace('.XSHE', '').replace('.XSHG', '')
            
            search_query = f"{clean_code}"
            if company_name and company_name != stock_code:
                clean_company_name = company_name.replace('股份有限公司', '').replace('有限公司', '')\
                                                 .replace('股份', '').replace('集团', '').strip()
                if clean_company_name:
                    search_query = f"{clean_code} {clean_company_name}"
            
            logger.info(f"[统一新闻工具] 🔍 尝试Google新闻搜索: {search_query}")
            google_news = get_google_news(search_query, curr_date, look_back_days=30)  # 扩大时间范围到30天
            
            if google_news and len(google_news.strip()) > 100:
                # 过滤无关新闻
                filtered_news = self._filter_irrelevant_news(google_news, stock_code, company_name)
                if filtered_news:
                    all_news_sources.append(('Google新闻', filtered_news))
                    logger.info(f"[统一新闻工具] ✅ Google新闻获取成功: {len(filtered_news)} 字符")
        except Exception as e:
            logger.debug(f"[统一新闻工具] ⚠️ Google新闻获取失败（可能不可用）: {e}")
        
        # 4. 合并和去重所有新闻源的结果
        if all_news_sources:
            # 合并所有新闻源
            combined_result = self._merge_and_deduplicate_news(all_news_sources, max_news)
            logger.info(f"[统一新闻工具] ✅ 合并新闻获取成功: {len(combined_result)} 字符")
            source_names = ", ".join([source[0] for source in all_news_sources])
            return self._format_news_result(combined_result, source_names, model_info)
        else:
            logger.warning(f"[统一新闻工具] ⚠️ 所有新闻源都获取失败")
            # 返回更详细的信息，包括尝试的查询和可能的解决方案
            error_msg = f"""❌ 无法获取A股 {stock_code} 的新闻数据

**尝试的新闻源：**
- StockNewsSocialCrawler（智能爬取器，支持多个新闻源，时间范围：30天）
- 国内新闻源（财联社、新浪财经、同花顺、雪球、和讯网等）
- 百度新闻搜索（时间范围：30天）
- Google新闻（时间范围：30天，如果可用）

**可能的原因：**
1. 该股票近期没有相关新闻
2. 新闻源暂时不可用或访问受限
3. 股票代码或公司名称可能不正确

**建议：**
- 检查股票代码是否正确: {stock_code}
- 公司名称: {company_name if company_name else '未提供'}
- 可以稍后重试，或手动搜索相关新闻

**提示：** 即使没有最新新闻，也可以基于历史数据和市场趋势进行分析。"""
            return error_msg
    
    def _merge_and_deduplicate_news(self, news_sources: list, max_news: int) -> str:
        """
        合并和去重多个新闻源的结果，按时效性和相关性排序
        
        Args:
            news_sources: 新闻源列表，格式: [('源名称', '新闻内容'), ...]
            max_news: 最大新闻数量
            
        Returns:
            str: 合并后的新闻内容
        """
        from datetime import datetime
        import re
        
        all_news_items = []
        seen_titles = set()
        
        # 解析所有新闻源的内容
        for source_name, news_content in news_sources:
            if not news_content or len(news_content.strip()) < 50:
                continue
            
            # 按行分割新闻内容
            lines = news_content.split('\n')
            current_item = []
            
            for line in lines:
                line = line.strip()
                if not line:
                    if current_item:
                        item_text = '\n'.join(current_item)
                        if item_text:
                            # 提取标题（第一行或包含###的行）
                            title = self._extract_news_title(item_text)
                            if title and title not in seen_titles:
                                seen_titles.add(title)
                                # 提取时间
                                item_time = self._extract_news_time(item_text)
                                all_news_items.append({
                                    'title': title,
                                    'text': item_text,
                                    'time': item_time,
                                    'source': source_name
                                })
                        current_item = []
                    continue
                
                # 检查是否是新闻标题行
                is_title_line = (line.startswith('###') or line.startswith('**') or 
                               re.match(r'^\d+[\.\)]', line) or 
                               re.match(r'^[-*]', line))
                
                if is_title_line and current_item:
                    item_text = '\n'.join(current_item)
                    if item_text:
                        title = self._extract_news_title(item_text)
                        if title and title not in seen_titles:
                            seen_titles.add(title)
                            item_time = self._extract_news_time(item_text)
                            all_news_items.append({
                                'title': title,
                                'text': item_text,
                                'time': item_time,
                                'source': source_name
                            })
                    current_item = [line]
                else:
                    current_item.append(line)
            
            # 添加最后一个新闻项
            if current_item:
                item_text = '\n'.join(current_item)
                if item_text:
                    title = self._extract_news_title(item_text)
                    if title and title not in seen_titles:
                        seen_titles.add(title)
                        item_time = self._extract_news_time(item_text)
                        all_news_items.append({
                            'title': title,
                            'text': item_text,
                            'time': item_time,
                            'source': source_name
                        })
        
        # 按时间降序排序（最新的在前），然后限制数量
        all_news_items.sort(key=lambda x: x['time'] if x['time'] else datetime.min, reverse=True)
        all_news_items = all_news_items[:max_news]
        
        # 格式化输出
        if not all_news_items:
            return ""
        
        result_lines = []
        for i, item in enumerate(all_news_items, 1):
            result_lines.append(f"## {i}. {item['title']}")
            result_lines.append(f"**来源**: {item['source']}")
            if item['time']:
                result_lines.append(f"**时间**: {item['time'].strftime('%Y-%m-%d %H:%M:%S')}")
            result_lines.append("")
            # 添加新闻正文（去除标题行）
            text_lines = item['text'].split('\n')
            for text_line in text_lines:
                if text_line.strip() and not text_line.strip().startswith('#'):
                    result_lines.append(text_line)
            result_lines.append("")
        
        return '\n'.join(result_lines)
    
    def _extract_news_title(self, news_text: str) -> str:
        """
        从新闻文本中提取标题
        
        Args:
            news_text: 新闻文本
            
        Returns:
            str: 新闻标题
        """
        if not news_text:
            return ""
        
        lines = news_text.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 检查是否是标题行
            if line.startswith('###'):
                return line.replace('###', '').strip()
            elif line.startswith('**') and line.endswith('**'):
                return line.replace('**', '').strip()
            elif re.match(r'^\d+[\.\)]\s+', line):
                return re.sub(r'^\d+[\.\)]\s+', '', line).strip()
            elif len(line) > 10 and len(line) < 200:
                # 可能是标题（长度合理）
                return line
        
        # 如果没有找到明确的标题，返回第一行
        return lines[0].strip() if lines else ""
    
    def _filter_irrelevant_news(self, news_content: str, stock_code: str, company_name: str = "") -> str:
        """
        过滤与当前公司无关的新闻（增强版：支持时效性排序和相关性评分）
        
        Args:
            news_content: 原始新闻内容
            stock_code: 股票代码
            company_name: 公司名称
            
        Returns:
            str: 过滤后的新闻内容（按时效性和相关性排序）
        """
        if not news_content:
            return ""
        
        logger.info(f"[统一新闻工具] 🔍 开始过滤新闻，代码: {stock_code}, 公司: {company_name}")
        
        # 构建关键词列表用于匹配
        keywords = [stock_code]
        clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                   .replace('.XSHE', '').replace('.XSHG', '').replace('.HK', '').strip()
        if clean_code and clean_code != stock_code:
            keywords.append(clean_code)
        
        # 添加公司名称关键词
        if company_name and company_name != stock_code:
            # 提取公司名核心词（去除后缀）
            clean_company_name = company_name.replace('股份有限公司', '').replace('有限公司', '')\
                                             .replace('股份', '').replace('集团', '').strip()
            if clean_company_name and len(clean_company_name) > 1:
                keywords.append(clean_company_name)
                # 如果公司名较长，也添加完整名称
                if len(company_name) <= 20:
                    keywords.append(company_name)
        
        logger.info(f"[统一新闻工具] 🔍 过滤关键词: {keywords}")
        
        # 解析新闻项并计算相关性评分
        lines = news_content.split('\n')
        news_items_with_score = []
        current_item = []
        current_time = None
        
        # 解析新闻项（每个新闻项可能跨多行）
        for line in lines:
            line = line.strip()
            if not line:
                if current_item:
                    item_text = '\n'.join(current_item)
                    if item_text:
                        # 计算相关性评分
                        relevance_score = self._calculate_relevance_score(item_text, keywords, stock_code, company_name)
                        # 提取时间信息
                        item_time = self._extract_news_time(item_text)
                        news_items_with_score.append({
                            'text': item_text,
                            'score': relevance_score,
                            'time': item_time
                        })
                    current_item = []
                continue
            
            # 检查是否是新闻标题行（通常包含###或**或数字编号）
            is_title_line = (line.startswith('###') or line.startswith('**') or 
                           re.match(r'^\d+[\.\)]', line) or 
                           re.match(r'^[-*]', line))
            
            if is_title_line and current_item:
                # 保存当前新闻项，开始新项
                item_text = '\n'.join(current_item)
                if item_text:
                    relevance_score = self._calculate_relevance_score(item_text, keywords, stock_code, company_name)
                    item_time = self._extract_news_time(item_text)
                    news_items_with_score.append({
                        'text': item_text,
                        'score': relevance_score,
                        'time': item_time
                    })
                current_item = [line]
            else:
                current_item.append(line)
        
        # 添加最后一个新闻项
        if current_item:
            item_text = '\n'.join(current_item)
            if item_text:
                relevance_score = self._calculate_relevance_score(item_text, keywords, stock_code, company_name)
                item_time = self._extract_news_time(item_text)
                news_items_with_score.append({
                    'text': item_text,
                    'score': relevance_score,
                    'time': item_time
                })
        
        # 过滤和排序：只保留相关性评分 >= 0.3 的新闻，按评分和时间排序
        filtered_items = [item for item in news_items_with_score if item['score'] >= 0.3]
        
        # 按相关性评分降序，然后按时间降序排序
        filtered_items.sort(key=lambda x: (x['score'], x['time'] if x['time'] else datetime.min), reverse=True)
        
        if filtered_items:
            filtered_lines = [item['text'] for item in filtered_items]
            result = '\n\n'.join(filtered_lines)
            logger.info(f"[统一新闻工具] ✅ 新闻过滤完成: 原始 {len(news_items_with_score)} 条，过滤后 {len(filtered_items)} 条")
            logger.info(f"[统一新闻工具] 📊 相关性评分范围: {min(item['score'] for item in filtered_items):.2f} - {max(item['score'] for item in filtered_items):.2f}")
            return result
        else:
            # 如果过滤后没有新闻，返回原始内容（避免完全丢失）
            logger.warning(f"[统一新闻工具] ⚠️ 过滤后无相关新闻，返回原始内容")
            return news_content
    
    def _calculate_relevance_score(self, news_text: str, keywords: list, stock_code: str, company_name: str = "") -> float:
        """
        计算新闻相关性评分（0-1）
        
        Args:
            news_text: 新闻文本
            keywords: 关键词列表
            stock_code: 股票代码
            company_name: 公司名称
            
        Returns:
            float: 相关性评分（0-1）
        """
        if not news_text:
            return 0.0
        
        score = 0.0
        text_lower = news_text.lower()
        
        # 1. 标题中包含股票代码（高分）
        if stock_code.lower() in text_lower:
            score += 0.4
        clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                   .replace('.XSHE', '').replace('.XSHG', '').replace('.HK', '').strip()
        if clean_code and clean_code.lower() in text_lower:
            score += 0.3
        
        # 2. 标题中包含公司名称（高分）
        if company_name and company_name != stock_code:
            if company_name.lower() in text_lower:
                score += 0.3
            # 公司名核心词
            clean_company_name = company_name.replace('股份有限公司', '').replace('有限公司', '')\
                                             .replace('股份', '').replace('集团', '').strip()
            if clean_company_name and clean_company_name.lower() in text_lower:
                score += 0.2
        
        # 3. 包含财经关键词（加分）
        finance_keywords = ['财报', '业绩', '公告', '重组', '并购', '分红', '派息', '增持', '减持', 
                          '回购', '年报', '季报', '停牌', '复牌', '涨停', '跌停']
        keyword_count = sum(1 for keyword in finance_keywords if keyword in text_lower)
        if keyword_count > 0:
            score += min(0.2, keyword_count * 0.05)
        
        # 4. 检查是否在标题行（标题匹配权重更高）
        first_line = news_text.split('\n')[0] if news_text else ""
        if any(keyword.lower() in first_line.lower() for keyword in keywords if keyword and len(keyword) > 1):
            score += 0.1
        
        # 确保评分在0-1范围内
        return min(1.0, score)
    
    def _extract_news_time(self, news_text: str) -> Optional[datetime]:
        """
        从新闻文本中提取时间信息
        
        Args:
            news_text: 新闻文本
            
        Returns:
            datetime: 新闻时间，如果无法提取则返回None
        """
        try:
            from datetime import datetime
            import re
            
            # 尝试匹配各种时间格式
            time_patterns = [
                r'(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})',  # 2024-01-01 12:00:00
                r'(\d{4}-\d{2}-\d{2})',  # 2024-01-01
                r'(\d{2}:\d{2}:\d{2})',  # 12:00:00
                r'(\d{2}:\d{2})',  # 12:00
            ]
            
            for pattern in time_patterns:
                match = re.search(pattern, news_text)
                if match:
                    time_str = match.group(1)
                    try:
                        if ':' in time_str and '-' in time_str:
                            return datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S')
                        elif '-' in time_str:
                            return datetime.strptime(time_str, '%Y-%m-%d')
                        elif ':' in time_str:
                            # 只有时间，使用今天的日期
                            today = datetime.now().date()
                            if len(time_str.split(':')) == 3:
                                time_obj = datetime.strptime(time_str, '%H:%M:%S').time()
                            else:
                                time_obj = datetime.strptime(time_str, '%H:%M').time()
                            return datetime.combine(today, time_obj)
                    except:
                        continue
        except:
            pass
        
        return None
    
    def _get_stock_name(self, stock_code: str) -> str:
        """获取股票名称"""
        try:
            from joestock.aianalysis.utils import StockUtils
            market_info = StockUtils.get_market_info(stock_code)
            
            if market_info['is_china']:
                from joestock.aianalysis.core.dataflow.interface import get_china_stock_info_unified
                stock_info = get_china_stock_info_unified(stock_code)
                if "股票名称:" in stock_info:
                    return stock_info.split("股票名称:")[1].split("\n")[0].strip()
        except:
            pass
        return stock_code
    
    def _get_news_sources_config(self) -> list:
        """
        获取新闻源配置
        
        Returns:
            list: 新闻源列表，如 ['cailianpress', 'sina', '10jqka', 'xueqiu', 'hexun']
        """
        try:
            # 优先从数据库配置获取
            try:
                import joestock.lib.database as mdb
                db = mdb.DB()
                
                # 获取当前用户ID（如果可用）
                user_id = None
                try:
                    from joestock.web.user_utils import get_user_id_from_session
                    # 这里无法直接获取session，需要通过其他方式
                    # 暂时使用user_id=1作为默认值，实际使用时需要传入
                except:
                    pass
                
                # 查询新闻源配置
                sql = "SELECT config_value FROM ai_config WHERE config_key = 'news_sources'"
                if user_id:
                    sql += f" AND user_id = {user_id}"
                sql += " ORDER BY user_id DESC LIMIT 1"
                
                result = db.query(sql)
                if result and result[0].get('config_value'):
                    config_value = result[0]['config_value']
                    sources = [s.strip() for s in config_value.split(',') if s.strip()]
                    if sources:
                        logger.info(f"[统一新闻工具] 从数据库获取新闻源配置: {sources}")
                        return sources
            except Exception as db_e:
                logger.debug(f"[统一新闻工具] 从数据库获取配置失败: {db_e}")
            
            # 其次从环境变量获取
            import os
            config_sources = os.getenv('NEWS_SOURCES', '')
            if config_sources:
                sources = [s.strip() for s in config_sources.split(',') if s.strip()]
                if sources:
                    logger.info(f"[统一新闻工具] 从环境变量获取新闻源配置: {sources}")
                    return sources
            
            # 使用默认配置
            default_sources = ['cailianpress', 'sina', '10jqka', 'xueqiu', 'hexun']
            logger.info(f"[统一新闻工具] 使用默认新闻源配置: {default_sources}")
            return default_sources
            
        except Exception as e:
            logger.warning(f"[统一新闻工具] 获取新闻源配置失败，使用默认配置: {e}")
            return ['cailianpress', 'sina', '10jqka', 'xueqiu', 'hexun']
    
    def _get_hk_share_news(self, stock_code: str, max_news: int, model_info: str = "", company_name: str = "") -> str:
        """获取港股新闻（使用国内新闻源和百度新闻）"""
        logger.info(f"[统一新闻工具] 获取港股 {stock_code} 新闻，公司名称: {company_name}")
        
        all_news = []
        
        try:
            # 港股代码转换为A股格式（移除.HK后缀）
            clean_code = stock_code.replace('.HK', '').strip()
            
            # 获取新闻源配置
            news_sources = self._get_news_sources_config()
            logger.info(f"[统一新闻工具] 配置的新闻源: {news_sources}")
            
            # 导入国内新闻工具
            from joestock.aianalysis.core.dataflow import get_china_stock_news
            
            # 调用国内新闻获取函数（港股也可以使用国内新闻源，传入公司名称用于过滤，扩大数量）
            result = get_china_stock_news(clean_code, max_news=max_news * 2, sources=news_sources, company_name=company_name)
            
            if result and len(result.strip()) > 100:
                logger.info(f"[统一新闻工具] ✅ 港股国内新闻获取成功: {len(result)} 字符")
                all_news.append(result)
        except Exception as e:
            logger.error(f"[统一新闻工具] ❌ 港股国内新闻获取失败: {e}", exc_info=True)
        
        # 尝试使用百度新闻作为补充（使用代码和公司名搜索）
        try:
            from joestock.aianalysis.core.dataflow import get_baidu_news
            from datetime import datetime
            
            # 构建搜索查询：同时包含代码和公司名
            search_keywords = [clean_code]
            if company_name and company_name != stock_code and len(company_name) > 2:
                clean_company_name = company_name.replace('股份有限公司', '').replace('有限公司', '')\
                                                 .replace('股份', '').replace('集团', '').strip()
                if clean_company_name:
                    search_keywords.append(clean_company_name)
            
            # 组合搜索查询
            search_query = " ".join(search_keywords) + " 港股 公司 新闻"
            logger.info(f"[统一新闻工具] 🔍 港股百度新闻搜索查询: {search_query}")
            
            # 获取当前日期
            curr_date = datetime.now().strftime('%Y-%m-%d')
            
            # 调用百度新闻搜索
            baidu_news = get_baidu_news(search_query, curr_date, look_back_days=30)  # 扩大时间范围到30天
            
            if baidu_news and len(baidu_news.strip()) > 100:
                # 过滤无关新闻
                filtered_news = self._filter_irrelevant_news(baidu_news, stock_code, company_name)
                if filtered_news:
                    logger.info(f"[统一新闻工具] ✅ 港股百度新闻获取成功: {len(filtered_news)} 字符")
                    all_news.append(filtered_news)
        except Exception as e:
            logger.warning(f"[统一新闻工具] ⚠️ 港股百度新闻获取失败: {e}")
        
        # 合并所有新闻源的结果
        if all_news:
            combined_result = "\n\n".join(all_news)
            logger.info(f"[统一新闻工具] ✅ 港股合并新闻获取成功: {len(combined_result)} 字符")
            return self._format_news_result(combined_result, "国内新闻源+百度新闻（港股）", model_info)
        else:
            logger.warning(f"[统一新闻工具] ⚠️ 港股所有新闻源都获取失败")
            return f"❌ 无法获取港股 {stock_code} 的新闻数据，所有新闻源暂时不可用"
    
    def _get_us_share_news(self, stock_code: str, max_news: int, model_info: str = "", company_name: str = "") -> str:
        """获取美股新闻（使用百度新闻和Finnhub）"""
        logger.info(f"[统一新闻工具] 获取美股 {stock_code} 新闻，公司名称: {company_name}")
        
        all_news = []
        
        # 尝试使用百度新闻（使用代码和公司名搜索，百度新闻也支持英文搜索）
        try:
            from joestock.aianalysis.core.dataflow.interface import get_baidu_news
            from datetime import datetime
            
            # 构建搜索查询：同时包含代码和公司名
            search_keywords = [stock_code]
            if company_name and company_name != stock_code and len(company_name) > 2:
                # 美股使用英文公司名
                search_keywords.append(company_name)
            
            # 组合搜索查询（英文，百度新闻也支持英文搜索）
            search_query = " ".join(search_keywords) + " stock news"
            logger.info(f"[统一新闻工具] 🔍 美股百度新闻搜索查询: {search_query}")
            
            # 获取当前日期
            curr_date = datetime.now().strftime('%Y-%m-%d')
            
            # 调用百度新闻搜索
            baidu_news = get_baidu_news(search_query, curr_date, look_back_days=30)  # 扩大时间范围到30天
            
            if baidu_news and len(baidu_news.strip()) > 100:
                # 过滤无关新闻
                filtered_news = self._filter_irrelevant_news(baidu_news, stock_code, company_name)
                if filtered_news:
                    logger.info(f"[统一新闻工具] ✅ 美股百度新闻获取成功: {len(filtered_news)} 字符")
                    all_news.append(filtered_news)
        except Exception as e:
            logger.warning(f"[统一新闻工具] ⚠️ 美股百度新闻获取失败: {e}")
        
        # 尝试使用Finnhub新闻
        try:
            from joestock.aianalysis.core.dataflow import get_finnhub_news
            from datetime import datetime, timedelta
            
            curr_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')  # 扩大时间范围到30天
            
            finnhub_news = get_finnhub_news(stock_code, start_date, curr_date)
            if finnhub_news and len(finnhub_news.strip()) > 100:
                # 过滤无关新闻
                filtered_news = self._filter_irrelevant_news(finnhub_news, stock_code, company_name)
                if filtered_news:
                    logger.info(f"[统一新闻工具] ✅ 美股Finnhub新闻获取成功: {len(filtered_news)} 字符")
                    all_news.append(filtered_news)
        except Exception as e:
            logger.warning(f"[统一新闻工具] ⚠️ 美股Finnhub新闻获取失败: {e}")
        
        # 合并所有新闻源的结果
        if all_news:
            combined_result = "\n\n".join(all_news)
            logger.info(f"[统一新闻工具] ✅ 美股合并新闻获取成功: {len(combined_result)} 字符")
            return self._format_news_result(combined_result, "百度新闻+Finnhub（美股）", model_info)
        else:
            logger.warning(f"[统一新闻工具] ⚠️ 美股所有新闻源都获取失败")
            return f"❌ 无法获取美股 {stock_code} 的新闻数据，所有新闻源暂时不可用"
    
    def _format_news_result(self, news_content: str, source: str, model_info: str = "") -> str:
        """格式化新闻结果"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 🔍 添加调试日志：打印原始新闻内容
        logger.info(f"[统一新闻工具] 📋 原始新闻内容预览 (前500字符): {news_content[:500]}")
        logger.info(f"[统一新闻工具] 📊 原始内容长度: {len(news_content)} 字符")
        
        # 检测是否为Google/Gemini模型
        is_google_model = any(keyword in model_info.lower() for keyword in ['google', 'gemini', 'gemma'])
        original_length = len(news_content)
        google_control_applied = False
        
        # 🔍 添加Google模型检测日志
        if is_google_model:
            logger.info(f"[统一新闻工具] 🤖 检测到Google模型，启用特殊处理")
        
        # 对Google模型进行特殊的长度控制
        if is_google_model and len(news_content) > 5000:  # 降低阈值到5000字符
            logger.warning(f"[统一新闻工具] 🔧 检测到Google模型，新闻内容过长({len(news_content)}字符)，进行长度控制...")
            
            # 更严格的长度控制策略
            lines = news_content.split('\n')
            important_lines = []
            char_count = 0
            target_length = 3000  # 目标长度设为3000字符
            
            # 第一轮：优先保留包含关键词的重要行
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                    
                # 检查是否包含重要关键词
                important_keywords = ['股票', '公司', '财报', '业绩', '涨跌', '价格', '市值', '营收', '利润', 
                                    '增长', '下跌', '上涨', '盈利', '亏损', '投资', '分析', '预期', '公告']
                
                is_important = any(keyword in line for keyword in important_keywords)
                
                if is_important and char_count + len(line) < target_length:
                    important_lines.append(line)
                    char_count += len(line)
                elif not is_important and char_count + len(line) < target_length * 0.7:  # 非重要内容更严格限制
                    important_lines.append(line)
                    char_count += len(line)
                
                # 如果已达到目标长度，停止添加
                if char_count >= target_length:
                    break
            
            # 如果提取的重要内容仍然过长，进行进一步截断
            if important_lines:
                processed_content = '\n'.join(important_lines)
                if len(processed_content) > target_length:
                    processed_content = processed_content[:target_length] + "...(内容已智能截断)"
                
                news_content = processed_content
                google_control_applied = True
                logger.info(f"[统一新闻工具] ✅ Google模型智能长度控制完成，从{original_length}字符压缩至{len(news_content)}字符")
            else:
                # 如果没有重要行，直接截断到目标长度
                news_content = news_content[:target_length] + "...(内容已强制截断)"
                google_control_applied = True
                logger.info(f"[统一新闻工具] ⚠️ Google模型强制截断至{target_length}字符")
        
        # 计算最终的格式化结果长度，确保总长度合理
        base_format_length = 300  # 格式化模板的大概长度
        if is_google_model and (len(news_content) + base_format_length) > 4000:
            # 如果加上格式化后仍然过长，进一步压缩新闻内容
            max_content_length = 3500
            if len(news_content) > max_content_length:
                news_content = news_content[:max_content_length] + "...(已优化长度)"
                google_control_applied = True
                logger.info(f"[统一新闻工具] 🔧 Google模型最终长度优化，内容长度: {len(news_content)}字符")
        
        formatted_result = f"""
=== 📰 新闻数据来源: {source} ===
获取时间: {timestamp}
数据长度: {len(news_content)} 字符
{f"模型类型: {model_info}" if model_info else ""}
{f"🔧 Google模型长度控制已应用 (原长度: {original_length} 字符)" if google_control_applied else ""}

=== 📋 新闻内容 ===
{news_content}

=== ✅ 数据状态 ===
状态: 成功获取
来源: {source}
时间戳: {timestamp}
"""
        return formatted_result.strip()
    
    def _format_crawler_news(self, news_items: list, stock_code: str, company_name: str = "") -> str:
        """
        格式化 StockNewsSocialCrawler 爬取的新闻数据
        
        Args:
            news_items: 新闻列表，每个新闻包含 title, content, url, source, publish_time 等
            stock_code: 股票代码
            company_name: 公司名称
            
        Returns:
            str: 格式化的新闻内容
        """
        if not news_items:
            return ""
        
        from datetime import datetime
        
        result_lines = []
        result_lines.append(f"📰 StockNewsSocialCrawler 爬取新闻（共 {len(news_items)} 条）:\n")
        
        # 按时效性排序（最新的在前）
        sorted_news = sorted(
            news_items,
            key=lambda x: self._parse_news_time(x.get('publish_time', '')),
            reverse=True
        )
        
        for i, news in enumerate(sorted_news, 1):
            title = news.get('title', '无标题')
            content = news.get('content', '')
            url = news.get('url', '')
            source = news.get('source', '未知来源')
            publish_time = news.get('publish_time', '')
            sentiment = news.get('sentiment', {})
            
            result_lines.append(f"\n### {i}. {title}")
            result_lines.append(f"**来源**: {source}")
            if publish_time:
                result_lines.append(f"**发布时间**: {publish_time}")
            if url:
                result_lines.append(f"**链接**: {url}")
            if sentiment and isinstance(sentiment, dict):
                sentiment_type = sentiment.get('sentiment', '')
                if sentiment_type:
                    result_lines.append(f"**情绪**: {sentiment_type}")
            
            if content:
                # 限制内容长度，避免过长
                content_preview = content[:500] if len(content) > 500 else content
                result_lines.append(f"\n**内容**: {content_preview}")
                if len(content) > 500:
                    result_lines.append("...(内容已截断)")
            
            result_lines.append("")
        
        return "\n".join(result_lines)
    
    def _format_crawler_news_with_ai(self, news_items: list, stock_code: str, company_name: str = "", max_news: int = 10) -> str:
        """
        使用AI增强格式化 StockNewsSocialCrawler 爬取的新闻数据
        
        Args:
            news_items: 新闻列表
            stock_code: 股票代码
            company_name: 公司名称
            max_news: 最大新闻数量（AI筛选后）
            
        Returns:
            str: AI增强的格式化新闻内容
        """
        if not news_items:
            return ""
        
        # 1. 使用AI进行新闻重要性评分和排序
        scored_news = self._score_news_with_ai(news_items, stock_code, company_name)
        
        # 2. 按评分排序，取前max_news条
        sorted_news = sorted(scored_news, key=lambda x: x.get('ai_score', 0), reverse=True)[:max_news]
        
        result_lines = []
        result_lines.append(f"📰 StockNewsSocialCrawler AI增强新闻分析（共 {len(sorted_news)} 条，从 {len(news_items)} 条中筛选）:\n")
        
        # 3. 统计信息
        sentiment_stats = {}
        for news in sorted_news:
            sentiment = news.get('sentiment', {})
            if isinstance(sentiment, dict):
                sent_type = sentiment.get('sentiment', 'neutral')
                sentiment_stats[sent_type] = sentiment_stats.get(sent_type, 0) + 1
        
        if sentiment_stats:
            result_lines.append(f"📊 情绪分布: {sentiment_stats}\n")
        
        # 4. 格式化每条新闻（包含AI分析结果）
        for i, news in enumerate(sorted_news, 1):
            title = news.get('title', '无标题')
            content = news.get('content', '')
            url = news.get('url', '')
            source = news.get('source', '未知来源')
            publish_time = news.get('publish_time', '')
            sentiment = news.get('sentiment', {})
            key_points = news.get('key_points', [])
            ai_score = news.get('ai_score', 0)
            ai_summary = news.get('ai_summary', '')
            
            result_lines.append(f"\n### {i}. {title}")
            
            # AI评分
            if ai_score > 0:
                result_lines.append(f"**AI重要性评分**: {ai_score:.2f}/10.0")
            
            result_lines.append(f"**来源**: {source}")
            if publish_time:
                result_lines.append(f"**发布时间**: {publish_time}")
            if url:
                result_lines.append(f"**链接**: {url}")
            
            # 情绪分析
            if sentiment and isinstance(sentiment, dict):
                sentiment_type = sentiment.get('sentiment', '')
                score = sentiment.get('score', 0)
                confidence = sentiment.get('confidence', 0)
                if sentiment_type:
                    result_lines.append(f"**情绪**: {sentiment_type} (得分: {score:.2f}, 置信度: {confidence:.2f})")
                keywords = sentiment.get('keywords', [])
                if keywords:
                    result_lines.append(f"**关键词**: {', '.join(keywords[:5])}")
            
            # AI摘要
            if ai_summary:
                result_lines.append(f"\n**AI摘要**: {ai_summary}")
            
            # 关键点
            if key_points and isinstance(key_points, list):
                result_lines.append(f"\n**关键点**:")
                for point in key_points[:3]:
                    result_lines.append(f"  - {point}")
            
            # 内容
            if content:
                content_preview = content[:300] if ai_summary else (content[:500] if len(content) > 500 else content)
                result_lines.append(f"\n**内容**: {content_preview}")
                if len(content) > (300 if ai_summary else 500):
                    result_lines.append("...(内容已截断)")
            
            result_lines.append("")
        
        return "\n".join(result_lines)
    
    def _score_news_with_ai(self, news_items: list, stock_code: str, company_name: str = "") -> list:
        """
        使用AI对新闻进行重要性评分
        
        Args:
            news_items: 新闻列表
            stock_code: 股票代码
            company_name: 公司名称
            
        Returns:
            带AI评分的新闻列表
        """
        if not news_items:
            return []
        
        try:
            # 尝试使用AI进行评分
            from joestock.lib.spider.intelligent.ai_parser import AIContentParser
            
            ai_parser = AIContentParser(provider="deepseek")
            if not ai_parser or not hasattr(ai_parser, 'client'):
                logger.debug("[统一新闻工具] AI解析器不可用，使用基础评分")
                for news in news_items:
                    news['ai_score'] = self._calculate_basic_score(news)
                return news_items
            
            # 批量处理新闻（每次处理5条）
            batch_size = 5
            scored_news = []
            
            for i in range(0, len(news_items), batch_size):
                batch = news_items[i:i+batch_size]
                try:
                    news_texts = []
                    for idx, news in enumerate(batch):
                        title = news.get('title', '')
                        content = news.get('content', '')[:200]
                        news_texts.append(f"{idx+1}. 标题: {title}\n   内容: {content}...")
                    
                    prompt = f"""请对以下关于股票 {stock_code} ({company_name}) 的新闻进行重要性评分（0-10分）。

评分标准：
- 10分：重大利好/利空，直接影响股价
- 8-9分：重要新闻，可能影响股价
- 6-7分：一般新闻，可能有一定影响
- 4-5分：次要新闻，影响较小
- 0-3分：无关或低价值新闻

新闻列表：
{chr(10).join(news_texts)}

返回JSON格式：
{{
  "scores": [分数1, 分数2, ...],
  "summaries": ["摘要1", "摘要2", ...]
}}"""
                    
                    messages = [
                        {"role": "system", "content": "你是专业的股票新闻分析师。"},
                        {"role": "user", "content": prompt}
                    ]
                    
                    response = ai_parser.client.chat_completion(messages=messages)
                    
                    # 解析响应
                    if isinstance(response, dict):
                        if "choices" in response:
                            content = response["choices"][0]["message"]["content"]
                        elif "output" in response and "choices" in response["output"]:
                            content = response["output"]["choices"][0]["message"]["content"]
                        else:
                            content = str(response)
                    else:
                        content = str(response)
                    
                    # 提取JSON
                    import json
                    json_match = re.search(r'\{[^}]+\}', content, re.DOTALL)
                    if json_match:
                        result = json.loads(json_match.group())
                        scores = result.get('scores', [])
                        summaries = result.get('summaries', [])
                        
                        for idx, news in enumerate(batch):
                            news['ai_score'] = float(scores[idx]) if idx < len(scores) else self._calculate_basic_score(news)
                            if idx < len(summaries):
                                news['ai_summary'] = summaries[idx]
                            scored_news.append(news)
                    else:
                        for news in batch:
                            news['ai_score'] = self._calculate_basic_score(news)
                            scored_news.append(news)
                    
                except Exception as e:
                    logger.debug(f"[统一新闻工具] AI评分批次失败: {e}")
                    for news in batch:
                        news['ai_score'] = self._calculate_basic_score(news)
                        scored_news.append(news)
            
            return scored_news
            
        except Exception as e:
            logger.debug(f"[统一新闻工具] AI评分不可用: {e}，使用基础评分")
            for news in news_items:
                news['ai_score'] = self._calculate_basic_score(news)
            return news_items
    
    def _calculate_basic_score(self, news: dict) -> float:
        """计算基础新闻评分（不使用AI）"""
        score = 5.0
        
        source = news.get('source', '').lower()
        if 'akshare' in source or '东方财富' in source:
            score += 1.0
        elif '百度' in source:
            score += 0.5
        
        sentiment = news.get('sentiment', {})
        if isinstance(sentiment, dict) and sentiment.get('sentiment'):
            score += 0.5
        
        title = news.get('title', '').lower()
        important_keywords = ['公告', '业绩', '合同', '重大', '重要', '利好', '利空']
        if any(kw in title for kw in important_keywords):
            score += 1.0
        
        if len(news.get('content', '')) > 500:
            score += 0.5
        
        return min(10.0, max(0.0, score))
    
    def _parse_news_time(self, time_str: str) -> datetime:
        """
        解析新闻时间字符串为 datetime 对象
        
        Args:
            time_str: 时间字符串
            
        Returns:
            datetime: 解析后的时间，如果解析失败返回 datetime.min
        """
        from datetime import datetime
        import re
        
        if not time_str:
            return datetime.min
        
        try:
            
            # 尝试多种时间格式
            time_patterns = [
                ('%Y-%m-%d %H:%M:%S', r'\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}'),
                ('%Y-%m-%d', r'\d{4}-\d{2}-\d{2}'),
                ('%Y/%m/%d %H:%M:%S', r'\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}'),
                ('%Y/%m/%d', r'\d{4}/\d{2}/\d{2}'),
            ]
            
            for fmt, pattern in time_patterns:
                match = re.search(pattern, time_str)
                if match:
                    try:
                        return datetime.strptime(match.group(0), fmt)
                    except ValueError:
                        continue
        except Exception:
            pass
        
        return datetime.min


def create_unified_news_tool(toolkit):
    """创建统一新闻工具函数"""
    analyzer = UnifiedNewsAnalyzer(toolkit)
    
    def get_stock_news_unified(stock_code: str, max_news: int = 100, model_info: str = "", company_name: str = ""):
        """
        统一新闻获取工具
        
        Args:
            stock_code (str): 股票代码 (支持A股如000001、港股如0700.HK、美股如AAPL)
            max_news (int): 最大新闻数量，默认100
            model_info (str): 当前使用的模型信息，用于特殊处理
            company_name (str): 公司名称（用于优化搜索和过滤），可选
        
        Returns:
            str: 格式化的新闻内容
        """
        if not stock_code:
            return "❌ 错误: 未提供股票代码"
        
        return analyzer.get_stock_news_unified(stock_code, max_news, model_info, company_name)
    
    # 设置工具属性
    get_stock_news_unified.name = "get_stock_news_unified"
    get_stock_news_unified.description = """
统一新闻获取工具 - 根据股票代码自动获取相应市场的新闻

功能:
- 自动识别股票类型（A股/港股/美股）
- 使用代码和公司名称进行搜索，提高相关性
- 自动过滤与当前公司无关的新闻
- A股: 使用国内新闻源（财联社、新浪财经、同花顺、雪球、和讯网）+ 百度新闻
- 港股: 使用国内新闻源 + 百度新闻
- 美股: 使用百度新闻 + Finnhub新闻
- 返回格式化的新闻内容
- 支持Google模型的特殊长度控制
- 可通过配置系统自定义新闻源
- 支持MCP（Model Context Protocol）集成（如需要）
"""
    
    return get_stock_news_unified


def create_unified_social_tool(toolkit):
    """
    创建统一社交媒体情绪工具
    
    Args:
        toolkit: 包含各种工具的工具包
        
    Returns:
        统一社交媒体情绪工具函数
    """
    analyzer = UnifiedNewsAnalyzer(toolkit)
    
    def get_social_sentiment_unified(ticker: str, curr_date: str = "") -> str:
        """
        统一社交媒体情绪获取工具
        
        Args:
            ticker: 股票代码
            curr_date: 当前日期
            
        Returns:
            str: 格式化的社交媒体情绪内容
        """
        if not ticker:
            return "❌ 错误: 未提供股票代码"
        
        return analyzer.get_social_sentiment_unified(ticker, curr_date, "")
    
    # 设置工具属性
    get_social_sentiment_unified.name = "get_social_sentiment_unified"
    get_social_sentiment_unified.description = """
统一社交媒体情绪获取工具

功能:
- 使用中国社交媒体工具（get_chinese_social_sentiment）
- 自动识别股票类型并获取相应数据
- 返回格式化的社交媒体情绪内容
- 包含平台分布、热点关注等信息
"""
    
    return get_social_sentiment_unified