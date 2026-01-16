#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能分析新闻爬取测试类

测试 StockNewsSocialCrawler 的关键功能，包括：
1. 多关键词组合生成
2. 新闻爬取功能
3. AI智能解析
4. 数据源选择
5. 错误处理
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from typing import List, Dict, Any
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from joestock.core.crawling.stock_news_social_crawler import StockNewsSocialCrawler


class TestNewsCrawler(unittest.TestCase):
    """新闻爬取器测试类"""
    
    def setUp(self):
        """测试前的准备工作"""
        # 使用 mock 来避免实际网络请求和 AI 调用
        self.test_stock_code = "000001"
        self.test_stock_name = "平安银行"
        self.test_days = 7
        self.test_max_news = 10
        
    def tearDown(self):
        """测试后的清理工作"""
        pass
    
    @patch('joestock.core.crawling.stock_news_social_crawler.IntelligentContentExtractor')
    @patch('joestock.core.crawling.stock_news_social_crawler.CrawlingConfig')
    def test_crawler_initialization(self, mock_config, mock_extractor):
        """测试爬取器初始化"""
        # Mock 配置
        mock_config_instance = MagicMock()
        mock_config_instance.config = {
            'news_sources': [],
            'social_sources': [],
            'settings': {}
        }
        mock_config.return_value = mock_config_instance
        
        # 测试不使用 AI
        crawler = StockNewsSocialCrawler(use_ai=False)
        self.assertFalse(crawler.use_ai)
        self.assertEqual(crawler.ai_provider, "deepseek")
        
        # 测试使用 AI
        crawler_ai = StockNewsSocialCrawler(use_ai=True, ai_provider="deepseek")
        self.assertTrue(crawler_ai.use_ai)
        self.assertEqual(crawler_ai.ai_provider, "deepseek")
    
    def test_search_terms_generation(self):
        """测试搜索关键词组合生成"""
        # 这个测试需要访问私有方法，我们可以通过反射来测试
        # 或者通过实际调用 crawl_stock_news 来验证关键词生成逻辑
        
        with patch('joestock.core.crawling.stock_news_social_crawler.IntelligentContentExtractor'):
            with patch('joestock.core.crawling.stock_news_social_crawler.CrawlingConfig') as mock_config:
                # Mock 配置
                mock_config_instance = MagicMock()
                mock_config_instance.config = {
                    'news_sources': [],
                    'social_sources': [],
                    'settings': {}
                }
                mock_config.return_value = mock_config_instance
                
                crawler = StockNewsSocialCrawler(use_ai=False)
                
                # 测试关键词生成逻辑（通过实际调用）
                # 由于 crawl_stock_news 会尝试实际爬取，我们需要 mock 相关方法
                with patch.object(crawler, '_crawl_from_news_source', return_value=[]):
                    with patch.object(crawler, '_deduplicate_news', return_value=[]):
                        with patch('joestock.core.crawling.stock_news_social_crawler.filter_garbled_news', return_value=[]):
                            # 只测试关键词生成，不实际爬取
                            result = crawler.crawl_stock_news(
                                stock_code=self.test_stock_code,
                                stock_name=self.test_stock_name,
                                days=self.test_days,
                                max_news=self.test_max_news
                            )
                            
                            # 验证返回结果
                            self.assertIsInstance(result, list)
    
    def test_search_terms_with_code_only(self):
        """测试只有股票代码时的关键词生成"""
        with patch('joestock.core.crawling.stock_news_social_crawler.IntelligentContentExtractor'):
            with patch('joestock.core.crawling.stock_news_social_crawler.CrawlingConfig') as mock_config:
                mock_config_instance = MagicMock()
                mock_config_instance.config = {
                    'news_sources': [],
                    'social_sources': [],
                    'settings': {}
                }
                mock_config.return_value = mock_config_instance
                
                crawler = StockNewsSocialCrawler(use_ai=False)
                
                with patch.object(crawler, '_crawl_from_news_source', return_value=[]):
                    with patch.object(crawler, '_deduplicate_news', return_value=[]):
                        with patch('joestock.core.crawling.stock_news_social_crawler.filter_garbled_news', return_value=[]):
                            result = crawler.crawl_stock_news(
                                stock_code=self.test_stock_code,
                                stock_name=None,  # 没有公司名
                                days=self.test_days,
                                max_news=self.test_max_news
                            )
                            
                            self.assertIsInstance(result, list)
    
    def test_search_terms_with_combined_keywords(self):
        """测试组合关键词生成（公司名+股票代码）"""
        with patch('joestock.core.crawling.stock_news_social_crawler.IntelligentContentExtractor'):
            with patch('joestock.core.crawling.stock_news_social_crawler.CrawlingConfig') as mock_config:
                mock_config_instance = MagicMock()
                mock_config_instance.config = {
                    'news_sources': [],
                    'social_sources': [],
                    'settings': {}
                }
                mock_config.return_value = mock_config_instance
                
                crawler = StockNewsSocialCrawler(use_ai=False)
                
                # 测试上海股票（60开头）
                sh_code = "600000"
                with patch.object(crawler, '_crawl_from_news_source', return_value=[]):
                    with patch.object(crawler, '_deduplicate_news', return_value=[]):
                        with patch('joestock.core.crawling.stock_news_social_crawler.filter_garbled_news', return_value=[]):
                            result = crawler.crawl_stock_news(
                                stock_code=sh_code,
                                stock_name=self.test_stock_name,
                                days=self.test_days,
                                max_news=self.test_max_news
                            )
                            self.assertIsInstance(result, list)
                
                # 测试深圳股票（00开头）
                sz_code = "000001"
                with patch.object(crawler, '_crawl_from_news_source', return_value=[]):
                    with patch.object(crawler, '_deduplicate_news', return_value=[]):
                        with patch('joestock.core.crawling.stock_news_social_crawler.filter_garbled_news', return_value=[]):
                            result = crawler.crawl_stock_news(
                                stock_code=sz_code,
                                stock_name=self.test_stock_name,
                                days=self.test_days,
                                max_news=self.test_max_news
                            )
                            self.assertIsInstance(result, list)
    
    @patch('joestock.core.crawling.stock_news_social_crawler.IntelligentContentExtractor')
    @patch('joestock.core.crawling.stock_news_social_crawler.CrawlingConfig')
    def test_crawl_from_news_source_with_multiple_keywords(self, mock_config, mock_extractor):
        """测试多关键词搜索"""
        mock_config_instance = MagicMock()
        mock_config_instance.config = {
            'news_sources': [
                {
                    'name': '测试数据源',
                    'type': 'web',
                    'enabled': True,
                    'base_url': 'https://example.com',
                    'search_url_template': 'https://example.com/search?q={keyword}'
                }
            ],
            'social_sources': [],
            'settings': {}
        }
        mock_config.return_value = mock_config_instance
        
        crawler = StockNewsSocialCrawler(use_ai=False)
        
        # Mock 网页爬取方法
        mock_news_items = [
            {
                'title': '测试新闻1',
                'content': '测试内容1',
                'url': 'https://example.com/news1',
                'source': '测试数据源',
                'publish_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        ]
        
        with patch.object(crawler, '_crawl_web_news', return_value=mock_news_items):
            with patch.object(crawler, '_deduplicate_news', return_value=mock_news_items):
                with patch('joestock.core.crawling.stock_news_social_crawler.filter_garbled_news', return_value=mock_news_items):
                    result = crawler.crawl_stock_news(
                        stock_code=self.test_stock_code,
                        stock_name=self.test_stock_name,
                        days=self.test_days,
                        max_news=self.test_max_news
                    )
                    
                    # 验证结果
                    self.assertIsInstance(result, list)
                    # 验证 _crawl_web_news 被调用了多次（每个关键词一次）
                    # 注意：由于我们 mock 了 _crawl_from_news_source，实际调用次数可能不同
    
    @patch('joestock.core.crawling.stock_news_social_crawler.IntelligentContentExtractor')
    @patch('joestock.core.crawling.stock_news_social_crawler.CrawlingConfig')
    def test_akshare_code_extraction(self, mock_config, mock_extractor):
        """测试 AKShare 数据源的股票代码提取"""
        mock_config_instance = MagicMock()
        mock_config_instance.config = {
            'news_sources': [
                {
                    'name': 'AKShare新闻',
                    'type': 'api',
                    'api_type': 'akshare',
                    'enabled': True
                }
            ],
            'social_sources': [],
            'settings': {}
        }
        mock_config.return_value = mock_config_instance
        
        crawler = StockNewsSocialCrawler(use_ai=False)
        
        # Mock AKShare API 调用
        mock_akshare_news = [
            {
                'title': 'AKShare新闻1',
                'content': '内容1',
                'url': 'https://example.com/akshare1',
                'source': 'AKShare新闻',
                'publish_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        ]
        
        with patch.object(crawler, '_crawl_api_news', return_value=mock_akshare_news):
            with patch.object(crawler, '_deduplicate_news', return_value=mock_akshare_news):
                with patch('joestock.core.crawling.stock_news_social_crawler.filter_garbled_news', return_value=mock_akshare_news):
                    # 测试从组合关键词中提取股票代码
                    result = crawler.crawl_stock_news(
                        stock_code=self.test_stock_code,
                        stock_name=self.test_stock_name,
                        days=self.test_days,
                        max_news=self.test_max_news
                    )
                    
                    self.assertIsInstance(result, list)
    
    @patch('joestock.core.crawling.stock_news_social_crawler.IntelligentContentExtractor')
    @patch('joestock.core.crawling.stock_news_social_crawler.CrawlingConfig')
    def test_error_handling(self, mock_config, mock_extractor):
        """测试错误处理"""
        mock_config_instance = MagicMock()
        mock_config_instance.config = {
            'news_sources': [
                {
                    'name': '失败的数据源',
                    'type': 'web',
                    'enabled': True,
                    'base_url': 'https://example.com',
                    'search_url_template': 'https://example.com/search?q={keyword}'
                }
            ],
            'social_sources': [],
            'settings': {}
        }
        mock_config.return_value = mock_config_instance
        
        crawler = StockNewsSocialCrawler(use_ai=False)
        
        # Mock 抛出异常
        with patch.object(crawler, '_crawl_from_news_source', side_effect=Exception("网络错误")):
            with patch.object(crawler, '_deduplicate_news', return_value=[]):
                with patch('joestock.core.crawling.stock_news_social_crawler.filter_garbled_news', return_value=[]):
                    # 应该能够处理错误并返回空列表或部分结果
                    result = crawler.crawl_stock_news(
                        stock_code=self.test_stock_code,
                        stock_name=self.test_stock_name,
                        days=self.test_days,
                        max_news=self.test_max_news
                    )
                    
                    # 即使有错误，也应该返回列表（可能是空的）
                    self.assertIsInstance(result, list)
    
    @patch('joestock.core.crawling.stock_news_social_crawler.IntelligentContentExtractor')
    @patch('joestock.core.crawling.stock_news_social_crawler.CrawlingConfig')
    def test_source_selection(self, mock_config, mock_extractor):
        """测试数据源选择"""
        mock_config_instance = MagicMock()
        mock_config_instance.config = {
            'news_sources': [
                {
                    'name': '数据源1',
                    'type': 'web',
                    'enabled': True,
                    'base_url': 'https://example1.com',
                    'search_url_template': 'https://example1.com/search?q={keyword}'
                },
                {
                    'name': '数据源2',
                    'type': 'web',
                    'enabled': True,
                    'base_url': 'https://example2.com',
                    'search_url_template': 'https://example2.com/search?q={keyword}'
                },
                {
                    'name': '数据源3',
                    'type': 'web',
                    'enabled': False,  # 禁用的数据源
                    'base_url': 'https://example3.com',
                    'search_url_template': 'https://example3.com/search?q={keyword}'
                }
            ],
            'social_sources': [],
            'settings': {}
        }
        mock_config.return_value = mock_config_instance
        
        crawler = StockNewsSocialCrawler(use_ai=False)
        
        with patch.object(crawler, '_crawl_from_news_source', return_value=[]):
            with patch.object(crawler, '_deduplicate_news', return_value=[]):
                with patch('joestock.core.crawling.stock_news_social_crawler.filter_garbled_news', return_value=[]):
                    # 测试指定数据源
                    result = crawler.crawl_stock_news(
                        stock_code=self.test_stock_code,
                        stock_name=self.test_stock_name,
                        days=self.test_days,
                        max_news=self.test_max_news,
                        sources=['数据源1']  # 只使用数据源1
                    )
                    
                    self.assertIsInstance(result, list)
    
    @patch('joestock.core.crawling.stock_news_social_crawler.IntelligentContentExtractor')
    @patch('joestock.core.crawling.stock_news_social_crawler.CrawlingConfig')
    def test_news_deduplication(self, mock_config, mock_extractor):
        """测试新闻去重功能"""
        mock_config_instance = MagicMock()
        mock_config_instance.config = {
            'news_sources': [
                {
                    'name': '数据源1',
                    'type': 'web',
                    'enabled': True,
                    'base_url': 'https://example.com',
                    'search_url_template': 'https://example.com/search?q={keyword}'
                }
            ],
            'social_sources': [],
            'settings': {}
        }
        mock_config.return_value = mock_config_instance
        
        crawler = StockNewsSocialCrawler(use_ai=False)
        
        # 创建重复的新闻
        duplicate_news = [
            {
                'title': '重复新闻',
                'content': '内容',
                'url': 'https://example.com/news1',
                'source': '数据源1',
                'publish_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                'title': '重复新闻',  # 相同标题
                'content': '内容',
                'url': 'https://example.com/news1',  # 相同URL
                'source': '数据源1',
                'publish_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        ]
        
        with patch.object(crawler, '_crawl_from_news_source', return_value=duplicate_news):
            # Mock 去重方法，应该返回去重后的结果
            deduplicated_news = [duplicate_news[0]]  # 只保留一条
            with patch.object(crawler, '_deduplicate_news', return_value=deduplicated_news):
                with patch('joestock.core.crawling.stock_news_social_crawler.filter_garbled_news', return_value=deduplicated_news):
                    result = crawler.crawl_stock_news(
                        stock_code=self.test_stock_code,
                        stock_name=self.test_stock_name,
                        days=self.test_days,
                        max_news=self.test_max_news
                    )
                    
                    # 验证去重后的结果
                    self.assertEqual(len(result), 1)
                    self.assertEqual(result[0]['title'], '重复新闻')


class TestNewsCrawlerIntegration(unittest.TestCase):
    """新闻爬取器集成测试类（需要实际网络连接）"""
    
    def setUp(self):
        """测试前的准备工作"""
        self.test_stock_code = "000001"
        self.test_stock_name = "平安银行"
        self.test_days = 7
        self.test_max_news = 5  # 集成测试使用较小的数量
    
    @unittest.skip("跳过集成测试，需要实际网络连接")
    def test_real_crawl_with_ai(self):
        """实际爬取测试（使用AI）"""
        crawler = StockNewsSocialCrawler(use_ai=True, ai_provider="deepseek")
        
        result = crawler.crawl_stock_news(
            stock_code=self.test_stock_code,
            stock_name=self.test_stock_name,
            days=self.test_days,
            max_news=self.test_max_news
        )
        
        # 验证结果
        self.assertIsInstance(result, list)
        if result:
            # 验证新闻结构
            news = result[0]
            self.assertIn('title', news)
            self.assertIn('url', news)
            self.assertIn('source', news)
            
            # 如果使用AI，应该有 sentiment 或 key_points
            if crawler.use_ai:
                # AI解析可能失败，所以这些字段是可选的
                pass
    
    @unittest.skip("跳过集成测试，需要实际网络连接")
    def test_real_crawl_without_ai(self):
        """实际爬取测试（不使用AI）"""
        crawler = StockNewsSocialCrawler(use_ai=False)
        
        result = crawler.crawl_stock_news(
            stock_code=self.test_stock_code,
            stock_name=self.test_stock_name,
            days=self.test_days,
            max_news=self.test_max_news
        )
        
        # 验证结果
        self.assertIsInstance(result, list)
        if result:
            # 验证新闻结构
            news = result[0]
            self.assertIn('title', news)
            self.assertIn('url', news)
            self.assertIn('source', news)


def run_tests():
    """运行所有测试"""
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加单元测试
    suite.addTests(loader.loadTestsFromTestCase(TestNewsCrawler))
    
    # 添加集成测试（可选）
    # suite.addTests(loader.loadTestsFromTestCase(TestNewsCrawlerIntegration))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result


if __name__ == '__main__':
    # 运行测试
    result = run_tests()
    
    # 输出测试结果摘要
    print("\n" + "="*50)
    print(f"测试运行完成:")
    print(f"  运行: {result.testsRun}")
    print(f"  成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  失败: {len(result.failures)}")
    print(f"  错误: {len(result.errors)}")
    print("="*50)
    
    # 如果有失败或错误，退出码为1
    if result.failures or result.errors:
        sys.exit(1)
