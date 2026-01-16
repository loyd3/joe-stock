#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据源诊断工具
用于诊断为什么某些数据源失败
"""

import logging
import sys
from typing import Dict, List, Any
from datetime import datetime, timedelta

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler
from joestock.core.crawling.crawling_utils import CrawlingConfig, get_http_client
from urllib.parse import quote, urljoin

def diagnose_source(source_name: str, stock_code: str = "000001", stock_name: str = "平安银行"):
    """
    诊断单个数据源
    
    Args:
        source_name: 数据源名称
        stock_code: 股票代码
        stock_name: 股票名称
    """
    print(f"\n{'='*60}")
    print(f"诊断数据源: {source_name}")
    print(f"{'='*60}")
    
    # 加载配置
    config = CrawlingConfig("stock_news_social.json")
    config_data = config.config
    
    # 查找数据源配置
    source_config = None
    for source in config_data.get('news_sources', []):
        if source.get('name') == source_name:
            source_config = source
            break
    
    if not source_config:
        print(f"❌ 未找到数据源配置: {source_name}")
        return
    
    print(f"✅ 找到数据源配置")
    print(f"   - 类型: {source_config.get('type', 'unknown')}")
    print(f"   - 启用状态: {source_config.get('enabled', True)}")
    
    if not source_config.get('enabled', True):
        print(f"⚠️ 数据源已禁用")
        return
    
    # 根据类型进行诊断
    source_type = source_config.get('type', 'web')
    
    if source_type == 'web':
        diagnose_web_source(source_config, stock_code, stock_name)
    elif source_type == 'api':
        diagnose_api_source(source_config, stock_code, stock_name)
    else:
        print(f"⚠️ 不支持的数据源类型: {source_type}")

def diagnose_web_source(source_config: Dict, stock_code: str, stock_name: str):
    """诊断网页数据源"""
    print(f"\n📄 网页数据源诊断")
    
    base_url = source_config.get('base_url', '')
    search_url_template = source_config.get('search_url_template', '')
    selectors = source_config.get('selectors', {})
    
    print(f"   - 基础URL: {base_url}")
    print(f"   - 搜索URL模板: {search_url_template}")
    print(f"   - 选择器配置: {selectors}")
    
    # 构建搜索URL
    if search_url_template:
        search_url = search_url_template.format(
            keyword=quote(stock_code),
            start_date=datetime.now().strftime('%Y%m%d'),
            end_date=datetime.now().strftime('%Y%m%d')
        )
        print(f"\n🔗 构建的搜索URL: {search_url}")
        
        # 测试URL访问
        print(f"\n🌐 测试URL访问...")
        try:
            http_client = get_http_client()
            response = http_client.request(
                method='GET',
                url=search_url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                },
                timeout=10
            )
            
            if response is None:
                print(f"❌ 请求返回None")
                return
            
            if hasattr(response, 'status_code'):
                print(f"   - HTTP状态码: {response.status_code}")
                if response.status_code == 200:
                    print(f"✅ URL访问成功")
                    html_content = response.text if hasattr(response, 'text') else str(response)
                    print(f"   - 响应长度: {len(html_content)} 字符")
                    
                    # 测试选择器
                    print(f"\n🔍 测试选择器...")
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(html_content, 'html.parser')
                    
                    list_selector = selectors.get('list', '')
                    elements = []
                    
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
                                    found_elements = soup.select(selector)
                                    if found_elements:
                                        elements = found_elements
                                        print(f"   ✅ 列表选择器 '{selector}': 找到 {len(elements)} 个元素")
                                        break
                                    else:
                                        print(f"   ⚠️ 列表选择器 '{selector}': 未找到元素")
                                except Exception as e:
                                    print(f"   ❌ 列表选择器 '{selector}' 执行失败: {e}")
                                    continue
                        
                        if len(elements) == 0:
                            print(f"\n⚠️ 所有列表选择器都未找到匹配的元素，可能的原因：")
                            print(f"      1. 选择器已过时")
                            print(f"      2. 网站结构已改变")
                            print(f"      3. 需要登录或验证")
                            
                            # 尝试查找可能的新闻容器
                            print(f"\n   🔎 尝试查找可能的新闻容器...")
                            possible_containers = soup.find_all(['div', 'li', 'article'], class_=lambda x: x and ('news' in str(x).lower() or 'item' in str(x).lower() or 'list' in str(x).lower() or 'result' in str(x).lower()))
                            print(f"      找到 {len(possible_containers)} 个可能的容器")
                            
                            if len(possible_containers) > 0:
                                print(f"      建议的选择器（示例）:")
                                seen_classes = set()
                                for i, container in enumerate(possible_containers[:5]):
                                    classes = container.get('class', [])
                                    if classes:
                                        class_str = ' '.join(classes)
                                        if class_str not in seen_classes:
                                            seen_classes.add(class_str)
                                            print(f"        - .{'.'.join(classes)}")
                    else:
                        print(f"⚠️ 未配置列表选择器")
                    
                    # 如果找到了元素，尝试实际提取新闻（特别是百度新闻）
                    if len(elements) > 0:
                        source_name = source_config.get('name', '')
                        print(f"\n📰 尝试提取新闻（找到 {len(elements)} 个元素）...")
                        news_items = extract_news_from_elements(elements, selectors, source_name, base_url)
                        
                        if news_items:
                            print(f"✅ 成功提取 {len(news_items)} 条新闻")
                            print(f"\n{'='*60}")
                            print(f"📋 爬取到的新闻列表:")
                            print(f"{'='*60}")
                            for i, item in enumerate(news_items[:10], 1):  # 最多显示10条
                                print(f"\n{i}. {item.get('title', '无标题')[:80]}")
                                if item.get('url'):
                                    print(f"   链接: {item.get('url', '')[:100]}")
                                if item.get('publish_time'):
                                    print(f"   时间: {item.get('publish_time', '')}")
                                if item.get('content'):
                                    content = item.get('content', '')[:100]
                                    if content:
                                        print(f"   摘要: {content}...")
                                if item.get('source') and item.get('source') != source_name:
                                    print(f"   来源: {item.get('source', '')}")
                            
                            if len(news_items) > 10:
                                print(f"\n... 还有 {len(news_items) - 10} 条新闻未显示")
                        else:
                            print(f"⚠️ 未能提取到新闻，可能的原因：")
                            print(f"      1. 标题选择器不正确")
                            print(f"      2. 元素结构不符合预期")
                            print(f"      3. 需要更复杂的提取逻辑")
                            
                            # 显示第一个元素的HTML结构（用于调试）
                            if len(elements) > 0:
                                print(f"\n   🔍 第一个元素的HTML结构（前500字符）:")
                                print(f"   {str(elements[0])[:500]}...")
                elif response.status_code == 404:
                    print(f"❌ 页面不存在 (404)")
                    print(f"   可能的原因：URL模板已过时")
                elif response.status_code == 403:
                    print(f"❌ 访问被拒绝 (403)")
                    print(f"   可能的原因：需要登录或反爬虫机制")
                else:
                    print(f"❌ HTTP错误: {response.status_code}")
            else:
                print(f"⚠️ 响应对象没有status_code属性")
                
        except Exception as e:
            print(f"❌ 请求异常: {e}")
            import traceback
            traceback.print_exc()
    else:
        print(f"⚠️ 未配置搜索URL模板")

def extract_news_from_elements(elements, selectors: Dict, source_name: str, base_url: str = '') -> List[Dict[str, Any]]:
    """
    从元素列表中提取新闻
    
    Args:
        elements: BeautifulSoup元素列表
        selectors: 选择器配置
        source_name: 数据源名称
        base_url: 基础URL
    
    Returns:
        新闻列表
    """
    news_items = []
    
    for elem in elements:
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
            
            # 处理百度跳转链接
            if source_name == "百度新闻" and url and '/link?url=' in url:
                try:
                    from urllib.parse import urlparse, parse_qs, unquote
                    parsed = urlparse(url)
                    params = parse_qs(parsed.query)
                    if 'url' in params:
                        url = unquote(params['url'][0])
                except Exception:
                    pass
            
            # 处理相对URL：转换为绝对URL
            if url:
                if url.startswith('//'):
                    url = 'https:' + url
                elif url.startswith('/'):
                    if base_url:
                        url = urljoin(base_url, url)
                elif not url.startswith('http'):
                    if base_url:
                        url = urljoin(base_url, url)
            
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
                news_items.append({
                    'title': title,
                    'url': url,
                    'content': content,
                    'publish_time': publish_time,
                    'source': source,
                })
        except Exception as e:
            print(f"   ⚠️ 提取新闻项失败: {e}")
            continue
    
    return news_items

def diagnose_api_source(source_config: Dict, stock_code: str, stock_name: str):
    """诊断API数据源"""
    print(f"\n🔌 API数据源诊断")
    
    source_name = source_config.get('name', '')
    api_type = source_config.get('api_type', 'http')
    
    print(f"   - API类型: {api_type}")
    
    if source_name == "AKShare新闻" or api_type == "akshare":
        diagnose_akshare_source(source_config, stock_code, stock_name)
    else:
        print(f"⚠️ 不支持的API类型: {api_type}")

def diagnose_akshare_source(source_config: Dict, stock_code: str, stock_name: str):
    """诊断AKShare数据源"""
    print(f"\n📊 AKShare新闻源诊断")
    
    # 检查AKShare是否可用
    print(f"\n1. 检查AKShare库...")
    try:
        from joestock.aianalysis.core.dataflow.akshare_utils import get_stock_news_em
        print(f"✅ AKShare工具导入成功")
    except ImportError as e:
        print(f"❌ AKShare工具导入失败: {e}")
        return
    
    # 检查股票代码格式
    print(f"\n2. 检查股票代码...")
    clean_code = stock_code.replace('.SH', '').replace('.SZ', '').replace('.SS', '')\
                          .replace('.XSHE', '').replace('.XSHG', '').strip()
    
    print(f"   - 原始代码: {stock_code}")
    print(f"   - 清理后: {clean_code}")
    
    if not clean_code.isdigit() or len(clean_code) != 6:
        print(f"⚠️ 股票代码格式不正确（需要6位数字）")
        print(f"   尝试从股票名称获取代码...")
        
        # 尝试从名称获取代码
        try:
            import joestock.lib.database as mdb
            import joestock.core.tablestructure as tbs
            
            table_name = tbs.TABLE_CN_STOCK_SPOT['name']
            sql = f"SELECT code FROM `{table_name}` WHERE name = %s LIMIT 1"
            result = mdb.executeSql(sql, (stock_name,))
            
            if result and len(result) > 0:
                code = result[0][0] if isinstance(result[0], (list, tuple)) else result[0].get('code', '')
                if code and len(str(code)) == 6 and str(code).isdigit():
                    clean_code = str(code)
                    print(f"✅ 从数据库找到股票代码: {stock_name} -> {clean_code}")
                else:
                    print(f"❌ 数据库返回的代码格式不正确: {code}")
            else:
                print(f"⚠️ 数据库中未找到股票: {stock_name}")
        except Exception as e:
            print(f"⚠️ 数据库查询失败: {e}")
    
    # 测试API调用
    print(f"\n3. 测试AKShare API调用...")
    try:
        from joestock.aianalysis.core.dataflow.akshare_utils import get_stock_news_em
        
        print(f"   调用 get_stock_news_em('{clean_code}', max_news=5)...")
        news_df = get_stock_news_em(clean_code, max_news=5)
        
        if news_df is None:
            print(f"❌ API返回None")
        elif news_df.empty:
            print(f"⚠️ API返回空DataFrame")
            print(f"   可能的原因：")
            print(f"      1. 该股票没有新闻")
            print(f"      2. API接口变更")
            print(f"      3. 网络问题")
        else:
            print(f"✅ API调用成功")
            print(f"   - 返回 {len(news_df)} 条新闻")
            print(f"   - 列名: {list(news_df.columns)}")
            
            # 显示第一条新闻
            if len(news_df) > 0:
                first_news = news_df.iloc[0]
                print(f"\n   第一条新闻示例:")
                for col in news_df.columns:
                    value = first_news.get(col, '')
                    if value:
                        print(f"     - {col}: {str(value)[:50]}...")
    except Exception as e:
        print(f"❌ API调用失败: {e}")
        import traceback
        traceback.print_exc()

def main():
    """主函数"""
    if len(sys.argv) > 1:
        source_name = sys.argv[1]
        stock_code = sys.argv[2] if len(sys.argv) > 2 else "000001"
        stock_name = sys.argv[3] if len(sys.argv) > 3 else "平安银行"
    else:
        # 默认诊断失败的3个数据源
        sources_to_diagnose = ["新浪财经", "百度新闻", "AKShare新闻"]
        stock_code = "000001"
        stock_name = "平安银行"
        
        print("="*60)
        print("数据源诊断工具")
        print("="*60)
        print(f"\n将诊断以下数据源: {', '.join(sources_to_diagnose)}")
        print(f"使用股票: {stock_code} ({stock_name})")
        
        for source_name in sources_to_diagnose:
            diagnose_source(source_name, stock_code, stock_name)
        
        print(f"\n{'='*60}")
        print("诊断完成")
        print(f"{'='*60}")
        return
    
    diagnose_source(source_name, stock_code, stock_name)

if __name__ == "__main__":
    main()

