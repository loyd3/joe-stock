#!/usr/bin/env python3
"""
热点数据服务模块（独立实现）
直接调用newsnow API获取热点新闻，不依赖TrendRadar项目
"""

import logging
import requests
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from collections import Counter
import time

from joestock.tradingagents.utils.logging_manager import get_logger

logger = get_logger('trendradar')

# newsnow API 基础地址
NEWSNOW_API_BASE = "https://newsnow.busiyi.world/api/s"

# 支持的平台列表（从newsnow项目获取）
SUPPORTED_PLATFORMS = {
    'zhihu': '知乎',
    'weibo': '微博',
    'baidu': '百度热搜',
    'toutiao': '今日头条',
    'wallstreetcn-hot': '华尔街见闻',
    'thepaper': '澎湃新闻',
    'ifeng': '凤凰网',
    'bilibili': 'bilibili热搜',
    'douyin': '抖音',
    'tieba': '贴吧',
    'cls': '财联社热门',
}

# 财经、股票、时政相关关键词（用于过滤新闻）
FINANCE_KEYWORDS = [
    # 财经相关
    '财经', '金融', '经济', '股市', 'A股', '港股', '美股', '股票', '证券', '基金', '投资', '理财',
    '银行', '保险', '信托', '债券', '期货', '外汇', '黄金', '原油', '大宗商品',
    'GDP', 'CPI', 'PPI', 'PMI', '通胀', '通缩', '利率', '汇率', '货币政策', '财政政策',
    '央行', '证监会', '银保监会', '财政部', '发改委',
    # 股票相关
    '涨停', '跌停', '涨跌', '涨幅', '跌幅', '成交量', '成交额', '市值', '估值',
    'IPO', '上市', '退市', '重组', '并购', '增发', '配股', '分红', '派息',
    '财报', '业绩', '营收', '利润', '净利润', '毛利率', '净利率', 'ROE', 'ROA',
    '市盈率', '市净率', 'PEG', 'EPS', '每股收益',
    # 时政相关
    '政策', '改革', '监管', '法规', '条例', '通知', '意见', '办法',
    '国务院', '发改委', '商务部', '工信部', '科技部', '教育部',
    '两会', '人大', '政协', '政府工作报告', '十四五', '规划',
    '外交', '国际', '贸易', '关税', '制裁', '合作', '协议',
    # 行业相关
    '房地产', '楼市', '房价', '土地', '基建', '交通', '能源', '电力', '石油', '天然气',
    '科技', '互联网', 'AI', '人工智能', '芯片', '半导体', '5G', '新能源', '电动车',
    '医疗', '医药', '教育', '消费', '零售', '制造业', '服务业',
]


class TrendRadarDataService:
    """热点数据服务类（独立实现）"""
    
    def __init__(self, request_interval: float = 1.0):
        """
        初始化热点数据服务
        
        Args:
            request_interval: 请求间隔（秒），避免请求过快
        """
        self.request_interval = request_interval
        self.last_request_time = 0
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
        })
    
    def _rate_limit(self):
        """请求速率限制"""
        current_time = time.time()
        elapsed = current_time - self.last_request_time
        if elapsed < self.request_interval:
            time.sleep(self.request_interval - elapsed)
        self.last_request_time = time.time()
    
    def _fetch_platform_data(self, platform_id: str) -> Optional[List[Dict]]:
        """
        从newsnow API获取指定平台的数据
        
        Args:
            platform_id: 平台ID
            
        Returns:
            新闻列表，如果失败返回None
        """
        self._rate_limit()
        
        url = f"{NEWSNOW_API_BASE}?id={platform_id}&latest"
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # newsnow API返回格式: {"status": "success", "items": [...]} 或直接是数组
            items = []
            if isinstance(data, dict):
                if data.get('status') in ['success', 'cache']:
                    items = data.get('items', [])
                else:
                    logger.warning(f"平台 {platform_id} 返回状态异常: {data.get('status')}")
                    return None
            elif isinstance(data, list):
                items = data
            else:
                logger.warning(f"平台 {platform_id} 返回数据格式异常: {type(data)}")
                return None
            
            news_list = []
            for idx, item in enumerate(items, 1):
                if isinstance(item, dict):
                    title = item.get('title', item.get('text', ''))
                    # 跳过无效标题
                    if not title or isinstance(title, float) or not str(title).strip():
                        continue
                    title = str(title).strip()
                    url = item.get('url', item.get('link', ''))
                    mobile_url = item.get('mobileUrl', item.get('mobile_url', url))
                    
                    news_list.append({
                        'title': title,
                        'url': url,
                        'mobileUrl': mobile_url,
                        'rank': idx,
                        'platform': platform_id,
                        'platform_name': SUPPORTED_PLATFORMS.get(platform_id, platform_id),
                        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })
                elif isinstance(item, str):
                    # 如果返回的是字符串列表
                    if item.strip():
                        news_list.append({
                            'title': item.strip(),
                            'url': '',
                            'mobileUrl': '',
                            'rank': idx,
                            'platform': platform_id,
                            'platform_name': SUPPORTED_PLATFORMS.get(platform_id, platform_id),
                            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })
            
            logger.debug(f"从平台 {platform_id} 获取到 {len(news_list)} 条新闻")
            return news_list
            
        except requests.exceptions.RequestException as e:
            logger.warning(f"获取平台 {platform_id} 数据失败: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.warning(f"解析平台 {platform_id} 数据失败: {e}")
            return None
        except Exception as e:
            logger.error(f"处理平台 {platform_id} 数据时出错: {e}", exc_info=True)
            return None
    
    def _is_finance_related(self, title: str) -> bool:
        """
        判断新闻标题是否与财经、股票、时政相关
        
        Args:
            title: 新闻标题
            
        Returns:
            bool: 是否相关
        """
        if not title:
            return False
        
        title_lower = title.lower()
        for keyword in FINANCE_KEYWORDS:
            if keyword.lower() in title_lower:
                return True
        return False
    
    def get_latest_hotspots(
        self,
        platforms: Optional[List[str]] = None,
        limit: int = 50,
        include_url: bool = True,
        filter_finance: bool = True
    ) -> List[Dict]:
        """
        获取最新热点新闻
        
        Args:
            platforms: 平台ID列表，None表示所有平台
            limit: 返回条数限制，默认50
            include_url: 是否包含URL链接
            filter_finance: 是否过滤财经、股票、时政相关新闻，默认True
            
        Returns:
            热点新闻列表
        """
        if platforms is None:
            platforms = list(SUPPORTED_PLATFORMS.keys())
        
        all_news = []
        
        for platform_id in platforms:
            if platform_id not in SUPPORTED_PLATFORMS:
                logger.warning(f"不支持的平台ID: {platform_id}")
                continue
            
            news_list = self._fetch_platform_data(platform_id)
            if news_list:
                all_news.extend(news_list)
        
        # 如果启用财经过滤，只保留财经、股票、时政相关的新闻
        if filter_finance:
            original_count = len(all_news)
            filtered_news = []
            for news in all_news:
                title = news.get('title', '')
                if self._is_finance_related(title):
                    filtered_news.append(news)
            all_news = filtered_news
            logger.info(f"财经过滤后剩余 {len(all_news)} 条新闻（原始 {original_count} 条）")
        
        # 按排名排序
        all_news.sort(key=lambda x: x.get('rank', 999))
        
        # 限制返回数量
        result = all_news[:limit]
        
        logger.info(f"获取到 {len(result)} 条热点新闻（来自 {len(platforms)} 个平台，limit={limit}）")
        return result
    
    def get_hotspots_by_date(
        self,
        target_date: datetime,
        platforms: Optional[List[str]] = None,
        limit: int = 50,
        include_url: bool = True,
        filter_finance: bool = True
    ) -> List[Dict]:
        """
        按指定日期获取热点新闻
        
        注意：newsnow API只提供最新数据，历史数据需要自己存储
        这里返回当前最新数据，但标记为指定日期
        
        Args:
            target_date: 目标日期
            platforms: 平台ID列表
            limit: 返回条数限制，默认50
            include_url: 是否包含URL链接
            filter_finance: 是否过滤财经、股票、时政相关新闻，默认True
            
        Returns:
            热点新闻列表
        """
        # newsnow API只提供最新数据，所以返回当前数据但标记日期
        news_list = self.get_latest_hotspots(platforms, limit, include_url, filter_finance)
        
        # 更新日期标记
        date_str = target_date.strftime('%Y-%m-%d')
        for news in news_list:
            news['date'] = date_str
        
        return news_list
    
    def search_hotspots_by_keyword(
        self,
        keyword: str,
        date_range: Optional[Tuple[datetime, datetime]] = None,
        platforms: Optional[List[str]] = None,
        limit: Optional[int] = None,
        filter_finance: bool = True
    ) -> Dict:
        """
        按关键词搜索热点新闻
        
        Args:
            keyword: 搜索关键词
            date_range: 日期范围（newsnow API不支持历史数据，此参数仅供参考）
            platforms: 平台过滤列表
            limit: 返回条数限制，默认50
            filter_finance: 是否过滤财经、股票、时政相关新闻，默认True
            
        Returns:
            搜索结果字典
        """
        # 获取所有新闻（默认过滤财经相关）
        all_news = self.get_latest_hotspots(platforms, limit=200, include_url=True, filter_finance=filter_finance)
        
        # 搜索包含关键词的新闻
        keyword_lower = keyword.lower()
        results = []
        platform_distribution = Counter()
        
        for news in all_news:
            title = news.get('title', '').lower()
            if keyword_lower in title:
                results.append({
                    'title': news.get('title', ''),
                    'platform': news.get('platform', ''),
                    'platform_name': news.get('platform_name', ''),
                    'rank': news.get('rank', 0),
                    'url': news.get('url', ''),
                    'mobileUrl': news.get('mobileUrl', ''),
                    'date': news.get('date', datetime.now().strftime('%Y-%m-%d')),
                    'ranks': [news.get('rank', 0)],
                    'count': 1,
                    'avg_rank': float(news.get('rank', 0))
                })
                platform_distribution[news.get('platform', '')] += 1
        
        # 计算统计信息
        total_ranks = [item['rank'] for item in results]
        avg_rank = sum(total_ranks) / len(total_ranks) if total_ranks else 0
        
        # 限制返回数量
        total_found = len(results)
        if limit is not None and limit > 0:
            results = results[:limit]
        
        logger.info(f"搜索关键词 '{keyword}' 找到 {len(results)} 条结果")
        
        return {
            "results": results,
            "total": len(results),
            "total_found": total_found,
            "statistics": {
                "platform_distribution": dict(platform_distribution),
                "avg_rank": round(avg_rank, 2),
                "keyword": keyword
            }
        }
    
    def get_trending_topics(
        self,
        top_n: int = 10,
        mode: str = "current"
    ) -> Dict:
        """
        获取热门话题
        
        注意：这是简化实现，基于当前新闻标题中的关键词频率
        
        Args:
            top_n: 返回TOP N话题
            mode: 模式 - daily(当日累计), current(最新一批)
            
        Returns:
            热门话题字典
        """
        # 获取最新新闻
        all_news = self.get_latest_hotspots(limit=100)
        
        # 统计关键词频率（简单实现：按词频统计）
        word_frequency = Counter()
        keyword_to_news = {}
        
        # 常见股票和财经关键词
        finance_keywords = [
            'A股', '港股', '美股', '股市', '股票', '指数', '涨跌', '涨停', '跌停',
            'AI', '人工智能', 'ChatGPT', '特斯拉', '苹果', '微软', '谷歌',
            '比亚迪', '宁德时代', '茅台', '腾讯', '阿里巴巴', '美团',
            '政策', '央行', '证监会', 'IPO', '上市', '退市',
            '财报', '业绩', '利润', '营收', '增长', '下跌'
        ]
        
        for news in all_news:
            title = news.get('title', '')
            for keyword in finance_keywords:
                if keyword in title:
                    word_frequency[keyword] += 1
                    if keyword not in keyword_to_news:
                        keyword_to_news[keyword] = []
                    keyword_to_news[keyword].append(title)
        
        # 获取TOP N关键词
        top_keywords = word_frequency.most_common(top_n)
        
        # 构建话题列表
        topics = []
        for keyword, frequency in top_keywords:
            matched_news = keyword_to_news.get(keyword, [])
            topics.append({
                "keyword": keyword,
                "frequency": frequency,
                "matched_news": len(set(matched_news)),
                "trend": "stable",
                "weight_score": float(frequency)
            })
        
        result = {
            "topics": topics,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "mode": mode,
            "total_keywords": len(word_frequency),
            "description": "基于当前热点新闻的关键词统计"
        }
        
        logger.info(f"获取到 {len(topics)} 个热门话题")
        return result
    
    def get_available_date_range(self) -> Tuple[Optional[datetime], Optional[datetime]]:
        """
        获取可用的日期范围
        
        注意：newsnow API只提供最新数据，所以返回当前日期
        
        Returns:
            (最早日期, 最新日期) 元组
        """
        today = datetime.now()
        return (today, today)
    
    def get_news_for_stock(
        self,
        stock_code: str,
        stock_name: str,
        days: int = 7,
        limit: int = 20
    ) -> List[Dict]:
        """
        获取与股票相关的热点新闻
        
        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            days: 查询最近N天的数据（newsnow API不支持历史数据，此参数仅供参考）
            limit: 返回条数限制
            
        Returns:
            相关新闻列表
        """
        # 构建搜索关键词
        keywords = [stock_name]
        if stock_code:
            keywords.append(stock_code)
            # 移除股票代码中的特殊字符
            clean_code = stock_code.replace('.HK', '').replace('.SZ', '').replace('.SH', '')
            if clean_code != stock_code:
                keywords.append(clean_code)
        
        # 搜索所有关键词的新闻
        all_results = []
        for keyword in keywords:
            if not keyword:
                continue
            try:
                result = self.search_hotspots_by_keyword(
                    keyword=keyword,
                    limit=limit
                )
                all_results.extend(result.get('results', []))
            except Exception as e:
                logger.warning(f"搜索关键词 '{keyword}' 失败: {e}")
        
        # 去重并排序
        seen_titles = set()
        unique_results = []
        for item in all_results:
            title = item.get('title', '')
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_results.append(item)
        
        # 按排名排序
        unique_results.sort(key=lambda x: x.get('rank', 999))
        
        logger.info(f"为股票 {stock_code}({stock_name}) 找到 {len(unique_results)} 条相关新闻")
        return unique_results[:limit]
    
    def is_available(self) -> bool:
        """检查服务是否可用"""
        try:
            # 尝试获取一个平台的数据来测试
            test_data = self._fetch_platform_data('baidu')
            return test_data is not None
        except:
            return False


# 全局单例
_trendradar_service = None


def get_trendradar_service(request_interval: float = 1.0) -> TrendRadarDataService:
    """
    获取热点数据服务单例
    
    Args:
        request_interval: 请求间隔（秒）
        
    Returns:
        TrendRadarDataService实例
    """
    global _trendradar_service
    if _trendradar_service is None:
        _trendradar_service = TrendRadarDataService(request_interval)
    return _trendradar_service
