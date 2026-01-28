#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票新闻和社交媒体信息爬取模块
结合 spider 的爬取功能和智能解析功能，爬取并解析指定股票的新闻、社交媒体等信息
"""

import logging
import time
import random
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any, Union
from urllib.parse import quote, urlencode, urljoin
import pandas as pd

# 导入 spider 智能解析功能
from joestock.lib.spider.intelligent.content_extractor import (
    IntelligentContentExtractor,
    extract_from_html,
    extract_from_api
)
from joestock.lib.spider.intelligent.ai_parser import AIContentParser

# 导入爬虫工具
from joestock.core.crawling.crawling_utils import CrawlingConfig, get_http_client
from joestock.lib.http.http_client import RequestMain

logger = logging.getLogger(__name__)


def is_garbled_text(text: str, threshold: float = 0.3) -> bool:
    """
    检测文本是否包含乱码
    
    Args:
        text: 要检测的文本
        threshold: 乱码字符占比阈值（默认0.3，即30%）
    
    Returns:
        bool: 如果乱码字符占比超过阈值，返回True
    """
    if not text or not isinstance(text, str):
        return False
    
    # 统计乱码字符
    garbled_count = 0
    total_chars = len(text)
    
    if total_chars == 0:
        return False
    
    for char in text:
        # 检测编码错误字符（如）
        if char == '\ufffd':  # Unicode替换字符
            garbled_count += 1
        # 检测控制字符（除了常见的空白字符）
        elif ord(char) < 32 and char not in '\n\r\t':
            garbled_count += 1
        # 检测异常的高位Unicode字符（可能是编码错误）
        elif ord(char) > 0x10FFFF:
            garbled_count += 1
        # 检测重复的特殊符号（可能是乱码）
        elif char in '' and text.count(char) > len(text) * 0.1:
            garbled_count += 1
    
    # 计算乱码字符占比
    garbled_ratio = garbled_count / total_chars if total_chars > 0 else 0
    
    return garbled_ratio > threshold


def clean_garbled_text(text: str) -> str:
    """
    清理文本中的乱码字符
    
    Args:
        text: 原始文本
    
    Returns:
        清理后的文本
    """
    if not text or not isinstance(text, str):
        return text
    
    # 移除Unicode替换字符（）
    text = text.replace('\ufffd', '')
    
    # 移除控制字符（除了常见的空白字符）
    text = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F]', '', text)
    
    # 移除异常的高位Unicode字符
    text = ''.join(char for char in text if ord(char) <= 0x10FFFF)
    
    # 移除过多的连续特殊符号（可能是乱码）
    # 匹配连续5个或更多的非字母数字非空白字符
    text = re.sub(r'[^\w\s]{5,}', '', text)
    
    # 移除过多的连续问号或乱码符号
    text = re.sub(r'[?？]{10,}', '', text)
    
    # 清理多余的空白字符
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    
    return text


def filter_garbled_news(news_items: List[Dict[str, Any]], 
                       title_garbled_threshold: float = 0.2,
                       content_garbled_threshold: float = 0.3) -> List[Dict[str, Any]]:
    """
    过滤包含乱码的新闻
    
    Args:
        news_items: 新闻列表
        title_garbled_threshold: 标题乱码阈值（默认0.2，即20%）
        content_garbled_threshold: 内容乱码阈值（默认0.3，即30%）
    
    Returns:
        过滤后的新闻列表
    """
    filtered_items = []
    removed_count = 0
    
    for item in news_items:
        title = item.get('title', '')
        content = item.get('content', '')
        
        # 检查标题是否包含乱码
        if title and is_garbled_text(title, threshold=title_garbled_threshold):
            logger.debug(f"过滤乱码标题: {title[:50]}...")
            removed_count += 1
            continue
        
        # 检查内容是否包含乱码
        if content and is_garbled_text(content, threshold=content_garbled_threshold):
            logger.debug(f"过滤乱码内容: {content[:50]}...")
            removed_count += 1
            continue
        
        # 清理文本中的乱码字符
        if title:
            item['title'] = clean_garbled_text(title)
        if content:
            item['content'] = clean_garbled_text(content)
        
        # 如果清理后标题为空，跳过
        if not item.get('title', '').strip():
            removed_count += 1
            continue
        
        filtered_items.append(item)
    
    if removed_count > 0:
        logger.info(f"过滤了 {removed_count} 条包含乱码的新闻")
    
    return filtered_items


class StockNewsSocialCrawler:
    """
    股票新闻和社交媒体信息爬取器
    支持多个数据源，使用智能解析功能提取关键信息
    """
    
    def __init__(self, use_ai: bool = True, ai_provider: str = "deepseek", 
                 news_config_file: str = None, social_config_file: str = None,
                 config_file: str = None):
        """
        初始化爬取器
        
        Args:
            use_ai: 是否使用 AI 智能解析
            ai_provider: AI 提供商（deepseek, dashscope, google, anthropic 等）
            news_config_file: 新闻配置文件路径（如果为None，则尝试加载 stock_news.json）
            social_config_file: 社媒配置文件路径（如果为None，则尝试加载 stock_social.json）
            config_file: 统一配置文件路径（向后兼容，如果指定则同时用于新闻和社媒）
        """
        self.use_ai = use_ai
        self.ai_provider = ai_provider
        
        # 初始化智能内容提取器
        self.extractor = IntelligentContentExtractor(use_ai=use_ai, ai_provider=ai_provider)
        
        # 加载配置
        # 如果指定了统一的配置文件（向后兼容）
        if config_file:
            self.config = CrawlingConfig(config_file)
            self.config_data = self.config.config
            self.news_sources = self.config_data.get('news_sources', [])
            self.social_sources = self.config_data.get('social_sources', [])
            logger.info(f"使用统一配置文件: {config_file}")
        else:
            # 分别加载新闻和社媒配置
            # 新闻配置
            if news_config_file is None:
                news_config_file = "stock_news.json"
            self.news_config = CrawlingConfig(news_config_file)
            news_config_data = self.news_config.config
            
            # 社媒配置
            if social_config_file is None:
                social_config_file = "stock_social.json"
            self.social_config = CrawlingConfig(social_config_file)
            social_config_data = self.social_config.config
            
            # 从各自的配置文件中获取数据源
            # 如果配置文件中直接是数组，则使用；如果是字典且有 news_sources/social_sources 键，则提取
            if isinstance(news_config_data, list):
                self.news_sources = news_config_data
            elif isinstance(news_config_data, dict):
                self.news_sources = news_config_data.get('news_sources', news_config_data.get('sources', []))
            else:
                self.news_sources = []
            
            if isinstance(social_config_data, list):
                self.social_sources = social_config_data
            elif isinstance(social_config_data, dict):
                self.social_sources = social_config_data.get('social_sources', social_config_data.get('sources', []))
            else:
                self.social_sources = []
            
            # 合并设置（优先使用新闻配置中的设置）
            self.config_data = {
                'news_sources': self.news_sources,
                'social_sources': self.social_sources,
                'settings': news_config_data.get('settings', social_config_data.get('settings', {}))
            }
            
            logger.info(f"使用分离配置文件: 新闻={news_config_file}, 社媒={social_config_file}")
        
        # 初始化 HTTP 客户端
        self.http_client = get_http_client()
        
        # 设置请求头
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }
        
        logger.info(f"StockNewsSocialCrawler 初始化完成: use_ai={use_ai}, ai_provider={ai_provider}")
        logger.info(f"新闻数据源: {len(self.news_sources)} 个, 社媒数据源: {len(self.social_sources)} 个")
    
    def crawl_stock_news(
        self, 
        stock_code: str, 
        stock_name: Optional[str] = None,
        days: int = 7,
        max_news: int = 50,
        sources: Optional[List[str]] = None,
        progress_callback: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        """
        爬取股票新闻
        
        Args:
            stock_code: 股票代码（如 "000001"）
            stock_name: 股票名称（可选，用于搜索）
            days: 爬取最近N天的新闻
            max_news: 最大新闻数量
            sources: 指定数据源列表（可选，默认使用所有配置的源）
            progress_callback: 可选，进度回调 (phase, message, extra)，用于展示爬取过程
        
        Returns:
            新闻列表，每个新闻包含：
            - title: 标题
            - content: 内容（智能提取）
            - url: 链接
            - source: 来源
            - publish_time: 发布时间
            - sentiment: 情绪分析（如果启用AI）
            - key_points: 关键点（如果启用AI）
        """
        def _progress(phase: str, message: str, extra: Any = None) -> None:
            if progress_callback and callable(getattr(progress_callback, 'on_progress', None)):
                progress_callback.on_progress(phase, message, extra)
            elif callable(progress_callback):
                progress_callback(phase, message, extra)

        logger.info(f"开始爬取股票新闻: code={stock_code}, name={stock_name}, days={days}, max_news={max_news}")
        
        all_news = []
        
        # 优化：生成多种关键词组合，针对中文搜索环境优化
        search_terms = []
        
        # 清理股票代码（移除市场后缀，中文搜索通常不需要）
        clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                              .replace('.XSHE', '').replace('.XSHG', '').strip() if stock_code else ''
        
        # 1. 优先使用公司名称（中文搜索中，公司名通常比代码更有效）
        if stock_name:
            search_terms.append(stock_name)
        
        # 2. 添加股票代码（作为备用，某些新闻可能只提到代码）
        if clean_code:
            search_terms.append(clean_code)
        
        # 3. 添加组合关键词：公司名+股票代码（中文搜索常用格式）
        if stock_name and clean_code:
            # 中文搜索中最常用的格式（按优先级排序）
            # 格式1: "公司名 股票代码" - 最常用，空格分隔
            search_terms.append(f"{stock_name} {clean_code}")
            
            # 格式2: "公司名(股票代码)" - 中文新闻中常见格式
            search_terms.append(f"{stock_name}({clean_code})")
            
            # 格式3: "公司名：股票代码" - 中文新闻标题常用格式
            search_terms.append(f"{stock_name}：{clean_code}")
            
            # 格式4: "股票代码 公司名" - 某些新闻可能先写代码
            search_terms.append(f"{clean_code} {stock_name}")
            
            # 格式5: 带"股票"关键词的组合（提高搜索精度，但仅添加一个避免过度）
            # 只在公司名较短时添加，避免关键词过长
            if len(stock_name) <= 6:  # 公司名较短时才添加"股票"关键词
                search_terms.append(f"{stock_name}股票 {clean_code}")
        
        # 4. 对于A股，仅在必要时添加市场后缀（中文搜索中很少需要）
        # 注释掉市场后缀，因为中文新闻搜索中很少使用
        # if len(clean_code) == 6 and clean_code.isdigit() and stock_name:
        #     # 判断是上海还是深圳（仅作为最后备用）
        #     if clean_code.startswith(('60', '68')):
        #         search_terms.append(f"{stock_name} {clean_code}.SH")
        #     elif clean_code.startswith(('00', '30')):
        #         search_terms.append(f"{stock_name} {clean_code}.SZ")
        
        # 4. 去重，保持顺序（优先使用更精确的关键词）
        seen = set()
        unique_search_terms = []
        for term in search_terms:
            if term and term.strip() and term not in seen:
                seen.add(term)
                unique_search_terms.append(term.strip())
        
        search_terms = unique_search_terms
        
        # 5. 限制关键词数量，优先保留最有效的组合（避免过多关键词导致效率降低）
        # 对于中文搜索，通常5-7个关键词组合已经足够
        max_keywords = 7
        if len(search_terms) > max_keywords:
            # 保留前max_keywords个（已经按优先级排序）
            search_terms = search_terms[:max_keywords]
            logger.debug(f"🔍 [新闻搜索] 关键词数量超过限制，保留前 {max_keywords} 个")
        
        # 确保至少有一个搜索关键词
        if not search_terms:
            if clean_code:
                search_terms = [clean_code]
                logger.warning(f"⚠️ 搜索关键词为空，使用股票代码作为关键词: {clean_code}")
            elif stock_code:
                search_terms = [stock_code]
                logger.warning(f"⚠️ 搜索关键词为空，使用股票代码作为关键词: {stock_code}")
            else:
                logger.error("❌ 无法生成搜索关键词：股票代码和名称都为空")
                return []
        
        if len(search_terms) > 1:
            logger.info(f"🔍 [新闻搜索] 生成 {len(search_terms)} 个搜索关键词组合（中文优化）: {search_terms}")
        else:
            logger.info(f"🔍 [新闻搜索] 使用搜索关键词: {search_terms}")
        _progress('keywords', '搜索关键词已生成', {'keywords': search_terms[:5], 'count': len(search_terms)})

        # 确定使用的数据源
        active_sources = sources or [s['name'] for s in self.news_sources if s.get('enabled', True)]
        
        # 特殊处理：如果没有任何启用的数据源，自动启用AKShare新闻源（最可靠）
        if not active_sources:
            logger.warning("⚠️ 没有启用的新闻数据源，自动启用AKShare新闻源作为备用")
            for source_config in self.news_sources:
                if source_config.get('name') == 'AKShare新闻' or source_config.get('api_type') == 'akshare':
                    source_config['enabled'] = True
                    active_sources = ['AKShare新闻']
                    logger.info("✅ 已自动启用AKShare新闻源")
                    break
        
        # 如果仍然没有启用的源，尝试启用所有API类型的源
        if not active_sources:
            logger.warning("⚠️ 仍然没有启用的数据源，尝试启用所有API类型的新闻源")
            for source_config in self.news_sources:
                if source_config.get('type') == 'api':
                    source_config['enabled'] = True
                    active_sources.append(source_config.get('name', ''))
                    logger.info(f"✅ 已自动启用API新闻源: {source_config.get('name', '')}")
        
        if not active_sources:
            logger.error("❌ 无法找到任何可用的新闻数据源，请检查配置文件")
            _progress('sources', '无可用数据源', {'active_sources': []})
            return []
        
        logger.info(f"📰 将使用以下新闻数据源: {', '.join(active_sources)}")
        _progress('sources', '已确定数据源', {'active_sources': active_sources, 'count': len(active_sources)})

        # 计算日期范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # 遍历每个数据源
        successful_sources = 0
        failed_sources = []
        
        for source_config in self.news_sources:
            source_name = source_config.get('name', '')
            if source_name not in active_sources:
                continue
            
            # 对于AKShare新闻源，即使配置中disabled也允许使用（作为备用）
            is_akshare = source_name == 'AKShare新闻' or source_config.get('api_type') == 'akshare'
            if not source_config.get('enabled', True) and not is_akshare:
                logger.debug(f"数据源 {source_name} 已禁用，跳过")
                continue
            
            try:
                logger.info(f"📰 从 {source_name} 爬取新闻...")
                _progress('crawl_source_start', f'开始抓取数据源: {source_name}', {'source': source_name})
                max_news_per_source = max(10, max_news // max(len(active_sources), 1) + 1)  # 确保至少10条
                news_items = self._crawl_from_news_source(
                    source_config, 
                    search_terms, 
                    start_date, 
                    end_date,
                    max_news_per_source=max_news_per_source
                )
                
                if news_items:
                    all_news.extend(news_items)
                    successful_sources += 1
                    logger.info(f"✅ 从 {source_name} 获取到 {len(news_items)} 条新闻")
                    _progress('crawl_source_end', f'完成: {source_name}', {'source': source_name, 'count': len(news_items)})
                else:
                    logger.warning(f"⚠️ 从 {source_name} 未获取到新闻（可能原因：网站结构变化、反爬虫、无相关新闻等）")
                    failed_sources.append(source_name)
                    _progress('crawl_source_end', f'未获取到: {source_name}', {'source': source_name, 'count': 0})
                
                # 随机延迟，避免被封（根据数据源配置调整延迟时间）
                settings = self.config_data.get('settings', {}) if hasattr(self, 'config_data') else {}
                delay_config = source_config.get('request_delay', settings.get('request_delay', {'min': 1, 'max': 3}))
                delay_min = delay_config.get('min', 1)
                delay_max = delay_config.get('max', 3)
                time.sleep(random.uniform(delay_min, delay_max))
            except Exception as e:
                logger.error(f"❌ 从 {source_name} 爬取新闻失败: {e}", exc_info=True)
                failed_sources.append(source_name)
                # 继续尝试其他数据源，不中断整个流程
                continue
        
        # 输出统计信息
        if successful_sources > 0:
            logger.info(f"✅ 成功从 {successful_sources} 个数据源获取新闻")
        if failed_sources:
            logger.warning(f"⚠️ {len(failed_sources)} 个数据源失败: {', '.join(failed_sources)}")
        
        # 去重和排序
        original_count = len(all_news)
        all_news = self._deduplicate_news(all_news)
        dedup_count = len(all_news)
        if original_count != dedup_count:
            logger.info(f"📊 去重前: {original_count} 条，去重后: {dedup_count} 条")
        _progress('dedup', '去重与排序', {'before': original_count, 'after': dedup_count})
        all_news = sorted(all_news, key=lambda x: x.get('publish_time', ''), reverse=True)

        # 过滤乱码新闻
        before_filter = len(all_news)
        all_news = filter_garbled_news(all_news)
        after_filter = len(all_news)
        if before_filter != after_filter:
            logger.info(f"📊 过滤乱码前: {before_filter} 条，过滤后: {after_filter} 条")
        _progress('filter', '过滤乱码与无效项', {'before': before_filter, 'after': after_filter})

        # 限制数量
        all_news = all_news[:max_news]

        # 输出最终统计
        if len(all_news) > 0:
            logger.info(f"✅ 爬取完成，共获取 {len(all_news)} 条有效新闻")
            # 按来源统计
            from collections import Counter
            source_counts = Counter([n.get('source', 'unknown') for n in all_news])
            logger.info(f"📊 新闻来源分布: {dict(source_counts)}")
        else:
            logger.warning(f"⚠️ 爬取完成，但未获取到任何新闻")
            logger.warning(f"💡 可能的原因：")
            logger.warning(f"   1. 该股票在最近 {days} 天内没有相关新闻")
            logger.warning(f"   2. 所有数据源都失败或被反爬虫拦截")
            logger.warning(f"   3. 搜索关键词不正确（当前关键词: {search_terms}）")
            logger.warning(f"   4. 网站结构变化导致解析失败")
            logger.warning(f"💡 建议：")
            logger.warning(f"   - 尝试增加搜索天数（days参数）")
            logger.warning(f"   - 检查股票代码是否正确（当前: {stock_code}）")
            logger.warning(f"   - 尝试使用AKShare新闻源（最可靠）")
        
        return all_news
    
    def _crawl_from_news_source(
        self,
        source_config: Dict,
        search_terms: List[str],
        start_date: datetime,
        end_date: datetime,
        max_news_per_source: int = 20
    ) -> List[Dict[str, Any]]:
        """
        从指定新闻源爬取新闻
        
        Args:
            source_config: 数据源配置
            search_terms: 搜索关键词列表
            start_date: 开始日期
            end_date: 结束日期
            max_news_per_source: 每个源最大新闻数
        
        Returns:
            新闻列表
        """
        source_name = source_config.get('name', '')
        source_type = source_config.get('type', 'web')  # web, api, rss
        api_type = source_config.get('api_type', 'http')  # http, akshare, custom
        
        news_items = []
        
        # 对于AKShare新闻源，只使用股票代码（从多个关键词中找到股票代码）
        if source_type == 'api' and (source_name == "AKShare新闻" or api_type == "akshare"):
            # AKShare只接受股票代码，需要从多个关键词中找到股票代码
            stock_code_term = None
            
            # 优化：遍历所有关键词，找到股票代码（优先使用纯数字代码）
            for term in search_terms:
                # 清理关键词，移除市场后缀
                clean_term = term.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                               .replace('.XSHE', '').replace('.XSHG', '').strip()
                
                # 检查是否为6位数字的股票代码（最优先）
                if clean_term.isdigit() and len(clean_term) == 6:
                    stock_code_term = clean_term
                    logger.info(f"[AKShare新闻] ✅ 从关键词 '{term}' 中提取股票代码: {stock_code_term}")
                    break
                # 如果关键词包含股票代码（如 "公司名 000001"），尝试提取
                elif len(clean_term) > 6:
                    # 尝试从组合关键词中提取6位数字代码
                    code_match = re.search(r'\b(\d{6})\b', clean_term)
                    if code_match:
                        stock_code_term = code_match.group(1)
                        logger.info(f"[AKShare新闻] ✅ 从组合关键词 '{term}' 中提取股票代码: {stock_code_term}")
                        break
            
            # 如果还没找到，尝试从第一个关键词获取（可能是公司名）
            if not stock_code_term and search_terms:
                first_term = search_terms[0]
                logger.debug(f"[AKShare新闻] 尝试从公司名 '{first_term}' 获取股票代码...")
                actual_code = self._get_stock_code_from_name(first_term)
                if actual_code:
                    stock_code_term = actual_code
                    logger.info(f"[AKShare新闻] ✅ 从公司名 '{first_term}' 获取股票代码: {stock_code_term}")
            
            # 如果仍然没找到，尝试从所有关键词中查找（更宽松的匹配）
            if not stock_code_term:
                for term in search_terms:
                    clean_term = term.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                                   .replace('.XSHE', '').replace('.XSHG', '').strip()
                    # 尝试匹配任何6位数字
                    code_match = re.search(r'(\d{6})', clean_term)
                    if code_match:
                        potential_code = code_match.group(1)
                        # 验证是否是有效的A股代码格式
                        if potential_code.startswith(('0', '3', '6')):
                            stock_code_term = potential_code
                            logger.info(f"[AKShare新闻] ✅ 从关键词 '{term}' 中提取潜在股票代码: {stock_code_term}")
                            break
            
            if stock_code_term:
                try:
                    logger.info(f"[AKShare新闻] 🚀 使用股票代码 {stock_code_term} 获取新闻（最多 {max_news_per_source} 条）")
                    items = self._crawl_api_news(source_config, stock_code_term, start_date, end_date, max_news_per_source)
                    if items:
                        news_items.extend(items)
                        logger.info(f"[AKShare新闻] ✅ 成功获取 {len(items)} 条新闻")
                    else:
                        logger.warning(f"[AKShare新闻] ⚠️ 未获取到新闻（可能原因：该股票近期无新闻、API限制等）")
                except Exception as e:
                    logger.error(f"[AKShare新闻] ❌ 获取新闻失败: {e}", exc_info=True)
            else:
                logger.error(f"[AKShare新闻] ❌ 无法从关键词列表中找到有效的股票代码")
                logger.debug(f"[AKShare新闻] 关键词列表: {search_terms}")
                logger.debug(f"[AKShare新闻] 提示：请确保传入有效的6位A股代码（如000001、600519等）")
        else:
            # 其他数据源，遍历所有搜索词，尽可能获取更多新闻
            # 优化策略：对每个关键词都尝试搜索，不因一个失败就停止
            for term in search_terms:
                try:
                    logger.debug(f"🔍 [新闻搜索] 尝试搜索关键词: '{term}' (数据源: {source_name})")
                    
                    if source_type == 'web':
                        items = self._crawl_web_news(source_config, term, start_date, end_date, max_news_per_source)
                    elif source_type == 'api':
                        items = self._crawl_api_news(source_config, term, start_date, end_date, max_news_per_source)
                    elif source_type == 'rss':
                        items = self._crawl_rss_news(source_config, term, start_date, end_date, max_news_per_source)
                    else:
                        logger.warning(f"不支持的数据源类型: {source_type}")
                        continue
                    
                    if items:
                        news_items.extend(items)
                        logger.info(f"✅ [新闻搜索] 关键词 '{term}' 获取到 {len(items)} 条新闻 (数据源: {source_name})")
                    else:
                        logger.debug(f"⚠️ [新闻搜索] 关键词 '{term}' 未获取到新闻 (数据源: {source_name})")
                    
                    # 如果已经获取足够的新闻，可以提前停止（但继续尝试其他关键词可能获得更多）
                    # 为了尽可能获取更多新闻，我们继续尝试所有关键词
                    # if len(news_items) >= max_news_per_source:
                    #     break
                        
                except Exception as e:
                    logger.warning(f"⚠️ [新闻搜索] 从 {source_name} 搜索 '{term}' 失败: {e}")
                    # 继续尝试下一个关键词，不因单个失败而停止
                    continue
        
        return news_items[:max_news_per_source]
    
    def _crawl_web_news(
        self,
        source_config: Dict,
        search_term: str,
        start_date: datetime,
        end_date: datetime,
        max_news: int
    ) -> List[Dict[str, Any]]:
        """
        从网页爬取新闻
        
        Args:
            source_config: 数据源配置
            search_term: 搜索关键词
            start_date: 开始日期
            end_date: 结束日期
            max_news: 最大新闻数
        
        Returns:
            新闻列表
        """
        source_name = source_config.get('name', '')
        base_url = source_config.get('base_url', '')
        search_url_template = source_config.get('search_url_template', '')
        selectors = source_config.get('selectors', {})
        
        news_items = []
        
        try:
            # 构建搜索URL
            if search_url_template:
                search_url = search_url_template.format(
                    keyword=quote(search_term),
                    start_date=start_date.strftime('%Y%m%d'),
                    end_date=end_date.strftime('%Y%m%d')
                )
            else:
                # 默认搜索URL格式
                search_url = f"{base_url}/search?q={quote(search_term)}"
            
            logger.debug(f"爬取URL: {search_url}")
            
            # 发送请求（带重试）- 使用数据源特定配置或全局配置
            settings = self.config_data.get('settings', {}) if hasattr(self, 'config_data') else {}
            max_retries = source_config.get('max_retries', settings.get('max_retries', 3))
            timeout = source_config.get('timeout', settings.get('timeout', 10))
            retry_delay = source_config.get('retry_delay', 1.0)  # 默认1秒，避免指数退避过长
            
            html_content = None
            last_error = None
            
            for attempt in range(max_retries):
                try:
                    logger.debug(f"[{source_name}] 请求尝试 {attempt+1}/{max_retries}: {search_url[:80]}...")
                    response = self.http_client.request(
                        method='GET',
                        url=search_url,
                        headers=self.headers,
                        timeout=timeout
                    )
                    if response is None:
                        last_error = "请求返回None"
                        logger.warning(f"[{source_name}] [{attempt+1}/{max_retries}] {last_error}")
                        if attempt < max_retries - 1:
                            time.sleep(retry_delay)
                            continue
                        return news_items
                    
                    # 检查响应状态
                    if hasattr(response, 'status_code'):
                        if response.status_code == 404:
                            logger.warning(f"[{source_name}] 页面不存在 (404): {search_url}")
                            return news_items  # 404不需要重试
                        elif response.status_code == 403:
                            logger.warning(f"[{source_name}] 访问被拒绝 (403): {search_url}，可能被反爬虫拦截")
                            if attempt < max_retries - 1:
                                time.sleep(retry_delay * 2)  # 403时延迟更久
                                continue
                            return news_items
                        elif response.status_code != 200:
                            last_error = f"HTTP状态码: {response.status_code}"
                            logger.warning(f"[{source_name}] [{attempt+1}/{max_retries}] 请求失败: {last_error}")
                            if attempt < max_retries - 1:
                                time.sleep(retry_delay)
                                continue
                            return news_items
                    
                    # 获取HTML内容
                    html_content = response.text if hasattr(response, 'text') else str(response)
                    if not html_content or len(html_content) < 100:
                        last_error = f"响应内容过短: {len(html_content) if html_content else 0} 字符"
                        logger.warning(f"[{source_name}] [{attempt+1}/{max_retries}] {last_error}")
                        if attempt < max_retries - 1:
                            time.sleep(retry_delay)
                            continue
                        return news_items
                    
                    # 检查是否包含错误提示（如"访问过于频繁"等）
                    html_lower = html_content.lower()
                    if any(keyword in html_lower for keyword in ['访问过于频繁', 'rate limit', 'too many requests', '验证码', 'captcha']):
                        last_error = "检测到反爬虫限制"
                        logger.warning(f"[{source_name}] [{attempt+1}/{max_retries}] {last_error}")
                        if attempt < max_retries - 1:
                            time.sleep(retry_delay * 3)  # 反爬虫时延迟更久
                            continue
                        return news_items
                    
                    # 成功获取内容，跳出重试循环
                    logger.debug(f"[{source_name}] ✅ 成功获取HTML内容: {len(html_content)} 字符")
                    break
                    
                except Exception as e:
                    last_error = f"请求异常: {str(e)}"
                    logger.warning(f"[{source_name}] [{attempt+1}/{max_retries}] {last_error}")
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay)
                        continue
                    logger.error(f"[{source_name}] ❌ 请求最终失败: {last_error}", exc_info=True)
                    return news_items
            
            if not html_content:
                logger.error(f"[{source_name}] ❌ 无法获取HTML内容: {search_url}")
                if last_error:
                    logger.error(f"[{source_name}] 最后错误: {last_error}")
                return news_items
            
            # 使用智能解析提取内容
            try:
                extracted = self.extractor.extract_from_html(html_content, url=search_url)
                
                # 如果智能解析成功，使用解析结果
                if extracted and not extracted.get('error'):
                    # 从解析结果中提取新闻列表
                    news_items = self._extract_news_from_parsed_content(extracted, source_name, selectors)
                    if news_items:
                        logger.info(f"[{source_name}] ✅ 智能解析找到 {len(news_items)} 条新闻")
                    else:
                        logger.debug(f"[{source_name}] 智能解析成功但未提取到新闻，尝试规则解析")
                        news_items = self._extract_news_with_selectors(html_content, selectors, source_name)
                        if news_items:
                            logger.info(f"[{source_name}] ✅ 规则解析找到 {len(news_items)} 条新闻")
                else:
                    # 降级到规则解析
                    logger.debug(f"[{source_name}] 智能解析失败，使用规则解析")
                    if extracted and extracted.get('error'):
                        logger.debug(f"[{source_name}] 智能解析错误: {extracted.get('error')}")
                    news_items = self._extract_news_with_selectors(html_content, selectors, source_name)
                    if news_items:
                        logger.info(f"[{source_name}] ✅ 规则解析找到 {len(news_items)} 条新闻")
            except Exception as e:
                logger.warning(f"[{source_name}] 智能解析异常，降级到规则解析: {e}")
                news_items = self._extract_news_with_selectors(html_content, selectors, source_name)
                if news_items:
                    logger.info(f"[{source_name}] ✅ 规则解析找到 {len(news_items)} 条新闻")
            
            # 智能解析每条新闻的详情
            for item in news_items[:max_news]:
                if item.get('url') and self.use_ai:
                    try:
                        # 确保URL是绝对URL
                        url = item['url']
                        if url:
                            base_url = selectors.get('base_url', source_config.get('base_url', ''))
                            url = self._normalize_url(url, base_url)
                            item['url'] = url
                            
                            # 只有URL有效时才尝试爬取详情
                            if url.startswith('http'):
                                detail = self._crawl_news_detail(url, source_config)
                                if detail:
                                    item.update(detail)
                            else:
                                logger.warning(f"URL格式无效，跳过详情爬取: {url}")
                    except Exception as e:
                        logger.debug(f"解析新闻详情失败: {item.get('url')}, error={e}")
                        # 继续处理，不中断
                        pass
            
        except Exception as e:
            logger.error(f"爬取网页新闻失败: {e}", exc_info=True)
        
        return news_items
    
    def _crawl_api_news(
        self,
        source_config: Dict,
        search_term: str,
        start_date: datetime,
        end_date: datetime,
        max_news: int
    ) -> List[Dict[str, Any]]:
        """
        从API爬取新闻
        
        Args:
            source_config: 数据源配置
            search_term: 搜索关键词（可能是股票代码）
            start_date: 开始日期
            end_date: 结束日期
            max_news: 最大新闻数
        
        Returns:
            新闻列表
        """
        source_name = source_config.get('name', '')
        api_url = source_config.get('api_url', '')
        api_type = source_config.get('api_type', 'http')  # http, akshare, custom
        
        news_items = []
        
        try:
            # 特殊处理：AKShare新闻API
            if source_name == "AKShare新闻" or api_type == "akshare":
                return self._crawl_akshare_news(search_term, max_news)
            
            # 标准HTTP API处理
            api_key = source_config.get('api_key', '')
            params_template = source_config.get('params_template', {})
            
            # 构建API参数
            params = {}
            for key, value_template in params_template.items():
                if isinstance(value_template, str):
                    params[key] = value_template.format(
                        keyword=search_term,
                        start_date=start_date.strftime('%Y-%m-%d'),
                        end_date=end_date.strftime('%Y-%m-%d')
                    )
                else:
                    params[key] = value_template
            
            if api_key:
                params['api_key'] = api_key
            
            # 发送API请求
            try:
                response = self.http_client.request(
                    method='GET',
                    url=api_url,
                    params=params,
                    headers=self.headers,
                    timeout=10
                )
                if response is None:
                    logger.warning(f"API请求返回None: {api_url}")
                    return news_items
                
                # 检查响应状态
                if hasattr(response, 'status_code') and response.status_code != 200:
                    logger.warning(f"API请求失败: {api_url}, status={response.status_code}")
                    return news_items
                
                # 解析API响应
                try:
                    if hasattr(response, 'json'):
                        api_data = response.json()
                    else:
                        api_data = response.text if hasattr(response, 'text') else str(response)
                except Exception as e:
                    logger.debug(f"解析API响应失败，使用文本: {e}")
                    api_data = response.text if hasattr(response, 'text') else str(response)
            except Exception as e:
                logger.error(f"API请求异常: {api_url}, error={e}", exc_info=True)
                return news_items
            
            # 使用智能解析提取内容
            extracted = self.extractor.extract_from_api(api_data)
            
            # 从解析结果中提取新闻列表
            if extracted and not extracted.get('error'):
                news_items = self._extract_news_from_api_response(extracted, source_name, source_config)
            
        except Exception as e:
            logger.error(f"爬取API新闻失败: {e}", exc_info=True)
        
        return news_items
    
    def _format_stock_code_for_xueqiu(self, stock_code: str) -> str:
        """
        将股票代码格式化为雪球格式（SZ/SH前缀）
        
        Args:
            stock_code: 股票代码（如 "000001", "600519"）
        
        Returns:
            格式化后的股票代码（如 "SZ000001", "SH600519"）
        """
        if not stock_code or len(stock_code) < 6:
            return stock_code
        
        # 清理股票代码，移除已有前缀
        clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                              .replace('.XSHE', '').replace('.XSHG', '').strip()
        
        # 判断是深圳还是上海
        if clean_code.startswith(('0', '3')):  # 深圳股票
            return f"SZ{clean_code}"
        elif clean_code.startswith('6'):  # 上海股票
            return f"SH{clean_code}"
        else:
            # 无法判断，返回原代码
            return clean_code
    
    def _get_stock_code_from_name(self, stock_name: str) -> Optional[str]:
        """
        从股票名称获取股票代码
        
        Args:
            stock_name: 股票名称（如 "万科A"）
        
        Returns:
            股票代码（6位数字），如果找不到返回None
        """
        if not stock_name:
            return None
        
        try:
            # 方法1: 从数据库查询
            try:
                import joestock.lib.database as mdb
                import joestock.core.tablestructure as tbs
                
                table_name = tbs.TABLE_CN_STOCK_SPOT['name']
                sql = f"SELECT code FROM `{table_name}` WHERE name = %s LIMIT 1"
                result = mdb.executeSql(sql, (stock_name,))
                
                if result and len(result) > 0:
                    code = result[0][0] if isinstance(result[0], (list, tuple)) else result[0].get('code', '')
                    if code and len(str(code)) == 6 and str(code).isdigit():
                        logger.info(f"[AKShare新闻] 从数据库找到股票代码: {stock_name} -> {code}")
                        return str(code)
            except Exception as e:
                logger.debug(f"[AKShare新闻] 数据库查询失败: {e}")
            
            # 方法2: 使用已知映射表（常见股票）
            stock_name_mapping = {
                '万科A': '000002',
                '平安银行': '000001',
                '贵州茅台': '600519',
                '五粮液': '000858',
                '招商银行': '600036',
                '中国平安': '601318',
                '工商银行': '601398',
                '建设银行': '601939',
                '农业银行': '601288',
                '中国银行': '601988',
            }
            
            if stock_name in stock_name_mapping:
                code = stock_name_mapping[stock_name]
                logger.info(f"[AKShare新闻] 从映射表找到股票代码: {stock_name} -> {code}")
                return code
            
            # 方法3: 尝试使用搜索功能（如果可用）
            try:
                from joestock.aianalysis.core.dataflow.stock_api import search_stocks
                results = search_stocks(stock_name)
                if results and len(results) > 0:
                    for stock in results:
                        if 'error' not in stock:
                            code = stock.get('code', '')
                            name = stock.get('name', '')
                            if code and len(str(code)) == 6 and str(code).isdigit():
                                if name == stock_name or stock_name in name:
                                    logger.info(f"[AKShare新闻] 从搜索找到股票代码: {stock_name} -> {code}")
                                    return str(code)
            except Exception as e:
                logger.debug(f"[AKShare新闻] 搜索功能不可用: {e}")
            
        except Exception as e:
            logger.debug(f"[AKShare新闻] 获取股票代码失败: {e}")
        
        return None
    
    def _crawl_akshare_news(self, stock_code: str, max_news: int) -> List[Dict[str, Any]]:
        """
        使用AKShare获取股票新闻
        
        Args:
            stock_code: 股票代码（6位数字，如 "000001"）或股票名称（如 "平安银行"）
            max_news: 最大新闻数
        
        Returns:
            新闻列表
        """
        news_items = []
        
        try:
            # 清理股票代码
            clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                                  .replace('.XSHE', '').replace('.XSHG', '').strip()
            
            # 验证A股代码格式（6位数字）
            if not clean_code.isdigit() or len(clean_code) != 6:
                logger.warning(f"[AKShare新闻] 输入不是股票代码格式: {stock_code} -> {clean_code}")
                # 尝试从股票名称获取股票代码
                actual_code = self._get_stock_code_from_name(stock_code)
                if actual_code:
                    clean_code = actual_code
                    logger.info(f"[AKShare新闻] 已从股票名称转换为代码: {stock_code} -> {clean_code}")
                else:
                    logger.warning(f"[AKShare新闻] 无法从股票名称获取代码，跳过: {stock_code}")
                    return news_items
            
            logger.info(f"[AKShare新闻] 开始获取股票 {clean_code} 的新闻")
            
            # 导入AKShare工具函数
            try:
                from joestock.aianalysis.core.dataflow.akshare_utils import get_stock_news_em
            except ImportError as e:
                logger.error(f"[AKShare新闻] 无法导入get_stock_news_em: {e}")
                return news_items
            
            # 获取新闻
            try:
                logger.debug(f"[AKShare新闻] 调用 get_stock_news_em('{clean_code}', max_news={max_news})")
                news_df = get_stock_news_em(clean_code, max_news=max_news)
                logger.debug(f"[AKShare新闻] API返回类型: {type(news_df)}, 是否为空: {news_df is None or (hasattr(news_df, 'empty') and news_df.empty)}")
            except ImportError as e:
                logger.warning(f"[AKShare新闻] ⚠️ 无法导入get_stock_news_em函数: {e}")
                logger.warning(f"[AKShare新闻] 请确保已安装AKShare库并正确配置，将尝试其他新闻源")
                return news_items  # 返回空列表，让调用者继续尝试其他源
            except Exception as e:
                # JSON解析错误或其他异常，记录但不中断流程
                error_msg = str(e)
                if "JSON" in error_msg or "Expecting value" in error_msg:
                    logger.warning(f"[AKShare新闻] ⚠️ API返回非JSON数据（可能原因：API接口变更、网络问题、该股票无新闻等）")
                    logger.debug(f"[AKShare新闻] 错误详情: {e}")
                else:
                    logger.warning(f"[AKShare新闻] ⚠️ API调用异常: {e}")
                    logger.debug(f"[AKShare新闻] 可能原因：网络问题、API限制、股票代码无效等")
                # 不返回空列表，而是返回已获取的新闻（如果有），让调用者继续尝试其他源
                return news_items
            
            # 处理返回结果
            if news_df is None:
                logger.debug(f"[AKShare新闻] API返回None（该股票可能没有新闻）")
                return news_items  # 返回空列表，让调用者继续尝试其他源
            elif hasattr(news_df, 'empty') and not news_df.empty:
                for _, row in news_df.iterrows():
                    title = str(row.get('标题', ''))
                    content = str(row.get('内容', ''))
                    
                    # 清理乱码
                    title = clean_garbled_text(title)
                    content = clean_garbled_text(content)
                    
                    # 如果清理后标题为空或包含过多乱码，跳过
                    if not title.strip() or is_garbled_text(title, threshold=0.2):
                        continue
                    
                    # 如果内容包含过多乱码，清空内容
                    if content and is_garbled_text(content, threshold=0.3):
                        content = ''
                    
                    news_item = {
                        'title': title,
                        'content': content,
                        'url': str(row.get('链接', '')),
                        'publish_time': str(row.get('时间', '')),
                        'source': 'AKShare-东方财富'
                    }
                    news_items.append(news_item)
                
                logger.info(f"[AKShare新闻] ✅ 成功获取 {len(news_items)} 条新闻")
            elif hasattr(news_df, 'empty') and news_df.empty:
                logger.warning(f"[AKShare新闻] ⚠️ API返回空DataFrame（该股票可能没有新闻）")
            else:
                logger.warning(f"[AKShare新闻] ⚠️ API返回了意外的数据类型: {type(news_df)}")
                
        except ImportError as e:
            logger.error(f"[AKShare新闻] 无法导入AKShare工具: {e}")
        except Exception as e:
            logger.error(f"[AKShare新闻] 获取失败: {e}", exc_info=True)
        
        return news_items
    
    def _crawl_rss_news(
        self,
        source_config: Dict,
        search_term: str,
        start_date: datetime,
        end_date: datetime,
        max_news: int
    ) -> List[Dict[str, Any]]:
        """
        从RSS源爬取新闻
        
        Args:
            source_config: 数据源配置
            search_term: 搜索关键词
            start_date: 开始日期
            end_date: 结束日期
            max_news: 最大新闻数
        
        Returns:
            新闻列表
        """
        # TODO: 实现RSS解析
        logger.warning("RSS新闻源暂未实现")
        return []
    
    def _crawl_news_detail(self, url: str, source_config: Dict) -> Optional[Dict[str, Any]]:
        """
        爬取新闻详情页并智能解析
        
        Args:
            url: 新闻详情页URL
            source_config: 数据源配置
        
        Returns:
            解析后的新闻详情
        """
        try:
            response = self.http_client.request(
                method='GET',
                url=url,
                headers=self.headers,
                timeout=10
            )
            if response is None:
                return None
            
            # 检查响应状态
            if hasattr(response, 'status_code') and response.status_code != 200:
                return None
            
            # 获取HTML内容
            html_content = response.text if hasattr(response, 'text') else str(response)
            if not html_content:
                return None
            
            # 使用智能解析提取详情
            extracted = self.extractor.extract_from_html(html_content, url=url)
            
            if extracted and not extracted.get('error'):
                detail = {
                    'content': extracted.get('content', ''),
                    'description': extracted.get('description', ''),
                    'key_points': extracted.get('key_points', []),
                    'metadata': extracted.get('metadata', {}),
                }
                
                # 如果启用AI，进行情绪分析
                if self.use_ai and self.extractor.ai_parser:
                    sentiment = self._analyze_sentiment(extracted.get('content', ''))
                    if sentiment:
                        detail['sentiment'] = sentiment
                
                return detail
            
        except Exception as e:
            logger.debug(f"爬取新闻详情失败: {url}, error={e}")
        
        return None
    
    def _extract_news_from_parsed_content(
        self, 
        extracted: Dict[str, Any], 
        source_name: str,
        selectors: Dict
    ) -> List[Dict[str, Any]]:
        """
        从智能解析结果中提取新闻列表
        
        Args:
            extracted: 智能解析结果
            source_name: 数据源名称
            selectors: 选择器配置（备用）
        
        Returns:
            新闻列表
        """
        news_items = []
        
        # 获取base_url用于处理相对URL
        base_url = selectors.get('base_url', '') if isinstance(selectors, dict) else ''
        
        # 尝试从结构化数据中提取
        if 'structured_data' in extracted:
            structured = extracted['structured_data']
            if isinstance(structured, list):
                for item in structured:
                    if isinstance(item, dict):
                        url = item.get('url', item.get('link', ''))
                        # 处理相对URL
                        if url and base_url:
                            url = self._normalize_url(url, base_url)
                        news_items.append({
                            'title': item.get('title', ''),
                            'url': url,
                            'content': item.get('content', item.get('description', '')),
                            'publish_time': item.get('publish_time', item.get('time', '')),
                            'source': source_name,
                        })
        
        # 尝试从链接中提取
        if not news_items and 'links' in extracted:
            for link in extracted.get('links', []):
                if isinstance(link, dict):
                    url = link.get('url', link.get('href', ''))
                    # 处理相对URL
                    if url and base_url:
                        url = self._normalize_url(url, base_url)
                    
                    title = link.get('text', '')
                    
                    # 清理乱码
                    title = clean_garbled_text(title) if title else ''
                    
                    # 如果清理后标题为空或包含过多乱码，跳过
                    if not title.strip() or (title and is_garbled_text(title, threshold=0.2)):
                        continue
                    
                    news_items.append({
                        'title': title,
                        'url': url,
                        'source': source_name,
                    })
        
        return news_items
    
    def _normalize_url(self, url: str, base_url: str = '') -> str:
        """
        将相对URL转换为绝对URL
        
        Args:
            url: 可能是相对或绝对的URL
            base_url: 基础URL，用于处理相对URL
        
        Returns:
            绝对URL
        """
        if not url:
            return ''
        
        # 已经是绝对URL
        if url.startswith('http://') or url.startswith('https://'):
            return url
        
        # 协议相对URL（//example.com/path）
        if url.startswith('//'):
            return 'https:' + url
        
        # 绝对路径（/path/to/page）
        if url.startswith('/'):
            if base_url:
                return urljoin(base_url, url)
            else:
                logger.warning(f"相对URL需要base_url但未提供: {url}")
                return url
        
        # 相对路径（path/to/page）
        if base_url:
            return urljoin(base_url, url)
        
        return url
    
    def _extract_news_with_selectors(
        self, 
        html_content: str, 
        selectors: Dict, 
        source_name: str
    ) -> List[Dict[str, Any]]:
        """
        使用选择器从HTML提取新闻（规则解析）
        
        Args:
            html_content: HTML内容
            selectors: 选择器配置
            source_name: 数据源名称
        
        Returns:
            新闻列表
        """
        from bs4 import BeautifulSoup
        
        news_items = []
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 获取新闻列表容器（支持多个选择器）
            list_selector = selectors.get('list', '')
            news_elements = []
            
            if list_selector:
                # 支持多个选择器（列表或单个字符串）
                if isinstance(list_selector, str):
                    list_selectors = [list_selector]
                elif isinstance(list_selector, list):
                    list_selectors = list_selector
                else:
                    list_selectors = []
                
                # 按优先级尝试每个选择器
                for selector in list_selectors:
                    if selector:
                        try:
                            elements = soup.select(selector)
                            if elements:
                                news_elements = elements
                                logger.debug(f"[{source_name}] 使用列表选择器 '{selector}' 找到 {len(elements)} 个元素")
                                break
                        except Exception as e:
                            logger.debug(f"[{source_name}] 选择器 '{selector}' 执行失败: {e}")
                            continue
                
                # 如果所有选择器都失败，尝试默认查找
                if not news_elements:
                    logger.debug(f"[{source_name}] 所有列表选择器都失败，尝试默认查找")
                    # 对于百度新闻，尝试更宽松的查找
                    if source_name == "百度新闻":
                        # 尝试查找包含h3标题的div容器
                        h3_elements = soup.find_all('h3')
                        for h3 in h3_elements:
                            parent = h3.find_parent('div')
                            if parent and parent not in news_elements:
                                # 检查是否包含链接
                                if h3.find('a'):
                                    news_elements.append(parent)
                        if news_elements:
                            logger.debug(f"[{source_name}] 通过h3标题找到 {len(news_elements)} 个可能的新闻元素")
                    else:
                        news_elements = soup.find_all(['div', 'li'], class_=lambda x: x and ('news' in str(x).lower() or 'item' in str(x).lower() or 'result' in str(x).lower()))
            else:
                # 默认查找
                news_elements = soup.find_all(['div', 'li'], class_=lambda x: x and ('news' in str(x).lower() or 'item' in str(x).lower()))
            
            if len(news_elements) == 0:
                logger.warning(f"[{source_name}] 未找到匹配的新闻元素，选择器可能已过时")
                logger.debug(f"[{source_name}] 使用的列表选择器: {list_selector}")
                logger.debug(f"[{source_name}] HTML内容长度: {len(html_content)}")
                
                # 对于百度新闻，尝试更激进的查找策略
                if source_name == "百度新闻":
                    logger.debug(f"[{source_name}] 尝试百度新闻备用查找策略...")
                    # 策略1: 查找所有包含h3和a标签的div
                    h3_links = soup.find_all('h3')
                    for h3 in h3_links:
                        if h3.find('a'):
                            parent = h3.find_parent('div')
                            if parent and parent not in news_elements:
                                news_elements.append(parent)
                    if news_elements:
                        logger.info(f"[{source_name}] ✅ 通过备用策略找到 {len(news_elements)} 个新闻元素")
                    else:
                        # 策略2: 查找所有包含链接的div容器
                        all_links = soup.find_all('a', href=True)
                        for link in all_links[:50]:  # 限制数量避免过多
                            if '/link?url=' in link.get('href', '') or 'http' in link.get('href', ''):
                                parent = link.find_parent('div')
                                if parent and parent not in news_elements:
                                    news_elements.append(parent)
                        if news_elements:
                            logger.info(f"[{source_name}] ✅ 通过链接查找找到 {len(news_elements)} 个新闻元素")
                
                # 尝试查找可能的新闻容器
                if not news_elements:
                    possible_containers = soup.find_all(['div', 'li', 'article'], 
                        class_=lambda x: x and ('news' in str(x).lower() or 'item' in str(x).lower() or 'list' in str(x).lower()))
                    if len(possible_containers) > 0:
                        logger.debug(f"[{source_name}] 找到 {len(possible_containers)} 个可能的新闻容器（但选择器不匹配）")
            
            for elem in news_elements:
                try:
                    # 提取标题（支持多个选择器）
                    title = ''
                    title_selectors = selectors.get('title', 'a')
                    if isinstance(title_selectors, str):
                        title_selectors = [title_selectors]
                    elif not isinstance(title_selectors, list):
                        title_selectors = ['a']
                    
                    title_elem = None
                    for selector in title_selectors:
                        title_elem = elem.select_one(selector) if selector else elem.find('a')
                        if title_elem:
                            title = title_elem.get_text(strip=True)
                            if title:
                                break
                    
                    if not title:
                        continue
                    
                    # 提取链接
                    url = ''
                    if title_elem:
                        # 如果title_elem是a标签，直接获取href
                        if title_elem.name == 'a' and title_elem.get('href'):
                            url = title_elem['href']
                        # 如果title_elem是h3，查找内部的a标签
                        elif title_elem.name == 'h3':
                            inner_a = title_elem.find('a')
                            if inner_a and inner_a.get('href'):
                                url = inner_a['href']
                        # 否则在元素内查找a标签
                        else:
                            link_elem = elem.find('a')
                            if link_elem and link_elem.get('href'):
                                url = link_elem['href']
                    
                    # 处理百度跳转链接（如果是百度新闻）
                    if source_name == "百度新闻" and url:
                        # 处理多种百度跳转链接格式
                        if '/link?url=' in url or '/link?' in url:
                            try:
                                from urllib.parse import urlparse, parse_qs, unquote
                                parsed = urlparse(url)
                                params = parse_qs(parsed.query)
                                if 'url' in params:
                                    url = unquote(params['url'][0])
                                elif 'wd' in params:
                                    # 某些情况下链接在wd参数中
                                    url = unquote(params['wd'][0])
                            except Exception as e:
                                logger.debug(f"[{source_name}] 解析百度跳转链接失败: {e}")
                        # 处理相对路径
                        elif url.startswith('/'):
                            url = 'https://www.baidu.com' + url
                    
                    # 处理相对URL：转换为绝对URL
                    if url:
                        base_url = selectors.get('base_url', '')
                        url = self._normalize_url(url, base_url)
                    
                    # 提取时间（支持多个选择器）
                    publish_time = ''
                    time_selectors = selectors.get('time', '')
                    if isinstance(time_selectors, str):
                        time_selectors = [time_selectors] if time_selectors else []
                    elif not isinstance(time_selectors, list):
                        time_selectors = []
                    
                    for selector in time_selectors:
                        time_elem = elem.select_one(selector) if selector else None
                        if time_elem:
                            publish_time = time_elem.get_text(strip=True)
                            if publish_time:
                                break
                    
                    # 对于百度新闻，如果时间选择器失败，尝试从来源信息中提取
                    if not publish_time and source_name == "百度新闻":
                        # 百度新闻的来源和时间通常在同一个元素中，格式如"来源 时间"
                        source_elem = elem.select_one('.c-author, .c-color-gray, .c-row span')
                        if source_elem:
                            source_text = source_elem.get_text(strip=True)
                            # 尝试提取时间部分（通常包含数字和日期格式）
                            import re
                            time_patterns = [
                                r'\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?\s*\d{1,2}:\d{2}',
                                r'\d{1,2}[-月]\d{1,2}[日]?\s*\d{1,2}:\d{2}',
                                r'\d{1,2}小时前',
                                r'\d{1,2}天前',
                                r'\d{4}-\d{2}-\d{2}',
                            ]
                            for pattern in time_patterns:
                                match = re.search(pattern, source_text)
                                if match:
                                    publish_time = match.group()
                                    break
                    
                    # 提取摘要（支持多个选择器）
                    content = ''
                    content_selectors = selectors.get('content', '')
                    if isinstance(content_selectors, str):
                        content_selectors = [content_selectors] if content_selectors else []
                    elif not isinstance(content_selectors, list):
                        content_selectors = []
                    
                    for selector in content_selectors:
                        content_elem = elem.select_one(selector) if selector else None
                        if content_elem:
                            content = content_elem.get_text(strip=True)
                            if content:
                                break
                    
                    # 提取来源（如果配置了）
                    source = source_name
                    source_selectors = selectors.get('source', '')
                    if source_selectors:
                        if isinstance(source_selectors, str):
                            source_selectors = [source_selectors]
                        elif not isinstance(source_selectors, list):
                            source_selectors = []
                        
                        for selector in source_selectors:
                            source_elem = elem.select_one(selector) if selector else None
                            if source_elem:
                                source_text = source_elem.get_text(strip=True)
                                if source_text:
                                    source = f"{source_name}-{source_text}"
                                    break
                    
                    if title:
                        # 清理文本中的乱码字符
                        title = clean_garbled_text(title)
                        content = clean_garbled_text(content) if content else ''
                        
                        # 如果清理后标题为空，跳过
                        if not title.strip():
                            continue
                        
                        # 检查是否包含过多乱码（快速检查，避免重复处理）
                        if is_garbled_text(title, threshold=0.2):
                            logger.debug(f"跳过乱码标题: {title[:50]}...")
                            continue
                        
                        if content and is_garbled_text(content, threshold=0.3):
                            logger.debug(f"跳过乱码内容: {content[:50]}...")
                            # 内容有乱码但标题正常，保留但清空内容
                            content = ''
                        
                        news_items.append({
                            'title': title,
                            'url': url,
                            'content': content,
                            'publish_time': publish_time,
                            'source': source,
                        })
                except Exception as e:
                    logger.debug(f"提取新闻项失败: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"使用选择器提取新闻失败: {e}")
        
        return news_items
    
    def _extract_news_from_api_response(
        self, 
        extracted: Dict[str, Any], 
        source_name: str,
        source_config: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """
        从API响应中提取新闻列表
        
        Args:
            extracted: 智能解析结果
            source_name: 数据源名称
            source_config: 数据源配置（可选，用于获取base_url）
        
        Returns:
            新闻列表
        """
        news_items = []
        
        # 获取base_url用于处理相对URL
        base_url = ''
        if source_config:
            base_url = source_config.get('base_url', '')
            if not base_url and 'selectors' in source_config:
                base_url = source_config['selectors'].get('base_url', '')
        
        # 尝试从结构化数据中提取
        if 'structured_data' in extracted:
            structured = extracted['structured_data']
            if isinstance(structured, list):
                for item in structured:
                    if isinstance(item, dict):
                        url = item.get('url', item.get('link', ''))
                        # 处理相对URL
                        if url and base_url:
                            url = self._normalize_url(url, base_url)
                        
                        title = item.get('title', '')
                        content = item.get('content', item.get('description', ''))
                        
                        # 清理乱码
                        title = clean_garbled_text(title) if title else ''
                        content = clean_garbled_text(content) if content else ''
                        
                        # 如果清理后标题为空或包含过多乱码，跳过
                        if not title.strip() or (title and is_garbled_text(title, threshold=0.2)):
                            continue
                        
                        # 如果内容包含过多乱码，清空内容
                        if content and is_garbled_text(content, threshold=0.3):
                            content = ''
                        
                        news_items.append({
                            'title': title,
                            'url': url,
                            'content': content,
                            'publish_time': item.get('publish_time', item.get('time', '')),
                            'source': source_name,
                        })
        
        return news_items
    
    def _analyze_sentiment(self, text: str) -> Optional[Dict[str, Any]]:
        """
        分析文本情绪（使用AI）
        
        Args:
            text: 文本内容
        
        Returns:
            情绪分析结果
        """
        if not self.use_ai or not self.extractor.ai_parser:
            return None
        
        try:
            # 限制文本长度
            text_sample = text[:1000] if len(text) > 1000 else text
            
            prompt = f"""请分析以下文本的情绪倾向，返回JSON格式：
{{
    "sentiment": "positive/negative/neutral",
    "score": 0.0-1.0,
    "confidence": 0.0-1.0,
    "keywords": ["关键词1", "关键词2"]
}}

文本内容：
{text_sample}

只返回JSON，不要其他内容。"""
            
            # 使用AI解析器分析文本
            if not self.extractor.ai_parser or not hasattr(self.extractor.ai_parser, 'client'):
                return None
            
            # 构建消息
            messages = [
                {"role": "system", "content": "你是一个专业的情绪分析助手，能够分析文本的情绪倾向。"},
                {"role": "user", "content": prompt}
            ]
            
            # 调用AI
            try:
                response = self.extractor.ai_parser.client.chat_completion(messages=messages)
                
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
                
                result = content
            except Exception as e:
                logger.debug(f"调用AI失败: {e}")
                return None
            
            if result:
                import json
                try:
                    # 尝试解析JSON
                    if isinstance(result, str):
                        # 提取JSON部分（如果包含其他文本）
                        import re
                        json_match = re.search(r'\{[^}]+\}', result, re.DOTALL)
                        if json_match:
                            return json.loads(json_match.group())
                        return json.loads(result)
                    elif isinstance(result, dict):
                        return result
                except json.JSONDecodeError:
                    logger.debug(f"无法解析AI返回的JSON: {result}")
                    # 尝试简单解析
                    sentiment_map = {
                        'positive': 'positive',
                        'negative': 'negative',
                        'neutral': 'neutral',
                        '积极': 'positive',
                        '消极': 'negative',
                        '中性': 'neutral'
                    }
                    for key, value in sentiment_map.items():
                        if key.lower() in str(result).lower():
                            return {
                                'sentiment': value,
                                'score': 0.5,
                                'confidence': 0.7
                            }
        except Exception as e:
            logger.debug(f"情绪分析失败: {e}")
        
        return None
    
    def _deduplicate_news(self, news_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        去重新闻列表
        
        Args:
            news_list: 新闻列表
        
        Returns:
            去重后的新闻列表
        """
        seen_urls = set()
        seen_titles = set()
        deduplicated = []
        
        for news in news_list:
            url = news.get('url', '')
            title = news.get('title', '')
            
            # 使用URL和标题去重
            if url and url not in seen_urls:
                seen_urls.add(url)
                deduplicated.append(news)
            elif title and title not in seen_titles:
                seen_titles.add(title)
                deduplicated.append(news)
        
        return deduplicated
    
    def _crawl_from_social_source(
        self,
        source_config: Dict,
        search_terms: List[str],
        start_date: datetime,
        end_date: datetime,
        max_posts_per_source: int = 20
    ) -> List[Dict[str, Any]]:
        """
        从指定社交媒体源爬取信息
        
        Args:
            source_config: 数据源配置
            search_terms: 搜索关键词列表
            start_date: 开始日期
            end_date: 结束日期
            max_posts_per_source: 每个源最大帖子数
        
        Returns:
            帖子列表
        """
        source_name = source_config.get('name', '')
        source_type = source_config.get('type', 'web')  # web, api
        api_type = source_config.get('api_type', 'http')  # http, custom
        use_stock_code_format = source_config.get('use_stock_code_format', False)
        
        posts = []
        
        # 如果使用股票代码格式，只使用第一个搜索词（通常是股票代码）
        terms_to_use = search_terms
        if use_stock_code_format and search_terms:
            # 只使用第一个搜索词（股票代码），忽略股票名称
            terms_to_use = [search_terms[0]]
        
        # 遍历所有搜索词
        for term in terms_to_use:
            try:
                if source_type == 'web':
                    items = self._crawl_web_social(source_config, term, start_date, end_date, max_posts_per_source)
                elif source_type == 'api':
                    items = self._crawl_api_social(source_config, term, start_date, end_date, max_posts_per_source)
                else:
                    logger.warning(f"不支持的社交媒体数据源类型: {source_type}")
                    continue
                
                posts.extend(items)
                
                # 如果已经获取足够的帖子，停止搜索
                if len(posts) >= max_posts_per_source:
                    break
                    
            except Exception as e:
                logger.error(f"从 {source_name} 搜索 '{term}' 失败: {e}")
                continue
        
        return posts[:max_posts_per_source]
    
    def _crawl_web_social(
        self,
        source_config: Dict,
        search_term: str,
        start_date: datetime,
        end_date: datetime,
        max_posts: int
    ) -> List[Dict[str, Any]]:
        """
        从网页爬取社交媒体信息
        
        Args:
            source_config: 数据源配置
            search_term: 搜索关键词
            start_date: 开始日期
            end_date: 结束日期
            max_posts: 最大帖子数
        
        Returns:
            帖子列表
        """
        source_name = source_config.get('name', '')
        base_url = source_config.get('base_url', '')
        search_url_template = source_config.get('search_url_template', '')
        selectors = source_config.get('selectors', {})
        use_stock_code_format = source_config.get('use_stock_code_format', False)
        
        posts = []
        
        try:
            # 构建搜索URL
            if search_url_template:
                # 检查是否需要格式化股票代码
                if use_stock_code_format and '{stock_code_formatted}' in search_url_template:
                    # 格式化股票代码（用于雪球等需要SZ/SH前缀的网站）
                    formatted_code = self._format_stock_code_for_xueqiu(search_term)
                    search_url = search_url_template.format(
                        stock_code_formatted=formatted_code,
                        stock_code=search_term,
                        keyword=quote(search_term),
                        start_date=start_date.strftime('%Y%m%d'),
                        end_date=end_date.strftime('%Y%m%d')
                    )
                elif '{stock_code}' in search_url_template:
                    # 直接使用股票代码（用于股吧等）
                    search_url = search_url_template.format(
                        stock_code=search_term,
                        keyword=quote(search_term),
                        start_date=start_date.strftime('%Y%m%d'),
                        end_date=end_date.strftime('%Y%m%d')
                    )
                else:
                    # 使用keyword占位符
                    search_url = search_url_template.format(
                        keyword=quote(search_term),
                        start_date=start_date.strftime('%Y%m%d'),
                        end_date=end_date.strftime('%Y%m%d')
                    )
            else:
                # 默认搜索URL格式
                search_url = f"{base_url}/search?q={quote(search_term)}"
            
            logger.debug(f"爬取社交媒体URL: {search_url}")
            
            # 发送请求（带重试）
            max_retries = 3
            html_content = None
            
            for attempt in range(max_retries):
                try:
                    response = self.http_client.request(
                        method='GET',
                        url=search_url,
                        headers=self.headers,
                        timeout=10
                    )
                    if response is None:
                        logger.warning(f"[{attempt+1}/{max_retries}] 请求返回None: {search_url}")
                        if attempt < max_retries - 1:
                            time.sleep(2 ** attempt)
                            continue
                        return posts
                    
                    # 检查响应状态
                    if hasattr(response, 'status_code'):
                        if response.status_code == 404:
                            logger.warning(f"[{source_name}] 页面不存在 (404): {search_url}")
                            return posts
                        elif response.status_code != 200:
                            logger.warning(f"[{attempt+1}/{max_retries}] 请求失败: {search_url}, status={response.status_code}")
                            if attempt < max_retries - 1:
                                time.sleep(2 ** attempt)
                                continue
                            return posts
                    
                    # 获取HTML内容
                    html_content = response.text if hasattr(response, 'text') else str(response)
                    if not html_content or len(html_content) < 100:
                        logger.warning(f"[{attempt+1}/{max_retries}] 响应内容过短: {search_url}")
                        if attempt < max_retries - 1:
                            time.sleep(2 ** attempt)
                            continue
                        return posts
                    
                    break
                    
                except Exception as e:
                    logger.warning(f"[{attempt+1}/{max_retries}] 请求异常: {search_url}, error={e}")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)
                        continue
                    logger.error(f"请求最终失败: {search_url}, error={e}", exc_info=True)
                    return posts
            
            if not html_content:
                logger.warning(f"无法获取HTML内容: {search_url}")
                return posts
            
            # 对于雪球，可能需要特殊处理
            if source_name == '雪球讨论' or 'xueqiu.com' in base_url:
                # 检查页面是否包含有效内容
                if 'status' not in html_content.lower() and '/S/' not in html_content:
                    logger.warning(f"[{source_name}] 页面可能不包含帖子内容，尝试规则解析")
                    posts = self._extract_social_with_selectors(html_content, selectors, source_name, source_config)
                else:
                    # 使用智能解析提取内容
                    extracted = self.extractor.extract_from_html(html_content, url=search_url)
                    
                    # 如果智能解析成功，使用解析结果
                    if extracted and not extracted.get('error'):
                        posts = self._extract_social_from_parsed_content(extracted, source_name, selectors)
                        logger.debug(f"[{source_name}] 智能解析找到 {len(posts)} 条帖子")
                    else:
                        # 降级到规则解析
                        logger.debug(f"[{source_name}] 智能解析失败，使用规则解析")
                        if extracted and extracted.get('error'):
                            logger.debug(f"[{source_name}] 智能解析错误: {extracted.get('error')}")
                        posts = self._extract_social_with_selectors(html_content, selectors, source_name, source_config)
            else:
                # 使用智能解析提取内容
                extracted = self.extractor.extract_from_html(html_content, url=search_url)
                
                # 如果智能解析成功，使用解析结果
                if extracted and not extracted.get('error'):
                    posts = self._extract_social_from_parsed_content(extracted, source_name, selectors)
                    logger.debug(f"[{source_name}] 智能解析找到 {len(posts)} 条帖子")
                else:
                    # 降级到规则解析
                    logger.debug(f"[{source_name}] 智能解析失败，使用规则解析")
                    if extracted and extracted.get('error'):
                        logger.debug(f"[{source_name}] 智能解析错误: {extracted.get('error')}")
                    posts = self._extract_social_with_selectors(html_content, selectors, source_name, source_config)
                logger.debug(f"[{source_name}] 规则解析找到 {len(posts)} 条帖子")
            
        except Exception as e:
            logger.error(f"爬取网页社交媒体失败: {e}", exc_info=True)
        
        return posts
    
    def _crawl_api_social(
        self,
        source_config: Dict,
        search_term: str,
        start_date: datetime,
        end_date: datetime,
        max_posts: int
    ) -> List[Dict[str, Any]]:
        """
        从API爬取社交媒体信息
        
        Args:
            source_config: 数据源配置
            search_term: 搜索关键词
            start_date: 开始日期
            end_date: 结束日期
            max_posts: 最大帖子数
        
        Returns:
            帖子列表
        """
        source_name = source_config.get('name', '')
        api_url = source_config.get('api_url', '')
        
        posts = []
        
        try:
            api_key = source_config.get('api_key', '')
            params_template = source_config.get('params_template', {})
            
            # 构建API参数
            params = {}
            for key, value_template in params_template.items():
                if isinstance(value_template, str):
                    params[key] = value_template.format(
                        keyword=search_term,
                        start_date=start_date.strftime('%Y-%m-%d'),
                        end_date=end_date.strftime('%Y-%m-%d')
                    )
                else:
                    params[key] = value_template
            
            if api_key:
                params['api_key'] = api_key
            
            # 发送API请求
            try:
                response = self.http_client.request(
                    method='GET',
                    url=api_url,
                    params=params,
                    headers=self.headers,
                    timeout=10
                )
                if response is None:
                    logger.warning(f"API请求返回None: {api_url}")
                    return posts
                
                # 检查响应状态
                if hasattr(response, 'status_code') and response.status_code != 200:
                    logger.warning(f"API请求失败: {api_url}, status={response.status_code}")
                    return posts
                
                # 解析API响应
                try:
                    if hasattr(response, 'json'):
                        api_data = response.json()
                    else:
                        api_data = response.text if hasattr(response, 'text') else str(response)
                except Exception as e:
                    logger.debug(f"解析API响应失败，使用文本: {e}")
                    api_data = response.text if hasattr(response, 'text') else str(response)
            except Exception as e:
                logger.error(f"API请求异常: {api_url}, error={e}", exc_info=True)
                return posts
            
            # 使用智能解析提取内容
            extracted = self.extractor.extract_from_api(api_data)
            
            # 从解析结果中提取帖子列表
            if extracted and not extracted.get('error'):
                posts = self._extract_social_from_api_response(extracted, source_name, source_config)
            
        except Exception as e:
            logger.error(f"爬取API社交媒体失败: {e}", exc_info=True)
        
        return posts
    
    def _extract_social_from_parsed_content(
        self, 
        extracted: Dict[str, Any], 
        source_name: str,
        selectors: Dict
    ) -> List[Dict[str, Any]]:
        """
        从智能解析结果中提取社交媒体帖子列表
        
        Args:
            extracted: 智能解析结果
            source_name: 数据源名称
            selectors: 选择器配置（备用）
        
        Returns:
            帖子列表
        """
        posts = []
        
        # 获取base_url用于处理相对URL
        base_url = selectors.get('base_url', '') if isinstance(selectors, dict) else ''
        
        # 尝试从结构化数据中提取
        if 'structured_data' in extracted:
            structured = extracted['structured_data']
            if isinstance(structured, list):
                for item in structured:
                    if isinstance(item, dict):
                        url = item.get('url', item.get('link', ''))
                        # 处理相对URL
                        if url and base_url:
                            url = self._normalize_url(url, base_url)
                        
                        title = item.get('title', item.get('content', ''))
                        content = item.get('content', item.get('description', ''))
                        
                        # 清理乱码
                        title = clean_garbled_text(title) if title else ''
                        content = clean_garbled_text(content) if content else ''
                        
                        # 如果清理后标题为空或包含过多乱码，跳过
                        if not title.strip() or (title and is_garbled_text(title, threshold=0.2)):
                            continue
                        
                        post = {
                            'title': title,
                            'content': content,
                            'url': url,
                            'publish_time': item.get('publish_time', item.get('time', '')),
                            'source': source_name,
                            'author': item.get('author', item.get('user', '')),
                            'likes': item.get('likes', item.get('like_count', 0)),
                            'comments': item.get('comments', item.get('comment_count', 0)),
                        }
                        posts.append(post)
        
        # 尝试从链接中提取
        if not posts and 'links' in extracted:
            for link in extracted.get('links', []):
                if isinstance(link, dict):
                    url = link.get('url', link.get('href', ''))
                    # 处理相对URL
                    if url and base_url:
                        url = self._normalize_url(url, base_url)
                    
                    title = link.get('text', '')
                    
                    # 清理乱码
                    title = clean_garbled_text(title) if title else ''
                    
                    # 如果清理后标题为空或包含过多乱码，跳过
                    if not title.strip() or (title and is_garbled_text(title, threshold=0.2)):
                        continue
                    
                    posts.append({
                        'title': title,
                        'content': '',
                        'url': url,
                        'source': source_name,
                    })
        
        return posts
    
    def _extract_social_with_selectors(
        self, 
        html_content: str, 
        selectors: Dict, 
        source_name: str,
        source_config: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """
        使用选择器从HTML提取社交媒体帖子（规则解析）
        
        Args:
            html_content: HTML内容
            selectors: 选择器配置
            source_name: 数据源名称
        
        Returns:
            帖子列表
        """
        from bs4 import BeautifulSoup
        
        posts = []
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 获取帖子列表容器（支持多个选择器）
            list_selector = selectors.get('list', '')
            post_elements = []
            
            if list_selector:
                # 支持多个选择器（列表或单个字符串）
                if isinstance(list_selector, str):
                    list_selectors = [list_selector]
                elif isinstance(list_selector, list):
                    list_selectors = list_selector
                else:
                    list_selectors = []
                
                # 按优先级尝试每个选择器
                for selector in list_selectors:
                    if selector:
                        try:
                            elements = soup.select(selector)
                            if elements:
                                post_elements = elements
                                logger.debug(f"[{source_name}] 使用列表选择器 '{selector}' 找到 {len(elements)} 个元素")
                                break
                        except Exception as e:
                            logger.debug(f"[{source_name}] 选择器 '{selector}' 执行失败: {e}")
                            continue
                
                # 如果所有选择器都失败，尝试默认查找
                if not post_elements:
                    logger.debug(f"[{source_name}] 所有列表选择器都失败，尝试默认查找")
                    post_elements = soup.find_all(['div', 'li', 'article'], 
                        class_=lambda x: x and ('post' in str(x).lower() or 'item' in str(x).lower() or 'tweet' in str(x).lower()))
            else:
                # 默认查找
                post_elements = soup.find_all(['div', 'li', 'article'], 
                    class_=lambda x: x and ('post' in str(x).lower() or 'item' in str(x).lower()))
            
            if len(post_elements) == 0:
                logger.warning(f"[{source_name}] 未找到匹配的帖子元素，选择器可能已过时")
                return posts
            
            for elem in post_elements:
                try:
                    # 提取标题/内容（支持多个选择器）
                    title = ''
                    content = ''
                    title_selectors = selectors.get('title', '')
                    content_selectors = selectors.get('content', '')
                    
                    if isinstance(title_selectors, str):
                        title_selectors = [title_selectors] if title_selectors else []
                    elif not isinstance(title_selectors, list):
                        title_selectors = []
                    
                    for selector in title_selectors:
                        title_elem = elem.select_one(selector) if selector else None
                        if title_elem:
                            title = title_elem.get_text(strip=True)
                            if title:
                                break
                    
                    if isinstance(content_selectors, str):
                        content_selectors = [content_selectors] if content_selectors else []
                    elif not isinstance(content_selectors, list):
                        content_selectors = []
                    
                    for selector in content_selectors:
                        content_elem = elem.select_one(selector) if selector else None
                        if content_elem:
                            content = content_elem.get_text(strip=True)
                            if content:
                                break
                    
                    # 如果没有找到标题，尝试使用内容作为标题
                    if not title and content:
                        title = content[:100]  # 限制长度
                    
                    # 如果标题是无效的（如"首页"、"登录"等），尝试从URL或其他地方获取
                    invalid_titles = ['首页', '登录', '注册', '关于', '帮助', 'home', 'login', 'register', 'about', 'help']
                    if title and title.strip().lower() in [t.lower() for t in invalid_titles]:
                        # 尝试从URL中提取信息
                        if url and ('/status/' in url or '/S/' in url):
                            # 从URL中提取帖子ID作为标题的一部分
                            import re
                            status_match = re.search(r'/status/(\d+)', url)
                            if status_match:
                                title = f"帖子 #{status_match.group(1)}"
                            else:
                                # 如果URL有效但标题无效，使用内容或跳过
                                if content and len(content) > 10:
                                    title = content[:100]
                                else:
                                    title = "讨论帖子"
                        else:
                            # 如果URL也无效，跳过这条记录
                            logger.debug(f"[{source_name}] 跳过无效帖子: 标题='{title}', URL='{url}'")
                            continue
                    
                    if not title:
                        continue
                    
                    # 提取链接（支持配置的URL选择器）
                    url = ''
                    url_selectors = selectors.get('url', '')
                    if isinstance(url_selectors, str):
                        url_selectors = [url_selectors] if url_selectors else []
                    elif not isinstance(url_selectors, list):
                        url_selectors = []
                    
                    # 先尝试使用配置的URL选择器
                    for selector in url_selectors:
                        url_elem = elem.select_one(selector) if selector else None
                        if url_elem:
                            # 如果是 a 标签，直接获取 href
                            if url_elem.name == 'a' and url_elem.get('href'):
                                url = url_elem['href']
                            # 如果不是 a 标签，尝试查找内部的 a 标签
                            elif url_elem.find('a') and url_elem.find('a').get('href'):
                                url = url_elem.find('a')['href']
                            if url:
                                break
                    
                    # 如果没有找到，使用默认方式（查找所有 a 标签，优先选择有效的帖子链接）
                    if not url:
                        # 查找所有 a 标签
                        all_links = elem.find_all('a', href=True)
                        # 优先选择包含帖子标识的链接（如 /status/, /S/, /u/ 等）
                        for link in all_links:
                            href = link.get('href', '')
                            if href:
                                # 雪球帖子链接通常包含 /status/ 或 /S/，排除用户主页链接
                                if '/status/' in href or ('/S/' in href and '/u/' not in href):
                                    url = href
                                    break
                        # 如果没找到特殊链接，尝试查找包含数字ID的链接（可能是帖子ID）
                        if not url:
                            for link in all_links:
                                href = link.get('href', '')
                                if href:
                                    # 查找包含数字ID的链接（如 /123456789）
                                    import re
                                    if re.search(r'/\d+', href) and not any(x in href for x in ['/login', '/register', '/about', '/help']):
                                        url = href
                                        break
                        # 如果还是没找到，使用第一个非首页链接
                        if not url and all_links:
                            for link in all_links:
                                href = link.get('href', '')
                                if href and href not in ['/', '/#', base_url, base_url + '/']:
                                    url = href
                                    break
                    
                    # 处理相对URL
                    if url:
                        base_url = selectors.get('base_url', '')
                        url = self._normalize_url(url, base_url)
                        
                        # 过滤无效链接（首页、logo、导航等）
                        invalid_patterns = [
                            '/$',  # 首页
                            '/#',  # 锚点链接
                            '/login',  # 登录页
                            '/register',  # 注册页
                            '/about',  # 关于页
                            '/help',  # 帮助页
                            '/logo',  # logo链接
                            '/favicon',  # favicon
                            'javascript:',  # JavaScript链接
                        ]
                        
                        # 检查是否是无效链接
                        is_invalid = False
                        for pattern in invalid_patterns:
                            if pattern in url.lower():
                                is_invalid = True
                                break
                        
                        # 对于雪球，如果URL是首页或根路径，标记为无效
                        if source_name == '雪球讨论' or 'xueqiu.com' in base_url:
                            if url.rstrip('/') == base_url.rstrip('/') or url.rstrip('/') == base_url.rstrip('/') + '/':
                                is_invalid = True
                        
                        # 如果是无效链接，清空URL
                        if is_invalid:
                            url = ''
                    
                    # 提取时间
                    publish_time = ''
                    time_selectors = selectors.get('time', '')
                    if isinstance(time_selectors, str):
                        time_selectors = [time_selectors] if time_selectors else []
                    elif not isinstance(time_selectors, list):
                        time_selectors = []
                    
                    for selector in time_selectors:
                        time_elem = elem.select_one(selector) if selector else None
                        if time_elem:
                            publish_time = time_elem.get_text(strip=True)
                            if publish_time:
                                break
                    
                    # 提取作者
                    author = ''
                    author_selectors = selectors.get('author', '')
                    if isinstance(author_selectors, str):
                        author_selectors = [author_selectors] if author_selectors else []
                    elif not isinstance(author_selectors, list):
                        author_selectors = []
                    
                    for selector in author_selectors:
                        author_elem = elem.select_one(selector) if selector else None
                        if author_elem:
                            author = author_elem.get_text(strip=True)
                            if author:
                                break
                    
                    # 提取点赞数
                    likes = 0
                    likes_selectors = selectors.get('likes', '')
                    if isinstance(likes_selectors, str):
                        likes_selectors = [likes_selectors] if likes_selectors else []
                    elif not isinstance(likes_selectors, list):
                        likes_selectors = []
                    
                    for selector in likes_selectors:
                        likes_elem = elem.select_one(selector) if selector else None
                        if likes_elem:
                            likes_text = likes_elem.get_text(strip=True)
                            # 尝试提取数字
                            import re
                            likes_match = re.search(r'\d+', likes_text)
                            if likes_match:
                                try:
                                    likes = int(likes_match.group())
                                except ValueError:
                                    pass
                            if likes:
                                break
                    
                    # 提取评论数
                    comments = 0
                    comments_selectors = selectors.get('comments', '')
                    if isinstance(comments_selectors, str):
                        comments_selectors = [comments_selectors] if comments_selectors else []
                    elif not isinstance(comments_selectors, list):
                        comments_selectors = []
                    
                    for selector in comments_selectors:
                        comments_elem = elem.select_one(selector) if selector else None
                        if comments_elem:
                            comments_text = comments_elem.get_text(strip=True)
                            # 尝试提取数字
                            import re
                            comments_match = re.search(r'\d+', comments_text)
                            if comments_match:
                                try:
                                    comments = int(comments_match.group())
                                except ValueError:
                                    pass
                            if comments:
                                break
                    
                    # 清理文本中的乱码字符
                    title = clean_garbled_text(title)
                    content = clean_garbled_text(content) if content else ''
                    
                    # 如果清理后标题为空，跳过
                    if not title.strip():
                        continue
                    
                    # 检查是否包含过多乱码
                    if is_garbled_text(title, threshold=0.2):
                        logger.debug(f"[{source_name}] 跳过乱码标题: {title[:50]}...")
                        continue
                    
                    if content and is_garbled_text(content, threshold=0.3):
                        logger.debug(f"[{source_name}] 跳过乱码内容: {content[:50]}...")
                        content = ''
                    
                    # 应用数据源特定的过滤规则
                    filters = source_config.get('filters', {}) if source_config else {}
                    if filters:
                        # 最小标题长度
                        min_title_length = filters.get('min_title_length', 0)
                        if len(title.strip()) < min_title_length:
                            logger.debug(f"[{source_name}] 标题过短，跳过: {title[:50]}...")
                            continue
                        
                        # 最小内容长度（如果有内容要求）
                        min_content_length = filters.get('min_content_length', 0)
                        if content and len(content.strip()) < min_content_length:
                            logger.debug(f"[{source_name}] 内容过短，跳过")
                            content = ''
                        
                        # 排除关键词
                        exclude_keywords = filters.get('exclude_keywords', [])
                        title_lower = title.lower()
                        if any(keyword.lower() in title_lower for keyword in exclude_keywords):
                            logger.debug(f"[{source_name}] 标题包含排除关键词，跳过: {title[:50]}...")
                            continue
                        
                        # URL验证（对于雪球等需要有效URL的源）
                        require_valid_url = filters.get('require_valid_url', False)
                        url_must_contain = filters.get('url_must_contain', [])
                        
                        if require_valid_url:
                            if not url:
                                logger.debug(f"[{source_name}] 缺少必需URL，跳过: {title[:50]}...")
                                continue
                            
                            # 检查URL是否包含必需的关键词
                            if url_must_contain:
                                url_lower = url.lower()
                                if not any(keyword.lower() in url_lower for keyword in url_must_contain):
                                    logger.debug(f"[{source_name}] URL不符合要求，跳过: {url}")
                                    continue
                    
                    # 对于雪球，额外验证：确保URL是有效的帖子链接
                    if source_name == '雪球讨论' or 'xueqiu.com' in selectors.get('base_url', ''):
                        # 如果URL无效或为空，且标题是无效的，跳过
                        if not url or url.rstrip('/') == selectors.get('base_url', '').rstrip('/'):
                            invalid_titles = ['首页', '登录', '注册', '关于', '帮助', 'home', 'login']
                            if title.strip().lower() in [t.lower() for t in invalid_titles]:
                                logger.debug(f"[{source_name}] 跳过无效帖子: 标题='{title}', URL='{url}'")
                                continue
                    
                    posts.append({
                        'title': title,
                        'content': content,
                        'url': url,
                        'publish_time': publish_time,
                        'source': source_name,
                        'author': author,
                        'likes': likes,
                        'comments': comments,
                    })
                except Exception as e:
                    logger.debug(f"提取帖子失败: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"使用选择器提取社交媒体帖子失败: {e}")
        
        return posts
    
    def _extract_social_from_api_response(
        self, 
        extracted: Dict[str, Any], 
        source_name: str,
        source_config: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """
        从API响应中提取社交媒体帖子列表
        
        Args:
            extracted: 智能解析结果
            source_name: 数据源名称
            source_config: 数据源配置（可选）
        
        Returns:
            帖子列表
        """
        posts = []
        
        # 获取base_url用于处理相对URL
        base_url = ''
        if source_config:
            base_url = source_config.get('base_url', '')
            if not base_url and 'selectors' in source_config:
                base_url = source_config['selectors'].get('base_url', '')
        
        # 尝试从结构化数据中提取
        if 'structured_data' in extracted:
            structured = extracted['structured_data']
            if isinstance(structured, list):
                for item in structured:
                    if isinstance(item, dict):
                        url = item.get('url', item.get('link', ''))
                        # 处理相对URL
                        if url and base_url:
                            url = self._normalize_url(url, base_url)
                        
                        title = item.get('title', item.get('content', ''))
                        content = item.get('content', item.get('description', ''))
                        
                        # 清理乱码
                        title = clean_garbled_text(title) if title else ''
                        content = clean_garbled_text(content) if content else ''
                        
                        # 如果清理后标题为空或包含过多乱码，跳过
                        if not title.strip() or (title and is_garbled_text(title, threshold=0.2)):
                            continue
                        
                        # 如果内容包含过多乱码，清空内容
                        if content and is_garbled_text(content, threshold=0.3):
                            content = ''
                        
                        posts.append({
                            'title': title,
                            'content': content,
                            'url': url,
                            'publish_time': item.get('publish_time', item.get('time', '')),
                            'source': source_name,
                            'author': item.get('author', item.get('user', '')),
                            'likes': item.get('likes', item.get('like_count', 0)),
                            'comments': item.get('comments', item.get('comment_count', 0)),
                        })
        
        return posts
    
    def _deduplicate_social_posts(self, posts_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        去重社交媒体帖子列表
        
        Args:
            posts_list: 帖子列表
        
        Returns:
            去重后的帖子列表
        """
        seen_urls = set()
        seen_titles = set()
        deduplicated = []
        
        for post in posts_list:
            url = post.get('url', '')
            title = post.get('title', '')
            
            # 使用URL和标题去重
            if url and url not in seen_urls:
                seen_urls.add(url)
                deduplicated.append(post)
            elif title and title not in seen_titles:
                seen_titles.add(title)
                deduplicated.append(post)
        
        return deduplicated
    
    def _filter_garbled_posts(self, posts: List[Dict[str, Any]], 
                             title_garbled_threshold: float = 0.2,
                             content_garbled_threshold: float = 0.3) -> List[Dict[str, Any]]:
        """
        过滤包含乱码的社交媒体帖子
        
        Args:
            posts: 帖子列表
            title_garbled_threshold: 标题乱码阈值（默认0.2，即20%）
            content_garbled_threshold: 内容乱码阈值（默认0.3，即30%）
        
        Returns:
            过滤后的帖子列表
        """
        filtered_posts = []
        removed_count = 0
        
        for post in posts:
            title = post.get('title', '')
            content = post.get('content', '')
            
            # 检查标题是否包含乱码
            if title and is_garbled_text(title, threshold=title_garbled_threshold):
                logger.debug(f"过滤乱码标题: {title[:50]}...")
                removed_count += 1
                continue
            
            # 检查内容是否包含乱码
            if content and is_garbled_text(content, threshold=content_garbled_threshold):
                logger.debug(f"过滤乱码内容: {content[:50]}...")
                # 内容有乱码但标题正常，保留但清空内容
                post['content'] = ''
            
            # 清理文本中的乱码字符
            if title:
                post['title'] = clean_garbled_text(title)
            if content:
                post['content'] = clean_garbled_text(content)
            
            # 如果清理后标题为空，跳过
            if not post.get('title', '').strip():
                removed_count += 1
                continue
            
            filtered_posts.append(post)
        
        if removed_count > 0:
            logger.info(f"过滤了 {removed_count} 条包含乱码的帖子")
        
        return filtered_posts
    
    def crawl_social_media(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        days: int = 7,
        max_posts: int = 50,
        sources: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        爬取社交媒体信息
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            days: 爬取最近N天的信息
            max_posts: 最大帖子数量
            sources: 指定数据源列表
        
        Returns:
            社交媒体信息列表，每个帖子包含：
            - title: 标题/内容
            - content: 详细内容
            - url: 链接
            - source: 来源
            - publish_time: 发布时间
            - author: 作者（如果有）
            - likes: 点赞数（如果有）
            - comments: 评论数（如果有）
            - sentiment: 情绪分析（如果启用AI）
        """
        logger.info(f"开始爬取社交媒体信息: code={stock_code}, name={stock_name}, days={days}, max_posts={max_posts}")
        
        all_posts = []
        search_terms = [stock_code]
        if stock_name:
            search_terms.append(stock_name)
        
        # 确定使用的数据源
        active_sources = sources or [s['name'] for s in self.social_sources if s.get('enabled', True)]
        
        # 计算日期范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # 遍历每个数据源
        successful_sources = 0
        failed_sources = []
        
        for source_config in self.social_sources:
            source_name = source_config.get('name', '')
            if source_name not in active_sources:
                continue
            
            if not source_config.get('enabled', True):
                logger.debug(f"数据源 {source_name} 已禁用，跳过")
                continue
            
            try:
                logger.info(f"从 {source_name} 爬取社交媒体信息...")
                posts = self._crawl_from_social_source(
                    source_config, 
                    search_terms, 
                    start_date, 
                    end_date,
                    max_posts_per_source=max_posts // max(len(active_sources), 1) + 1
                )
                
                if posts:
                    all_posts.extend(posts)
                    successful_sources += 1
                    logger.info(f"✅ 从 {source_name} 获取到 {len(posts)} 条帖子")
                else:
                    logger.warning(f"⚠️ 从 {source_name} 未获取到帖子")
                    failed_sources.append(source_name)
                
                # 随机延迟，避免被封
                time.sleep(random.uniform(1, 3))
            except Exception as e:
                logger.error(f"❌ 从 {source_name} 爬取社交媒体信息失败: {e}", exc_info=True)
                failed_sources.append(source_name)
                continue
        
        # 输出统计信息
        if successful_sources > 0:
            logger.info(f"✅ 成功从 {successful_sources} 个数据源获取社交媒体信息")
        if failed_sources:
            logger.warning(f"⚠️ {len(failed_sources)} 个数据源失败: {', '.join(failed_sources)}")
        
        # 去重和排序
        all_posts = self._deduplicate_social_posts(all_posts)
        all_posts = sorted(all_posts, key=lambda x: x.get('publish_time', ''), reverse=True)
        
        # 过滤乱码帖子
        all_posts = self._filter_garbled_posts(all_posts)
        
        # 限制数量
        all_posts = all_posts[:max_posts]
        
        logger.info(f"爬取完成，共获取 {len(all_posts)} 条帖子（已过滤乱码）")
        return all_posts
    
    def crawl_all(
        self,
        stock_code: str,
        stock_name: Optional[str] = None,
        days: int = 7,
        max_news: int = 50,
        max_social: int = 50
    ) -> Dict[str, Any]:
        """
        爬取所有信息（新闻+社交媒体）
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            days: 爬取最近N天的信息
            max_news: 最大新闻数量
            max_social: 最大社交媒体信息数量
        
        Returns:
            包含新闻和社交媒体信息的字典
        """
        logger.info(f"开始爬取所有信息: code={stock_code}, name={stock_name}")
        
        result = {
            'stock_code': stock_code,
            'stock_name': stock_name,
            'crawl_time': datetime.now().isoformat(),
            'news': [],
            'social_media': [],
            'summary': {}
        }
        
        # 爬取新闻
        try:
            result['news'] = self.crawl_stock_news(
                stock_code, stock_name, days, max_news
            )
        except Exception as e:
            logger.error(f"爬取新闻失败: {e}", exc_info=True)
            result['news'] = []
        
        # 爬取社交媒体
        try:
            result['social_media'] = self.crawl_social_media(
                stock_code, stock_name, days, max_social
            )
        except Exception as e:
            logger.error(f"爬取社交媒体失败: {e}", exc_info=True)
            result['social_media'] = []
        
        # 生成摘要
        result['summary'] = self._generate_summary(result)
        
        logger.info(f"爬取完成: 新闻 {len(result['news'])} 条, 社交媒体 {len(result['social_media'])} 条")
        return result
    
    def _generate_summary(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成信息摘要
        
        Args:
            data: 爬取的数据
        
        Returns:
            摘要信息
        """
        summary = {
            'total_news': len(data.get('news', [])),
            'total_social': len(data.get('social_media', [])),
            'news_sources': {},
            'sentiment_distribution': {
                'positive': 0,
                'negative': 0,
                'neutral': 0
            }
        }
        
        # 统计新闻来源
        for news in data.get('news', []):
            source = news.get('source', 'unknown')
            summary['news_sources'][source] = summary['news_sources'].get(source, 0) + 1
            
            # 统计情绪分布
            sentiment = news.get('sentiment', {})
            if isinstance(sentiment, dict):
                sentiment_type = sentiment.get('sentiment', 'neutral')
                summary['sentiment_distribution'][sentiment_type] = \
                    summary['sentiment_distribution'].get(sentiment_type, 0) + 1
        
        return summary


def crawl_stock_news_social(
    stock_code: str,
    stock_name: Optional[str] = None,
    days: int = 7,
    max_news: int = 50,
    use_ai: bool = True,
    ai_provider: str = "deepseek",
    news_config_file: str = None,
    social_config_file: str = None,
    config_file: str = None
) -> Dict[str, Any]:
    """
    便捷函数：爬取股票新闻和社交媒体信息
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        days: 爬取最近N天的信息
        max_news: 最大新闻数量
        use_ai: 是否使用AI智能解析
        ai_provider: AI提供商
        news_config_file: 新闻配置文件路径（如果为None，则尝试加载 stock_news.json）
        social_config_file: 社媒配置文件路径（如果为None，则尝试加载 stock_social.json）
        config_file: 统一配置文件路径（向后兼容，如果指定则同时用于新闻和社媒）
    
    Returns:
        包含新闻和社交媒体信息的字典
    """
    crawler = StockNewsSocialCrawler(
        use_ai=use_ai, 
        ai_provider=ai_provider,
        news_config_file=news_config_file,
        social_config_file=social_config_file,
        config_file=config_file
    )
    return crawler.crawl_all(stock_code, stock_name, days, max_news, max_social=50)


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO)
    
    # 方式1: 使用分离的配置文件（推荐）
    # crawler = StockNewsSocialCrawler(
    #     use_ai=True, 
    #     ai_provider="deepseek",
    #     news_config_file="stock_news.json",
    #     social_config_file="stock_social.json"
    # )
    
    # 方式2: 使用统一配置文件（向后兼容）
    crawler = StockNewsSocialCrawler(
        use_ai=True, 
        ai_provider="deepseek",
        config_file="stock_news_social.json"
    )
    
    # 爬取股票新闻
    news = crawler.crawl_stock_news("000001", "平安银行", days=7, max_news=20)
    print(f"获取到 {len(news)} 条新闻")
    for item in news[:5]:
        print(f"- {item.get('title', '')} ({item.get('source', '')})")
    
    # 爬取所有信息
    result = crawler.crawl_all("000001", "平安银行", days=7, max_news=20)
    print(f"\n摘要: {result['summary']}")

