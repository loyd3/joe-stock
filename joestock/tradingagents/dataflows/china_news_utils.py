#!/usr/bin/env python3
"""
国内新闻源工具
提供财联社、新浪财经、同花顺、雪球等国内新闻源的统一接口
"""

import logging
import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import re
import time
from bs4 import BeautifulSoup
import json

from joestock.tradingagents.utils.logging_manager import get_logger

logger = get_logger('agents')


class ChinaNewsProvider:
    """国内新闻提供器"""
    
    def __init__(self):
        """初始化国内新闻提供器"""
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        self.timeout = 10
    
    def _ensure_encoding(self, response):
        """
        确保响应编码正确
        
        Args:
            response: requests.Response 对象
            
        Returns:
            str: 正确编码的文本内容
        """
        # 如果响应编码未设置或设置不正确，尝试自动检测
        if response.encoding is None or response.encoding == 'ISO-8859-1':
            # 尝试从响应头获取编码
            content_type = response.headers.get('Content-Type', '')
            if 'charset=' in content_type:
                charset = content_type.split('charset=')[1].split(';')[0].strip()
                try:
                    response.encoding = charset
                except:
                    pass
        
        # 如果仍然没有编码，尝试常见的中文编码
        if response.encoding is None or response.encoding == 'ISO-8859-1':
            # 尝试 UTF-8
            try:
                response.content.decode('utf-8')
                response.encoding = 'utf-8'
            except UnicodeDecodeError:
                # 尝试 GBK/GB2312
                try:
                    response.content.decode('gbk')
                    response.encoding = 'gbk'
                except UnicodeDecodeError:
                    # 尝试 GB2312
                    try:
                        response.content.decode('gb2312')
                        response.encoding = 'gb2312'
                    except UnicodeDecodeError:
                        # 默认使用 UTF-8，使用 errors='replace' 处理无法解码的字符
                        response.encoding = 'utf-8'
        
        # 默认使用 UTF-8
        if not response.encoding:
            response.encoding = 'utf-8'
        
        return response.text
    
    def _safe_get_text(self, element, default=''):
        """
        安全地从 BeautifulSoup 元素获取文本
        
        Args:
            element: BeautifulSoup 元素
            default: 默认值
            
        Returns:
            str: 文本内容
        """
        if element is None:
            return default
        
        try:
            text = element.get_text(strip=True)
            # 确保是 Unicode 字符串
            if isinstance(text, bytes):
                text = text.decode('utf-8', errors='replace')
            return text
        except Exception as e:
            logger.warning(f"获取文本时出错: {e}")
            return default
        
    def get_stock_news_cailianpress(self, stock_code: str, max_news: int = 10) -> List[Dict]:
        """
        从财联社获取股票新闻（使用网页爬取）
        
        Args:
            stock_code: 股票代码（6位数字）
            max_news: 最大新闻数量
            
        Returns:
            List[Dict]: 新闻列表，每个新闻包含 title, content, url, publish_time
        """
        logger.info(f"[财联社新闻] 开始获取股票 {stock_code} 的新闻")
        news_list = []
        
        try:
            # 方法1: 尝试使用财联社搜索页面
            search_url = f"https://www.cls.cn/search?keyword={stock_code}&type=news"
            
            response = requests.get(search_url, headers=self.headers, timeout=self.timeout)
            if response.status_code == 200:
                # 确保编码正确
                html_text = self._ensure_encoding(response)
                soup = BeautifulSoup(html_text, 'html.parser')
                
                # 查找新闻列表
                news_items = soup.find_all(['div', 'li'], class_=lambda x: x and ('news' in x.lower() or 'item' in x.lower()))[:max_news * 2]
                
                for item in news_items:
                    title_elem = item.find('a')
                    title = self._safe_get_text(title_elem)
                    if title:
                        url = title_elem.get('href', '') if title_elem else ''
                        if not url.startswith('http'):
                            url = f"https://www.cls.cn{url}" if url.startswith('/') else f"https://www.cls.cn/{url}"
                        
                        # 查找时间
                        time_elem = item.find(['span', 'time', 'div'], class_=lambda x: x and ('time' in x.lower() if x else False))
                        publish_time = self._safe_get_text(time_elem)
                        
                        # 查找摘要
                        content_elem = item.find(['p', 'div'], class_=lambda x: x and ('summary' in x.lower() or 'brief' in x.lower() if x else False))
                        content = self._safe_get_text(content_elem)
                        
                        if title:
                            news_item = {
                                'title': title,
                                'content': content,
                                'url': url,
                                'publish_time': publish_time,
                                'source': '财联社'
                            }
                            news_list.append(news_item)
                            
                            if len(news_list) >= max_news:
                                break
                
                if news_list:
                    logger.info(f"[财联社新闻] 成功获取 {len(news_list)} 条新闻")
                    return news_list
            
            # 方法2: 如果方法1失败，尝试使用RSS或直接搜索
            logger.warning(f"[财联社新闻] 方法1失败，尝试备用方法")
            
        except Exception as e:
            logger.error(f"[财联社新闻] 获取失败: {e}", exc_info=True)
        
        return news_list
    
    def get_stock_news_sina(self, stock_code: str, max_news: int = 10) -> List[Dict]:
        """
        从新浪财经获取股票新闻（使用搜索功能）
        
        Args:
            stock_code: 股票代码（6位数字）
            max_news: 最大新闻数量
            
        Returns:
            List[Dict]: 新闻列表
        """
        logger.info(f"[新浪财经] 开始获取股票 {stock_code} 的新闻")
        news_list = []
        
        try:
            # 方法1: 使用新浪财经搜索
            search_url = f"https://finance.sina.com.cn/stock/search.shtml?q={stock_code}"
            
            response = requests.get(search_url, headers=self.headers, timeout=self.timeout)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找新闻链接（多种可能的HTML结构）
                news_links = []
                
                # 尝试多种选择器
                selectors = [
                    'a[href*="/stock/"]',
                    'div.result a',
                    'li.news-item a',
                    'div.news-item a',
                    'ul.news-list a'
                ]
                
                for selector in selectors:
                    links = soup.select(selector)
                    if links:
                        news_links = links[:max_news * 2]
                        break
                
                for link in news_links:
                    title = link.get_text(strip=True)
                    url = link.get('href', '')
                    
                    if title and url and len(title) > 5:  # 过滤太短的标题
                        if not url.startswith('http'):
                            url = f"https://finance.sina.com.cn{url}" if url.startswith('/') else f"https://finance.sina.com.cn/{url}"
                        
                        # 尝试从父元素获取时间
                        parent = link.find_parent(['li', 'div'])
                        time_text = ''
                        if parent:
                            time_elem = parent.find(['span', 'time', 'em'], class_=lambda x: x and ('time' in x.lower() if x else False))
                            if not time_elem:
                                time_elem = parent.find(string=re.compile(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}'))
                            if time_elem:
                                time_text = time_elem.get_text(strip=True) if hasattr(time_elem, 'get_text') else str(time_elem).strip()
                        
                        news_item = {
                            'title': title,
                            'content': '',
                            'url': url,
                            'publish_time': time_text,
                            'source': '新浪财经'
                        }
                        news_list.append(news_item)
                        
                        if len(news_list) >= max_news:
                            break
                
                if news_list:
                    logger.info(f"[新浪财经] 成功获取 {len(news_list)} 条新闻")
                    return news_list
            
            # 方法2: 尝试直接访问股票页面
            if stock_code.startswith('60'):
                market_code = f"sh{stock_code}"
            elif stock_code.startswith(('00', '30')):
                market_code = f"sz{stock_code}"
            else:
                market_code = stock_code
            
            stock_url = f"https://finance.sina.com.cn/realstock/company/{market_code}/nc.shtml"
            response = requests.get(stock_url, headers=self.headers, timeout=self.timeout)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                # 查找新闻相关链接
                news_links = soup.find_all('a', href=re.compile(r'/stock/.*\.shtml'))
                for link in news_links[:max_news]:
                    title = link.get_text(strip=True)
                    if title and len(title) > 5:
                        url = link.get('href', '')
                        if not url.startswith('http'):
                            url = f"https://finance.sina.com.cn{url}"
                        
                        news_item = {
                            'title': title,
                            'content': '',
                            'url': url,
                            'publish_time': '',
                            'source': '新浪财经'
                        }
                        news_list.append(news_item)
                        
                        if len(news_list) >= max_news:
                            break
                
                if news_list:
                    logger.info(f"[新浪财经] 成功获取 {len(news_list)} 条新闻（方法2）")
                    return news_list
                    
        except Exception as e:
            logger.error(f"[新浪财经] 获取失败: {e}", exc_info=True)
        
        return news_list
    
    def get_stock_news_10jqka(self, stock_code: str, max_news: int = 10) -> List[Dict]:
        """
        从同花顺获取股票新闻（改进HTML解析）
        
        Args:
            stock_code: 股票代码（6位数字）
            max_news: 最大新闻数量
            
        Returns:
            List[Dict]: 新闻列表
        """
        logger.info(f"[同花顺新闻] 开始获取股票 {stock_code} 的新闻")
        news_list = []
        
        try:
            # 同花顺新闻页面
            api_url = f"http://basic.10jqka.com.cn/{stock_code}/news.html"
            
            response = requests.get(api_url, headers=self.headers, timeout=self.timeout)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 尝试多种选择器查找新闻
                news_items = []
                
                # 选择器1: 标准的新闻列表
                items = soup.find_all(['li', 'div'], class_=lambda x: x and ('news' in x.lower() if x else False))
                if items:
                    news_items = items
                else:
                    # 选择器2: 查找包含链接的列表项
                    items = soup.find_all('li')
                    for item in items:
                        link = item.find('a', href=re.compile(r'/news|/xinwen'))
                        if link:
                            news_items.append(item)
                
                # 选择器3: 直接查找所有包含新闻链接的元素
                if not news_items:
                    all_links = soup.find_all('a', href=re.compile(r'/news|/xinwen|news'))
                    for link in all_links[:max_news * 2]:
                        parent = link.find_parent(['li', 'div', 'tr'])
                        if parent:
                            news_items.append(parent)
                
                for item in news_items[:max_news * 2]:
                    # 查找标题链接
                    link = item.find('a') if not item.name == 'a' else item
                    if link:
                        title = link.get_text(strip=True)
                        url = link.get('href', '')
                        
                        if title and len(title) > 5 and url:
                            if not url.startswith('http'):
                                url = f"http://basic.10jqka.com.cn{url}" if url.startswith('/') else f"http://basic.10jqka.com.cn/{url}"
                            
                            # 查找时间
                            time_elem = item.find(['span', 'time', 'em'], class_=lambda x: x and ('time' in x.lower() if x else False))
                            if not time_elem:
                                # 尝试从文本中提取时间
                                time_match = re.search(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}', item.get_text())
                                time_text = time_match.group() if time_match else ''
                            else:
                                time_text = time_elem.get_text(strip=True)
                            
                            news_item = {
                                'title': title,
                                'content': '',
                                'url': url,
                                'publish_time': time_text,
                                'source': '同花顺'
                            }
                            news_list.append(news_item)
                            
                            if len(news_list) >= max_news:
                                break
                    
            if news_list:
                logger.info(f"[同花顺新闻] 成功获取 {len(news_list)} 条新闻")
            else:
                logger.warning(f"[同花顺新闻] 未找到新闻，可能需要更新HTML解析逻辑")
            
        except Exception as e:
            logger.error(f"[同花顺新闻] 获取失败: {e}", exc_info=True)
        
        return news_list
    
    def get_stock_news_xueqiu(self, stock_code: str, max_news: int = 10) -> List[Dict]:
        """
        从雪球获取股票新闻和讨论（使用网页爬取）
        
        Args:
            stock_code: 股票代码（6位数字，需要转换为雪球格式）
            max_news: 最大新闻数量
            
        Returns:
            List[Dict]: 新闻列表
        """
        logger.info(f"[雪球新闻] 开始获取股票 {stock_code} 的新闻")
        news_list = []
        
        try:
            # 雪球股票代码格式转换
            if stock_code.startswith('60'):
                xueqiu_code = f"SH{stock_code}"
            elif stock_code.startswith(('00', '30')):
                xueqiu_code = f"SZ{stock_code}"
            else:
                xueqiu_code = stock_code
            
            # 方法1: 尝试使用网页爬取
            page_url = f"https://xueqiu.com/S/{xueqiu_code}"
            
            response = requests.get(page_url, headers=self.headers, timeout=self.timeout)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找新闻/讨论链接
                news_links = soup.find_all('a', href=re.compile(r'/statuses/|/S/'))
                
                for link in news_links[:max_news * 2]:
                    title = link.get_text(strip=True)
                    url = link.get('href', '')
                    
                    if title and len(title) > 5 and url:
                        if not url.startswith('http'):
                            url = f"https://xueqiu.com{url}" if url.startswith('/') else f"https://xueqiu.com/{url}"
                        
                        # 尝试从父元素获取时间
                        parent = link.find_parent(['div', 'li'])
                        time_text = ''
                        if parent:
                            time_elem = parent.find(string=re.compile(r'\d{1,2}[-/]\d{1,2}|今天|昨天'))
                            if time_elem:
                                time_text = str(time_elem).strip()
                        
                        news_item = {
                            'title': title,
                            'content': '',
                            'url': url,
                            'publish_time': time_text,
                            'source': '雪球'
                        }
                        news_list.append(news_item)
                        
                        if len(news_list) >= max_news:
                            break
                
                if news_list:
                    logger.info(f"[雪球新闻] 成功获取 {len(news_list)} 条新闻（网页爬取）")
                    return news_list
            
            # 方法2: 尝试使用API（需要添加cookie或token）
            logger.warning(f"[雪球新闻] 网页爬取失败，尝试API方法")
            
        except Exception as e:
            logger.error(f"[雪球新闻] 获取失败: {e}", exc_info=True)
        
        return news_list
    
    def get_stock_news_hexun(self, stock_code: str, max_news: int = 10) -> List[Dict]:
        """
        从和讯网获取股票新闻（改进HTML解析）
        
        Args:
            stock_code: 股票代码（6位数字）
            max_news: 最大新闻数量
            
        Returns:
            List[Dict]: 新闻列表
        """
        logger.info(f"[和讯网新闻] 开始获取股票 {stock_code} 的新闻")
        news_list = []
        
        try:
            # 和讯网新闻页面
            search_url = f"http://stock.hexun.com/{stock_code}/"
            
            response = requests.get(search_url, headers=self.headers, timeout=self.timeout)
            if response.status_code == 200:
                # 确保编码正确
                html_text = self._ensure_encoding(response)
                soup = BeautifulSoup(html_text, 'html.parser')
                
                # 查找新闻链接（多种选择器）
                news_links = []
                
                # 选择器1: 查找包含新闻的链接
                links = soup.find_all('a', href=re.compile(r'/news|/xinwen|/article'))
                if links:
                    news_links = links[:max_news * 2]
                else:
                    # 选择器2: 查找列表中的链接
                    list_items = soup.find_all(['li', 'div'], class_=lambda x: x and ('news' in x.lower() if x else False))
                    for item in list_items:
                        link = item.find('a')
                        if link:
                            news_links.append(link)
                
                for link in news_links[:max_news * 2]:
                    title = self._safe_get_text(link)
                    url = link.get('href', '')
                    
                    if title and len(title) > 5 and url:
                        if not url.startswith('http'):
                            url = f"http://stock.hexun.com{url}" if url.startswith('/') else f"http://stock.hexun.com/{url}"
                        
                        # 查找时间
                        parent = link.find_parent(['li', 'div', 'tr'])
                        time_text = ''
                        if parent:
                            time_elem = parent.find(['span', 'time', 'em'], class_=lambda x: x and ('time' in x.lower() if x else False))
                            if not time_elem:
                                parent_text = self._safe_get_text(parent)
                                time_match = re.search(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}', parent_text)
                                time_text = time_match.group() if time_match else ''
                            else:
                                time_text = self._safe_get_text(time_elem)
                        
                        news_item = {
                            'title': title,
                            'content': '',
                            'url': url,
                            'publish_time': time_text,
                            'source': '和讯网'
                        }
                        news_list.append(news_item)
                        
                        if len(news_list) >= max_news:
                            break
                    
            if news_list:
                logger.info(f"[和讯网新闻] 成功获取 {len(news_list)} 条新闻")
            else:
                logger.warning(f"[和讯网新闻] 未找到新闻，可能需要更新HTML解析逻辑")
            
        except Exception as e:
            logger.error(f"[和讯网新闻] 获取失败: {e}", exc_info=True)
        
        return news_list
    
    def get_stock_news_eastmoney(self, stock_code: str, max_news: int = 10) -> List[Dict]:
        """
        从东方财富网获取股票新闻（使用网页爬取，不依赖AKShare API）
        
        Args:
            stock_code: 股票代码（6位数字）
            max_news: 最大新闻数量
            
        Returns:
            List[Dict]: 新闻列表
        """
        logger.info(f"[东方财富新闻] 开始获取股票 {stock_code} 的新闻")
        news_list = []
        
        try:
            # 处理股票代码，添加市场前缀
            if stock_code.startswith('60'):
                market_code = f"sh{stock_code}"
            elif stock_code.startswith(('00', '30')):
                market_code = f"sz{stock_code}"
            else:
                market_code = stock_code
            
            # 东方财富新闻页面
            news_url = f"http://guba.eastmoney.com/list,{market_code},f.html"
            
            response = requests.get(news_url, headers=self.headers, timeout=self.timeout)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找新闻/帖子链接
                news_links = soup.find_all('a', href=re.compile(r'/news/|/article/|/guba/'))
                
                for link in news_links[:max_news * 2]:
                    title = link.get_text(strip=True)
                    url = link.get('href', '')
                    
                    if title and len(title) > 5 and url:
                        if not url.startswith('http'):
                            url = f"http://guba.eastmoney.com{url}" if url.startswith('/') else f"http://guba.eastmoney.com/{url}"
                        
                        # 查找时间
                        parent = link.find_parent(['div', 'li', 'tr'])
                        time_text = ''
                        if parent:
                            time_elem = parent.find(['span', 'time'], class_=lambda x: x and ('time' in x.lower() if x else False))
                            if not time_elem:
                                time_match = re.search(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}', parent.get_text())
                                time_text = time_match.group() if time_match else ''
                            else:
                                time_text = time_elem.get_text(strip=True)
                        
                        news_item = {
                            'title': title,
                            'content': '',
                            'url': url,
                            'publish_time': time_text,
                            'source': '东方财富'
                        }
                        news_list.append(news_item)
                        
                        if len(news_list) >= max_news:
                            break
                
                if news_list:
                    logger.info(f"[东方财富新闻] 成功获取 {len(news_list)} 条新闻")
                    return news_list
            
            # 备用方法：尝试使用搜索
            search_url = f"http://so.eastmoney.com/web/s?keyword={stock_code}"
            response = requests.get(search_url, headers=self.headers, timeout=self.timeout)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                links = soup.find_all('a', href=re.compile(r'/news/'))
                for link in links[:max_news]:
                    title = link.get_text(strip=True)
                    if title and len(title) > 5:
                        url = link.get('href', '')
                        if not url.startswith('http'):
                            url = f"http://so.eastmoney.com{url}"
                        
                        news_item = {
                            'title': title,
                            'content': '',
                            'url': url,
                            'publish_time': '',
                            'source': '东方财富'
                        }
                        news_list.append(news_item)
                        
                        if len(news_list) >= max_news:
                            break
                
                if news_list:
                    logger.info(f"[东方财富新闻] 成功获取 {len(news_list)} 条新闻（搜索方法）")
                    return news_list
                    
        except Exception as e:
            logger.error(f"[东方财富新闻] 获取失败: {e}", exc_info=True)
        
        return news_list
    
    def get_stock_news_akshare(self, stock_code: str, max_news: int = 10) -> List[Dict]:
        """
        使用AKShare获取股票新闻（备用方案）
        
        Args:
            stock_code: 股票代码（6位数字）
            max_news: 最大新闻数量
            
        Returns:
            List[Dict]: 新闻列表
        """
        logger.info(f"[AKShare新闻] 开始获取股票 {stock_code} 的新闻")
        news_list = []
        
        try:
            from joestock.tradingagents.dataflows.akshare_utils import get_stock_news_em
            
            news_df = get_stock_news_em(stock_code, max_news=max_news)
            
            if not news_df.empty:
                for _, row in news_df.iterrows():
                    news_item = {
                        'title': str(row.get('标题', '')),
                        'content': str(row.get('内容', '')),
                        'url': str(row.get('链接', '')),
                        'publish_time': str(row.get('时间', '')),
                        'source': 'AKShare-东方财富'
                    }
                    if news_item['title']:
                        news_list.append(news_item)
                
                logger.info(f"[AKShare新闻] 成功获取 {len(news_list)} 条新闻")
            else:
                logger.warning(f"[AKShare新闻] 返回空数据")
                
        except Exception as e:
            logger.error(f"[AKShare新闻] 获取失败: {e}", exc_info=True)
        
        return news_list


def get_china_stock_news(stock_code: str, max_news: int = 10, sources: Optional[List[str]] = None, company_name: str = "") -> str:
    """
    获取国内股票新闻（统一接口）
    
    Args:
        stock_code: 股票代码（6位数字）
        max_news: 最大新闻数量
        sources: 新闻源列表，可选值：['akshare', 'eastmoney', 'cailianpress', 'sina', '10jqka', 'xueqiu', 'hexun']
                 如果为None，则使用所有可用源（优先使用AKShare和东方财富）
        company_name: 公司名称（用于过滤无关新闻），可选
        
    Returns:
        str: 格式化的新闻内容
    """
    logger.info(f"[国内新闻] 开始获取股票 {stock_code} 的新闻，最大数量: {max_news}")
    
    # 清理股票代码
    clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                          .replace('.XSHE', '').replace('.XSHG', '').strip()
    
    # 验证股票代码格式
    if not clean_code.isdigit() or len(clean_code) != 6:
        logger.warning(f"[国内新闻] 股票代码格式可能不正确: {stock_code} -> {clean_code}")
    
    provider = ChinaNewsProvider()
    
    # 默认使用所有新闻源（优先使用最可靠的源）
    if sources is None:
        sources = ['akshare', 'eastmoney', '10jqka', 'sina', 'hexun', 'cailianpress', 'xueqiu']
    
    all_news = []
    
    # 并行获取所有新闻源
    from concurrent.futures import ThreadPoolExecutor, as_completed
    
    source_functions = {
        'akshare': provider.get_stock_news_akshare,  # 最可靠，优先使用
        'eastmoney': provider.get_stock_news_eastmoney,  # 东方财富网页爬取
        '10jqka': provider.get_stock_news_10jqka,
        'sina': provider.get_stock_news_sina,
        'hexun': provider.get_stock_news_hexun,
        'cailianpress': provider.get_stock_news_cailianpress,
        'xueqiu': provider.get_stock_news_xueqiu
    }
    
    with ThreadPoolExecutor(max_workers=len(sources)) as executor:
        futures = {}
        for source in sources:
            if source in source_functions:
                future = executor.submit(source_functions[source], clean_code, max_news)
                futures[future] = source
    
        for future in as_completed(futures):
            source_name = futures[future]
            try:
                news_list = future.result(timeout=10)
                if news_list:
                    all_news.extend(news_list)
                    logger.info(f"[国内新闻] {source_name} 获取成功: {len(news_list)} 条")
            except Exception as e:
                logger.error(f"[国内新闻] {source_name} 获取失败: {e}")
    
    # 去重和过滤
    seen_titles = set()
    unique_news = []
    
    # 构建过滤关键词
    filter_keywords = [stock_code, clean_code]
    if company_name and company_name != stock_code:
        # 提取公司名核心词
        clean_company_name = company_name.replace('股份有限公司', '').replace('有限公司', '')\
                                         .replace('股份', '').replace('集团', '').strip()
        if clean_company_name and len(clean_company_name) > 1:
            filter_keywords.append(clean_company_name)
            if len(company_name) <= 20:
                filter_keywords.append(company_name)
    
    logger.info(f"[国内新闻] 🔍 过滤关键词: {filter_keywords}")
    
    for news in all_news:
        title = news.get('title', '')
        if not title or title in seen_titles:
            continue
        
        # 如果提供了公司名称，进行相关性过滤
        if company_name:
            title_lower = title.lower()
            is_relevant = any(keyword and len(keyword) > 1 and keyword.lower() in title_lower 
                            for keyword in filter_keywords)
            if not is_relevant:
                logger.debug(f"[国内新闻] ⚠️ 过滤无关新闻: {title[:50]}...")
                continue
        
        seen_titles.add(title)
        unique_news.append(news)
    
    # 按时间排序（最新的在前），并计算时效性评分
    from datetime import datetime, timedelta
    
    current_time = datetime.now()
    for news in unique_news:
        # 计算时效性评分（0-1，1表示最新）
        publish_time_str = news.get('publish_time', '')
        if publish_time_str:
            try:
                # 尝试解析时间
                if isinstance(publish_time_str, str):
                    # 尝试多种时间格式
                    time_formats = [
                        '%Y-%m-%d %H:%M:%S',
                        '%Y-%m-%d %H:%M',
                        '%Y-%m-%d',
                        '%m-%d %H:%M',
                        '%H:%M:%S'
                    ]
                    publish_time = None
                    for fmt in time_formats:
                        try:
                            publish_time = datetime.strptime(publish_time_str, fmt)
                            # 如果只有时间没有日期，使用今天的日期
                            if fmt == '%H:%M:%S' or fmt == '%H:%M':
                                publish_time = datetime.combine(current_time.date(), publish_time.time())
                            break
                        except:
                            continue
                    
                    if publish_time:
                        # 计算时间差（小时）
                        time_diff = (current_time - publish_time).total_seconds() / 3600
                        # 时效性评分：1小时内=1.0，24小时内=0.8，7天内=0.5，超过7天=0.2
                        if time_diff <= 1:
                            news['freshness_score'] = 1.0
                        elif time_diff <= 24:
                            news['freshness_score'] = 0.8
                        elif time_diff <= 168:  # 7天
                            news['freshness_score'] = 0.5
                        else:
                            news['freshness_score'] = 0.2
                    else:
                        news['freshness_score'] = 0.5  # 无法解析时间，给中等评分
                else:
                    news['freshness_score'] = 0.5
            except:
                news['freshness_score'] = 0.5
        else:
            news['freshness_score'] = 0.3  # 没有时间信息，给较低评分
    
    # 按时效性评分和时间排序（时效性优先，然后按时间）
    unique_news.sort(key=lambda x: (
        x.get('freshness_score', 0.5),
        x.get('publish_time', '')
    ), reverse=True)
    
    # 限制数量
    unique_news = unique_news[:max_news]
    
    # 格式化输出
    if not unique_news:
        return f"❌ 无法获取股票 {stock_code} 的国内新闻数据，所有新闻源均不可用"
    
    result_lines = [f"# {stock_code} 国内新闻报告\n"]
    result_lines.append(f"获取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    result_lines.append(f"新闻数量: {len(unique_news)} 条\n\n")
    
    for i, news in enumerate(unique_news, 1):
        result_lines.append(f"## {i}. {news.get('title', '无标题')}\n")
        result_lines.append(f"**来源**: {news.get('source', '未知')}\n")
        if news.get('publish_time'):
            # 计算时效性标签
            freshness_score = news.get('freshness_score', 0.5)
            if freshness_score >= 0.8:
                time_label = "🆕 最新"
            elif freshness_score >= 0.5:
                time_label = "📅 近期"
            else:
                time_label = "📰 历史"
            result_lines.append(f"**时间**: {news.get('publish_time')} {time_label}\n")
        if news.get('content'):
            result_lines.append(f"**摘要**: {news.get('content')}\n")
        if news.get('url'):
            result_lines.append(f"**链接**: {news.get('url')}\n")
        result_lines.append("\n")
    
    result = "".join(result_lines)
    logger.info(f"[国内新闻] 成功获取并格式化 {len(unique_news)} 条新闻")
    
    return result

